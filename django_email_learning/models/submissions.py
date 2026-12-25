import re
from datetime import datetime, timedelta
from typing import Optional

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.urls import reverse
from django.utils.translation import gettext as _

from django_email_learning.services import jwt_service
from django_email_learning.services.utils import (
    PRIVATE_FILE_STORAGE,
    get_private_file_storage,
    mask_email,
)

from .course_contents import Assignment, DecisionOption
from .deliveries import ContentDelivery
from .enums.course_content_type import CourseContentType
from .organizations import OrganizationUser


class QuizSubmission(models.Model):
    delivery = models.ForeignKey(ContentDelivery, on_delete=models.CASCADE, related_name="quiz_submissions")
    score = models.IntegerField()
    is_passed = models.BooleanField()
    submitted_at = models.DateTimeField(auto_now_add=True)
    asked_question_ids = models.JSONField(
        null=True,
        blank=True,
        help_text="IDs of the questions this learner was shown, resolved at grade time.",
    )
    selected_answer_ids = models.JSONField(
        null=True,
        blank=True,
        help_text="Question ID (as a string, per JSON) to the answer IDs the learner selected.",
    )
    # asked_question_ids is the denominator for per-question analytics: a quiz using the
    # 'random' selection strategy shows every learner a different subset, so the quiz's
    # current question list is not what this learner saw. A question listed there with no
    # entry in selected_answer_ids was shown but left unanswered.
    #
    # Both fields are nullable and are never backfilled: rows written before 7.1.0 carry no
    # per-question detail and it cannot be reconstructed - the asked set for a 'random' quiz
    # only ever existed inside the delivery's (by now expired) JWT. Those rows still count
    # towards submission totals but are excluded from the per-question statistics.

    def question_response_map(self) -> dict[int, set[int]]:
        """Captured responses keyed by question ID. Empty for a row written before 7.1.0."""
        return {
            int(question_id): set(answer_ids) for question_id, answer_ids in (self.selected_answer_ids or {}).items()
        }

    def clean(self) -> None:
        if self.delivery.course_content.type != CourseContentType.QUIZ:
            raise ValidationError("Sent item must be associated with a quiz content.")
        already_submitted = QuizSubmission.objects.filter(delivery=self.delivery).count()
        if (
            self.delivery.course_content.quiz.limited_attempts  # type: ignore[union-attr]
            and already_submitted >= self.delivery.times_delivered
        ):
            raise ValidationError("Quiz submission count exceeds the number of times the quiz was sent.")

    def save(self, *args, **kwargs) -> None:  # type: ignore[no-untyped-def]
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        quiz_title = self.delivery.course_content.quiz.title  # type: ignore[union-attr]
        learner_email = self.delivery.enrollment.learner.email
        return f"{quiz_title} | {learner_email} | Score: {self.score} | Passed: {self.is_passed}"


class InvalidSubmissionFileError(ValueError):
    """The file cannot be submitted. The message is safe to show to the learner."""


