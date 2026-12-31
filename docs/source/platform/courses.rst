Course Management
=================

The Course Management section is the heart of Django Email Learning, where you create, organize, and manage your educational content. This comprehensive interface allows you to build structured learning experiences that are delivered to learners via email over time.

Overview
--------

The course management page displays all courses within your selected organization. You can switch between organizations using the sidebar if you have access to multiple organizations with appropriate permissions.

.. image:: ../../images/courses-table.png
   :alt: Courses List Interface
   :align: center

Course List Features
~~~~~~~~~~~~~~~~~~~~

The courses table provides an overview of all your courses with the following information:

- **Course Title**: Click to access the course detail page
- **Slug**: URL-friendly identifier used in public enrollment pages
- **Status**: Shows whether the course is enabled (visible for enrollment) or disabled
- **Actions**: Edit, enable/disable, and delete course options

Clicking on any course name navigates to the course detail page where you can manage lessons, quizzes, content ordering, and delivery scheduling.

Creating a New Course
---------------------

To create a new course:

1. Click the **"Add Course"** button at the top of the courses list
2. Fill out the course creation form with the required information
3. Save to create your course foundation

.. image:: ../../images/add-course-form.png
   :alt: Add Course Form Interface
   :align: center

Course Fields
~~~~~~~~~~~~~

**Title** (Required)
  The display name of your course. This appears to learners in enrollment pages and email communications.

**Description** (Required)
  A comprehensive overview of what the course covers, learning objectives, and what learners can expect. This description is shown on public enrollment pages.

**Slug** (Required)
  A URL-friendly identifier that must be unique within your organization. This is used in enrollment URLs and should be descriptive but concise (e.g., "intro-python-programming").

**IMAP Connection** (Optional)
  If you want your learners to be able to interact with the course via email, you can set up an IMAP connection.
  This allows learners to enroll or unsubscribe from the course via email without visiting the platform.

**Send course emails from** (Optional)
  Controls the ``From`` address on this course's emails. **Platform default** uses
  the installation-wide ``FROM_EMAIL``. **Organization address** sends from
  ``<Organization Name> <organization-slug-<id>@your-domain>`` so learners see your
  organization as the sender. The organization option is only selectable when the
  installation has enabled a domain-wide sending domain
  (``DOMAIN_WIDE_EMAIL`` - see the installation guide); otherwise it is disabled
  with an explanatory note. If the course sends AMP (dynamic) emails, note that
  Gmail renders those only for sending domains
  `registered with Google <https://developers.google.com/workspace/gmail/ampemail/register>`_,
  and the organization's domain must be registered separately from the platform default.

Course Status Management
------------------------

Courses have two states that control their visibility and enrollment availability:

**Enabled Courses**
  - Visible on public organization pages
  - Allow new learner enrollments
  - Continue delivering content to existing enrollments

**Disabled Courses**
  - Hidden from public enrollment pages
  - Block new enrollments
  - Will continue serving existing enrollments

New courses start disabled. A course can only be enabled once it has at least one published lesson or other published content outside its tracks.

Use the toggle switch in the courses table to quickly enable or disable courses as needed. You can also enable a course from the banner at the top of its page.

Managing Course Content
-----------------------

Once your course is created, navigate to the course detail page to build your learning experience with lessons and quizzes.

.. image:: ../../images/course-contents-list.png
   :alt: Course Detail Interface
   :align: center

Content Types
~~~~~~~~~~~~~

**Lessons**
  Educational content delivered via email, including text, instructions, exercises, and learning materials.

**Quizzes**
  Interactive assessments that test learner comprehension and progress, with automatic scoring and progress tracking.

**Decision Points**
  A single question with two or more answers and no right answer. The answer a learner picks can send them down a different track of the course — see :doc:`branching`.

**Gates**
  A step that holds learners until it is unlocked from outside the course — after a payment, an account being created or a form being submitted. See :doc:`gates`.

Content Management Actions
~~~~~~~~~~~~~~~~~~~~~~~~~~

**Adding Content**
  - Click **"Add Lesson"** to create educational content
  - Click **"Add Quiz"** to create assessments
  - Click **"Add Decision"** to ask learners a question whose answer routes them
  - Click **"Add Gate"** to hold learners until something outside the course unlocks the rest — see :doc:`gates`
  - Click **"Add Track"** to create a separate path through the course — see :doc:`branching`
  - Each piece of content can be scheduled for delayed delivery

**Organizing Content**
  - Use drag-and-drop interface to reorder content
  - Content order determines delivery sequence
  - On a course with tracks, content is reordered within one track at a time
  - Consider learning progression and difficulty curve

**Scheduling Delivery**
  - Set delays (in days) between content pieces
  - Allow time for learner reflection and practice
  - Balance engagement with overwhelming frequency

Creating Lessons
----------------

Lessons form the core educational content of your courses. To create a lesson:

1. Navigate to the course detail page
2. Click **"Add Lesson"**
3. Configure lesson properties and content

Lesson Configuration
~~~~~~~~~~~~~~~~~~~~~

**Title**
  Clear, descriptive lesson name that indicates the learning focus

**Content**
  The main educational material delivered to learners. Can include:
  - Text-based instruction and explanations
  - Exercises and practice activities
  - Reading assignments and resources
  - Code examples or case studies

