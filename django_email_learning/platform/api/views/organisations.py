import json
import logging
import uuid
from collections.abc import Iterable

from django.conf import settings
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.utils import IntegrityError
from django.http import HttpRequest, JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie
from pydantic import ValidationError

from django_email_learning.decorators import (
    accessible_for,
    is_an_organization_member,
    is_platform_admin,
    user_is_platform_admin,
)
from django_email_learning.error_responses import log_and_conflict_response
from django_email_learning.models import (
    Organization,
    OrganizationUser,
    SocialLink,
)
from django_email_learning.platform.api import serializers

logger = logging.getLogger(__name__)

DJANGO_EMAIL_LEARNING_SETTINGS: dict = getattr(settings, "DJANGO_EMAIL_LEARNING", {})


@method_decorator(ensure_csrf_cookie, name="get")
@method_decorator(is_an_organization_member(allow_active_org_fallback=True), name="get")
@method_decorator(is_platform_admin(), name="post")
class OrganizationsView(View):
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100

    def get(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        """
        List the organizations the user can access, optionally narrowed to names
        containing ``search`` and to one ``status`` (``active`` or ``inactive``).

        Pagination is opt-in through ``page`` or ``page_size``: without either, every
        match is returned, because the organization switcher needs the complete list.
        A page outside the available range resolves to the nearest valid one, and the
        response's ``page`` says which was served.
        """
        organizations = Organization.objects.order_by("id")
        if not request.user.is_superuser:
            organizations = organizations.filter(members__user_id=request.user.id)

        search = request.GET.get("search", "").strip()
        if search:
            organizations = organizations.filter(name__icontains=search)

        status = request.GET.get("status")
        if status in Organization.Status.values:
            organizations = organizations.filter(status=status)

        if "page" not in request.GET and "page_size" not in request.GET:
            return JsonResponse({"organizations": self._serialize(organizations, request)}, status=200)

        page = Paginator(organizations, self._get_page_size(request)).get_page(request.GET.get("page", 1))
        return JsonResponse(
            {
                "organizations": self._serialize(page.object_list, request),
                "count": page.paginator.count,
                "page": page.number,
                "page_size": page.paginator.per_page,
                "total_pages": page.paginator.num_pages,
                "has_more": page.has_next(),
            },
            status=200,
        )

    def _get_page_size(self, request: HttpRequest) -> int:
        try:
            page_size = int(request.GET["page_size"])
        except (KeyError, ValueError):
            return self.DEFAULT_PAGE_SIZE
        return min(max(page_size, 1), self.MAX_PAGE_SIZE)

    def _serialize(self, organizations: Iterable[Organization], request: HttpRequest) -> list[dict]:
        return [
            serializers.OrganizationResponse.from_django_model(org, request.build_absolute_uri).model_dump()
            for org in organizations
        ]

    def post(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        try:
            payload = json.loads(request.body)
            serializer = serializers.CreateOrganizationRequest.model_validate(payload)
            organization = serializer.to_django_model()
            organization.save()
            # Add the creating user as an admin of the organization
            org_user = OrganizationUser(user_id=request.user.id, organization_id=organization.id, role="admin")
            org_user.save()
            return JsonResponse(
                serializers.OrganizationResponse.from_django_model(
                    organization,
                    request.build_absolute_uri,
                ).model_dump(),
                status=201,
            )
        except ValidationError as e:
            return JsonResponse({"error": e.json()}, status=400)
        except IntegrityError as e:
            return log_and_conflict_response(logger, e, "Saving organization data")


class OrganizationMemberCreationMixin:
    """Provides the can_add_member hook shared by member-creation views."""

    def can_add_member(self, request: HttpRequest, organization_id: int) -> bool:
        """
        Override to add custom member creation logic (e.g. seat limits, feature flags).
        Return False to reject the request with a 403 before any DB work happens.
        The result is also included in the create-member response so the client
        always knows the current state after a mutation.
        """
        return True


@method_decorator(accessible_for(roles={"admin"}), name="post")
@method_decorator(accessible_for(roles={"admin"}), name="get")
class OrganizationUsersView(OrganizationMemberCreationMixin, View):
    def post(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        organization_id = kwargs["organization_id"]
        if not self.can_add_member(request, organization_id):
            return JsonResponse({"error": "Member creation not allowed."}, status=403)
        try:
            payload = json.loads(request.body)
            serializer = serializers.AddOrganizationUserRequest.model_validate(payload)
            organization = Organization.objects.get(id=organization_id)
            org_user = OrganizationUser(
                user_id=serializer.user_id,
                organization=organization,
                role=serializer.role,
                display_name=serializer.display_name,
                photo=serializer.photo,
            )
            org_user.save()
            response_data = serializers.OrganizationUserResponse.from_django_model(org_user, request).model_dump()
            response_data["can_add_member"] = self.can_add_member(request, organization_id)
            return JsonResponse(response_data, status=201)
        except Organization.DoesNotExist:
            return JsonResponse({"error": "Organization not found"}, status=404)
        except ValidationError as e:
            return JsonResponse({"error": e.json()}, status=400)
        except IntegrityError as e:
            return log_and_conflict_response(logger, e, "Saving organization data")

    def get(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        organization_users = OrganizationUser.objects.filter(organization_id=kwargs["organization_id"])
        response_list = []
        for org_user in organization_users:
            response_list.append(serializers.OrganizationUserResponse.from_django_model(org_user, request).model_dump())
        return JsonResponse({"organization_users": response_list}, status=200)


@method_decorator(accessible_for(roles={"admin"}), name="delete")
@method_decorator(accessible_for(roles={"admin"}), name="post")
class SingleOrganizationUserView(View):
    def delete(self, request, *args, **kwargs):  # type: ignore[no-untyped-def]
        try:
            org_user = OrganizationUser.objects.get(id=kwargs["user_id"], organization_id=kwargs["organization_id"])
            if org_user.user_id == request.user.id:
                return JsonResponse(
                    {"error": "You cannot remove your own membership. Ask another admin to do this for you."},
                    status=403,
                )
            org_user.delete()
            return JsonResponse({"message": "Organization user removed successfully"}, status=200)
        except OrganizationUser.DoesNotExist:
            return JsonResponse({"error": "Organization user not found"}, status=404)
        except ValidationError as e:
            return JsonResponse({"error": e.json()}, status=400)
        except IntegrityError as e:
            return log_and_conflict_response(logger, e, "Saving organization data")

    def post(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        try:
            payload = json.loads(request.body)
            serializer = serializers.UpdateOrganizationUserRequest.model_validate(payload)
            org_user = OrganizationUser.objects.get(
                organization_id=kwargs["organization_id"], user_id=kwargs["user_id"]
            )
            if org_user.user_id == request.user.id and serializer.role != org_user.role:
                return JsonResponse(
                    {"error": "You cannot change your own role. Ask another admin to do this for you."},
                    status=403,
                )
            org_user.role = serializer.role
            org_user.display_name = serializer.display_name
            org_user.photo = serializer.photo
            org_user.save()
            return JsonResponse(
                serializers.OrganizationUserResponse.from_django_model(org_user, request).model_dump(),
                status=200,
            )
        except OrganizationUser.DoesNotExist:
            return JsonResponse({"error": "Organization user not found"}, status=404)
        except ValidationError as e:
            return JsonResponse({"error": e.json()}, status=400)
        except IntegrityError as e:
            return log_and_conflict_response(logger, e, "Saving organization data")


@method_decorator(accessible_for(roles={"admin"}), name="post")
@method_decorator(is_platform_admin(), name="delete")
@method_decorator(accessible_for(roles={"admin", "editor", "instructor", "viewer"}), name="get")
class SingleOrganizationView(View):
    def post(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        try:
            payload = json.loads(request.body)
            serializer = serializers.UpdateOrganizationRequest.model_validate(payload)
            organization = Organization.objects.get(id=kwargs["organization_id"])
            changes_status = serializer.status is not None and serializer.status != organization.status
            if changes_status and not user_is_platform_admin(request.user):
                return JsonResponse(
                    {"error": "Only platform admins can change the status of an organization."}, status=403
                )
            if serializer.name is not None:
                organization.name = serializer.name
            if serializer.description is not None:
                organization.description = serializer.description
            if serializer.logo is not None:
                organization.logo = serializer.logo
            if serializer.remove_logo:
                organization.logo = None
            if serializer.is_public is not None:
                organization.is_public = serializer.is_public
            if serializer.status is not None:
                organization.status = serializer.status
            if serializer.brand_color is not None:
                organization.brand_color = serializer.brand_color
            if "timezone" in serializer.model_fields_set:
                organization.timezone = serializer.timezone or ""
            organization.save()
            if serializer.social_links is not None:
                organization.social_links.all().delete()
                SocialLink.objects.bulk_create(
                    SocialLink(organization=organization, platform=link.platform, url=link.url)
                    for link in serializer.social_links
                )
            return JsonResponse(
                serializers.OrganizationResponse.from_django_model(
                    organization,
                    request.build_absolute_uri,
                ).model_dump(),
                status=200,
            )
        except Organization.DoesNotExist:
            return JsonResponse({"error": "Organization not found"}, status=404)
        except ValidationError as e:
            return JsonResponse({"error": e.json()}, status=400)
        except IntegrityError as e:
            return log_and_conflict_response(logger, e, "Saving organization data")

    def delete(self, request, *args, **kwargs):  # type: ignore[no-untyped-def]
        try:
            organization = Organization.objects.get(id=kwargs["organization_id"])
            organization.delete()
            return JsonResponse({"message": "Organization deleted successfully"}, status=200)
        except Organization.DoesNotExist:
            return JsonResponse({"error": "Organization not found"}, status=404)
        except ValidationError as e:
            return JsonResponse({"error": e.json()}, status=400)
        except IntegrityError as e:
            return log_and_conflict_response(logger, e, "Saving organization data")

    def get(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        try:
            organization = Organization.objects.get(id=kwargs["organization_id"])
            return JsonResponse(
                serializers.OrganizationResponse.from_django_model(
                    organization,
                    request.build_absolute_uri,
                ).model_dump(),
                status=200,
            )
        except Organization.DoesNotExist:
            return JsonResponse({"error": "Organization not found"}, status=404)
        except ValidationError as e:
            return JsonResponse({"error": e.json()}, status=400)


def _resolve_get_or_create_user_organization_id(request, view_kwargs):  # type: ignore[no-untyped-def]
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return None
    return payload.get("organization_id")


@method_decorator(
    (is_an_organization_member(only_admin=True, resolve_org_id=_resolve_get_or_create_user_organization_id)),
    name="post",
)
class GetOrCreateUserByEmail(View):
    def post(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        payload = json.loads(request.body)
        serializer = serializers.GetOrCreateUserRequest.model_validate(payload)
        try:
            email = serializer.email
            organization_id = serializer.organization_id
            user = User.objects.filter(email=email).first()
            if not user:
                user = User.objects.create_user(username=email, email=email, password=uuid.uuid4().hex)
                form = PasswordResetForm(data={"email": email})
                if form.is_valid():
                    form.save(
                        request=request,
                        use_https=request.is_secure(),
                        from_email=DJANGO_EMAIL_LEARNING_SETTINGS.get("FROM_EMAIL", settings.DEFAULT_FROM_EMAIL),
                        subject_template_name="emails/invite_member_subject.txt",
                        email_template_name="emails/password_reset.txt",
                        html_email_template_name="emails/password_reset.html",
                        extra_email_context={"organization": Organization.objects.get(id=organization_id).name},
                    )
                else:
                    raise ValueError("Failed to send password reset email to the new user.")
            return JsonResponse(serializers.UserResponse.model_validate(user).model_dump(), status=200)
        except ValidationError as e:
            return JsonResponse({"error": e.json()}, status=400)
        except IntegrityError as e:
            return log_and_conflict_response(logger, e, "Saving organization data")