class AssignmentSubmission(models.Model):
    class SubmissionStatus(models.TextChoices):
        PENDING_REVIEW = "pending_review", "Pending Review"
        REQUESTING_CHANGES = "requesting_changes", "Requesting Changes"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    delivery = models.OneToOneField(
        ContentDelivery,
        on_delete=models.CASCADE,
        related_name="assignment_submission",
        unique=True,
    )
    text_submission = models.TextField(null=True, blank=True)
    file_submission = models.FileField(
        storage=get_private_file_storage,
        upload_to="assignment_submissions/",
        null=True,
        blank=True,
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=50,
        choices=SubmissionStatus.choices,
        default=SubmissionStatus.PENDING_REVIEW,
        db_index=True,
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewer = models.ForeignKey(
        OrganizationUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_assignments",
    )

    @staticmethod
    def save_file(file_path: str, delivery: ContentDelivery) -> str:
        """Moves a file the learner uploaded for this delivery to its permanent
        place and returns the path it is stored at.

        ``file_path`` comes from the learner, and private storage holds everyone's
        files, so only a path in this delivery's own upload folder is accepted.
        """
        org_id = delivery.enrollment.course.organization.id
        own_upload = re.fullmatch(rf"uploads/\d{{8}}/{org_id}/{delivery.id}/([^/\\]+)", str(file_path))
        if not own_upload or own_upload[1] in (".", "..") or not PRIVATE_FILE_STORAGE.exists(file_path):
            raise InvalidSubmissionFileError(_("File does not exist. Please upload it again."))
        if PRIVATE_FILE_STORAGE.size(file_path) > 10 * 1024 * 1024:
            raise InvalidSubmissionFileError(_("File size exceeds the maximum allowed limit of 10 MB."))
        with PRIVATE_FILE_STORAGE.open(file_path) as file:
            # Storage picks another name when this one is taken, e.g. by the file of
            # an earlier submission.
            stored_path = PRIVATE_FILE_STORAGE.save(
                f"organizations/{org_id}/assignments/{delivery.id}/{own_upload[1]}", file
            )
        PRIVATE_FILE_STORAGE.delete(file_path)
        return stored_path

    def private_file_url(self) -> Optional[str]:
        if self.file_submission:
            org_id = self.delivery.enrollment.course.organization.id
            payload = {
                "org_id": org_id,
                "file_path": self.file_submission.path,
            }
            token = jwt_service.generate_jwt(payload=payload, exp=datetime.now() + timedelta(hours=3))
            url = reverse("django_email_learning:platform:private_file_view") + f"?token={token}"
            return url
        return None

    @property
    def assignment(self) -> Assignment:
        if self.delivery.course_content.assignment:
            return self.delivery.course_content.assignment  # type: ignore[assignment]
        raise ValueError("Associated content is not an assignment.")

    def clean(self) -> None:
        super().clean()
        if not self.delivery.course_content.assignment:
            raise ValidationError("Sent item must be associated with an assignment content.")
        if not self.text_submission and not self.file_submission:
            raise ValidationError("At least one of text submission or file submission must be provided.")

    @transaction.atomic
    def save(self, *args, **kwargs) -> None:  # type: ignore[no-untyped-def]
        self.full_clean()
        if not self.pk and self.status != self.SubmissionStatus.PENDING_REVIEW:
            raise ValidationError("New submissions must have status 'pending_review'.")
        if self.assignment.is_blocking and self.status == self.SubmissionStatus.APPROVED:
            current_state = AssignmentSubmission.objects.get(pk=self.pk).status if self.pk else None
            if current_state != self.SubmissionStatus.APPROVED:
                self.delivery.schedule_next_delivery()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return (
            f"{self.delivery.course_content.assignment.title}"  # type: ignore[union-attr]
            f" | {mask_email(self.delivery.enrollment.learner.email)}"
            f" | Submitted at: {self.submitted_at}"
        )


class AssignmentFeedback(models.Model):
    submission = models.ForeignKey(AssignmentSubmission, on_delete=models.CASCADE, related_name="feedbacks")
    comment = models.TextField()
    provided_at = models.DateTimeField(auto_now_add=True)
    provided_by = models.ForeignKey(
        OrganizationUser,
        on_delete=models.SET_NULL,
        related_name="provided_feedbacks",
        null=True,
    )

    def __str__(self) -> str:
        return f"Feedback for {self.submission}"


class DecisionResponse(models.Model):
    """The answer a learner gave on a decision point. One per delivery: the first answer routes."""

    delivery = models.OneToOneField(ContentDelivery, on_delete=models.CASCADE, related_name="decision_response")
    option = models.ForeignKey(
        DecisionOption,
        # An answer learners have chosen stays, so the record of what they chose stays true.
        on_delete=models.PROTECT,
        related_name="responses",
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    def clean(self) -> None:
        super().clean()
        decision_id = self.delivery.course_content.decision_id
        if decision_id is None or self.option.decision_id != decision_id:
            raise ValidationError("The answer must belong to this delivery's decision point.")

    def save(self, *args, **kwargs) -> None:  # type: ignore[no-untyped-def]
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return (
            f"{self.option.decision.title} | {mask_email(self.delivery.enrollment.learner.email)} | {self.option.text}"
        )