**Delivery Delay**
  Time delay (in days) after the previous content before this lesson is sent. Consider:
  - Learner processing time
  - Content complexity
  - Practice and reflection needs

Creating Quizzes
----------------

Quizzes provide assessment and engagement opportunities within your courses. They help measure learner progress and reinforce key concepts.

.. image:: ../../images/add-quiz-form.png
   :alt: Add Quiz Form Interface
   :align: center

Quiz Configuration
~~~~~~~~~~~~~~~~~~

**Basic Settings**

**Title**
  Descriptive name for the quiz that indicates the assessment focus

**Questions and Answers**
  - Add multiple-choice questions with various answer options
  - Select one or more correct answers per question
  - At least one correct answer must be specified for each question
  - Support for multiple correct answers per question

**Delivery Settings**

**Waiting Period**
  Delay time before the quiz is sent to learners:
  - Can be specified in days or hours
  - Consider content absorption time
  - Balance with course pacing

**Assessment Criteria**

**Passing Score**
  Minimum score (percentage) required to pass the quiz:
  - Learners must achieve this score to continue
  - Failed attempts allow retakes (up to 2 total attempts)
  - After 2 failed attempts, enrollment is deactivated

**Selection Strategy**
  Choose how questions are presented to learners:

  **All Questions**
    - Every learner receives the same questions
    - Consistent assessment experience
    - Suitable for standardized learning objectives

  **Random Questions**
    - Different question sets for each learner
    - Reduces cheating opportunities
    - Provides variety in retake attempts
    - **Requirement**: Quiz must have at least 6 questions

**Deadline**
  A number of days, counted from when the quiz is sent. What it does depends on whether the quiz
  blocks progress:

  - **Blocking quiz**: the learner must submit it in time. If they do not, their enrollment is
    deactivated.
  - **Non-blocking quiz**: the quiz is optional and never expires. The deadline only decides when the
    course continues if the learner has not answered. They can still take the quiz later, also after
    completing the course. A late answer does not send anything again.

  Without a deadline, the course waits until the learner answers, also for a non-blocking quiz.

.. note::
   **Quiz Attempts**: Learners have up to 2 attempts to pass each quiz. If they fail both attempts, their enrollment is automatically deactivated to maintain course quality standards.
   A quiz with routing rules is the exception: its first submission decides where the learner goes, with no retry and no deactivation — see :doc:`branching`.

.. warning::
   **Random Selection Requirements**: When using random question selection, ensure your course has at least 6 questions to provide sufficient variety for different learners and retake scenarios.

Quiz Analytics
--------------

Opening an existing quiz shows an **Analytics** tab beside the questions, with one card per
question: how many learners were shown it, how many answered, how many got it right, and how
the responses spread across the individual options. Use it to find the question everybody
misses — usually a sign of a badly worded stem or an ambiguous option, not of a hard topic.

A few things worth knowing when reading the numbers:

**Only each learner's first attempt counts.**
  A non-blocking quiz shows learners the correct answers after they submit, so a retake may
  have been answered with the answer key already on screen. Counting retakes would make a
  confusing question look easy. Total submissions and repeat attempts are still reported
  separately at the top of the tab.

**A question counts as correct only when the learner picked exactly the right options.**
  This is stricter than the score the learner sees, which awards partial credit per correct
  option. A multiple-choice question with one of two correct options selected scores points
  for the learner but is counted as incorrect here.

**Percentages are hidden until at least five learners have answered.**
  Below that the tab shows raw counts instead. "50% got this wrong" over two responses is
  noise, not a signal.

**Analytics belong to the quiz, not to the course.**
  A quiz can only be added once per course, but the same quiz can be used by contents in
  several courses. When that happens the tab pools those courses' learners and shows a
  warning naming them.

.. note::
   Per-question detail is recorded from version 7.1.0 onwards, and submissions made before
   upgrading cannot be backfilled — the set of questions a learner was shown only ever
   existed inside their (by then expired) quiz link. Older submissions still appear in the
   total, and the tab says how many are excluded from the per-question figures.

Customising Course Creation Access
-----------------------------------

``CourseView`` exposes a ``can_create_course(request, organization_id)`` hook that you
can override in a subclass to add custom logic — for example, enforcing a per-organisation
course limit based on a subscription plan:

.. code-block:: python

    from django_email_learning.platform.api.views import CourseView
    from myapp.models import OrganisationPlan

    class LimitedCourseView(CourseView):
        def can_create_course(self, request, organization_id: int) -> bool:
            plan = OrganisationPlan.objects.get(organization_id=organization_id)
            return plan.course_count < plan.max_courses

Wire ``LimitedCourseView`` into your URL conf in place of ``CourseView``.

When ``can_create_course`` returns ``False``, the API responds with a ``403`` before
any database work happens. The default implementation always returns ``True``, so
behaviour is unchanged for users who do not override the hook.

**Knowing the current state after a mutation**

The create course (``201``) and delete course (``200``) responses both include a
``can_create_course`` boolean field, evaluated after the operation completes:

.. code-block:: json

    {
      "id": 42,
      "title": "Python Course",
      "...",
      "can_create_course": false
    }

This allows the frontend to update its UI (e.g. disable the *Add Course* button)
immediately after a create or delete, without an extra round-trip.
