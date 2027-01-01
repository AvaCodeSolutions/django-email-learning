# Changelog

All notable changes to this project will be documented in this file.

This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Changes prior to v1.0.0 are available in the [git history](https://github.com/AvaCodeSolutions/django-email-learning/commits/master).

## [7.36.2] - 2027-01-01

### Changed

- **Dependencies**: Updated `@xyflow/react`, which draws the course map, from 12.12.1 to 13.1.0. The map looks and works as before.

## [7.36.1] - 2027-01-01

### Fixed

- **Required quizzes were described as practice**: After a learner answered a quiz that blocks progress, the result page said that the quiz was for practice and did not affect their course progress. Only non-blocking quizzes say this now.

### Changed

- **Dependencies**: Updated `dompurify` from 3.5.0 to 3.5.2, and the development dependency `vite` from 8.3.7 to 8.4.6.

## [7.36.0] - 2026-12-31

### Added

- **A timezone for each organization** (#887): Organization admins can choose a timezone in the organization's general info. The platform's pages then show dates and times in it, whatever the viewer's own timezone is, and each time names its timezone. Times entered on the platform are read in it too: when a newsletter is sent, and the day an API key expires. This adds a database migration. The platform API returns `timezone` and `effective_timezone` for an organization, and accepts `timezone`.

### Changed

- **Times on the platform no longer follow the viewer's browser**: An organization without a timezone shows and reads times in your project's `TIME_ZONE` setting, which is UTC unless you changed it. Newsletters that are already scheduled are still sent at the same moment. Analytics and the emails learners receive are unchanged.
- If your project has its own translations, add these new strings to your catalogs. Until you do, they appear in English.
  - `Timezone`
  - `Dates and times on the platform are shown in this timezone. Leave empty to use the default, TIMEZONE.`
  - `In the organization's timezone, TIMEZONE.`
- **Development dependencies**: Updated `python-dotenv` from 1.2.4 to 1.2.5, `types-qrcode` from 8.3.0.20261218 to 8.3.0.20261226, `minimatch` from 11.0.18 to 11.0.31 and `@isaacs/nonrecursive-glob-match` from 1.1.9 to 1.1.14. The last two fix denial-of-service vulnerabilities in tools used only to develop this library, so installed packages were not affected. (GHSA-p9q2-3w37-w9wr, GHSA-69rp-mmxg-f33g)

## [7.35.2] - 2026-12-30

### Fixed

- **A submitted file could not be reviewed with cloud storage**: Opening a submission with a file failed with a server error when private files are kept in storage without local paths, such as Google Cloud Storage or S3.
- **The learner's progress page failed for some assignments**: It returned a server error when an assignment was sent but not submitted yet, or when the reviewer had no display name or is no longer a member of the organization. It now shows the reviewer's email address when there is no display name.

## [7.35.1] - 2026-12-29

### Fixed

- **The assignment page showed some text in English on translated courses**: The errors for a missing answer or file, the hint under the upload button, the text shown while a file uploads or when the upload fails, and the button to remove a file can now be translated. If your project has its own translations, add these new strings to your catalogs. Until you do, they appear in English.
  - `Text submission is required.`
  - `File submission is required.`
  - `Upload your file first, then submit the form.`
  - `Remove File`
  - `Uploading...`
  - `File upload failed.`

## [7.35.0] - 2026-12-28

### Fixed

- **Deadlines ended too early**: The deadline and the reminder of a quiz, assignment or decision counted from when it was scheduled, before its waiting period. A learner could be deactivated, or sent the next content, before the time stated in the email. They now count from when the content is sent.
- **A late quiz answer sent the next content twice**: Answering a non-blocking quiz after the course had continued scheduled the next content again.
- **Learners could be deactivated over content they had already passed by**: A blocking quiz or assignment that was unpublished before it was sent kept its deadline, although the course had moved on.
- **The plain text quiz email did not state the deadline**.

### Changed

- **Non-blocking quizzes no longer expire**: Learners can take them at any time, also after they complete the course. This includes quizzes that were already sent. The deadline now only decides when the course continues if the learner has not answered. Blocking quizzes, assignments and decisions still close at their deadline.
- **Emails about non-blocking quizzes say that the quiz is optional**: They also say when the course continues, instead of asking for an answer within a number of days. If your project has its own translations, add these new strings to your catalogs. Until you do, they appear in English.
  - `This quiz is optional, and you can take it at any time.`
  - `Your course continues after you answer, or after {{ days }} day if you do not.` and its plural (`%(days)s` in the catalog)
  - `Your course continues after you answer.`
  - `If you do not answer, your course continues after {{ date }}.` (`%(date)s` in the catalog)
  - `Reminder: Quiz '{quiz_title}' is waiting for you`
- **Development tools updated**: ruff 0.16.6 → 0.17.8 and globals 17.15.0 → 17.15.1. The frontend is now developed and tested with Node 26. None of this reaches the published package's dependencies.

## [7.34.0] - 2026-12-27

### Changed

- **Learners are written to in the language of their course**: Course emails, and the pages learners open from them, now use the language set on the course, including text direction and date formats. Newsletter emails and their confirm and unsubscribe pages use the language of the newsletter. Before, they used whatever language was active, such as the site's default or that of the staff member who triggered the email.

  **Check your courses and newsletters before upgrading if your site is not in English.** Their language is English unless someone changed it, so any where it was never set will switch to English. To list them, run this in `python manage.py shell`:

  ```python
  from django_email_learning.models import Course, Newsletter

  for model in (Course, Newsletter):
      for item in model.objects.filter(language="en"):
          print(model.__name__, item.id, item.title)
  ```

  A language is only used if it is in your `LANGUAGES` setting and your project has a translation of this library for it. Otherwise emails use `LANGUAGE_CODE`, and pages keep the visitor's language.
- **Certificate dates follow the course's language**: For example, "5. März 2026" on the certificate of a German course. English certificates look the same.
- **More text can be translated**: If your project has its own translations, add these new strings to your catalogs. Until you do, they appear in English.
  - `To unsubscribe, visit: %(url)s`
  - `quiz`, `assignment` and `decision`, used in the email about a missed deadline
  - `You have failed the quiz with score {score}. Please review the material and try again.`
  - `Invalid token`
  - `Token is expired`
  - `The content delivery associated with this token does not exist.`
  - `The enrollment associated with this token does not exist.`
  - `The enrollment is not completed. Certificate cannot be issued.`
  - `Assignment submission is not valid anymore`
  - `No assignment associated with this link`
  - `Quiz is not valid anymore`
  - `No quiz associated with this link`
- **Error messages for learners' submissions can be translated**: The `error` text returned when a learner submits a quiz, an assignment, a file or a certificate name may now be in the course's language. If your own code compares that text, use the HTTP status instead.

## [7.33.0] - 2026-12-27

### Added

- **Emails and learner pages work better with assistive technology**: What learners receive is now easier to use with a keyboard, a screen reader or low vision, aiming for WCAG 2.2 AA. Emails and pages state their language, and course content is marked with the language of the course. On the quiz, assignment, decision and certificate form pages, keyboard focus moves to the result or the error after submitting, and quiz and decision answers are grouped under their question. The file upload button shows when it has keyboard focus.
- **Unsubscribe link in interactive emails**: The AMP versions of quiz and decision emails had no unsubscribe link and now have one.

### Fixed

- **A quiz that could not be sent gave no useful message**: If sending the answers fails, the learner now sees an error and can try again.

### Changed

- **Quiz feedback labels the learner's own answers**: Their choices are now marked "Your Answer", instead of being shown only by color and an icon.
- **Clearer unsubscribe sentence in course emails**: It now reads "You can unsubscribe from this course at any time." and the link is underlined. If your project has its own translations, add the new string to your catalogs and translate it: `You can %(link_start)sunsubscribe from this course%(link_end)s at any time.` Until you do, your translation of the earlier sentence is still used.
- **Slightly darker colors in emails**: The brand color is now `#5762ea` instead of `#636eec`, and the muted text is darker too, so that both are easier to read.
- **Pillow 13.1 and later 13.x versions can be installed**: The allowed range is now `>=13.0.0,<14.0.0`. Pillow 13.0.0 has a vulnerability in its `ImageMath` module (CVE-2026-137940) that has no fixed release yet. This library does not use that module. The wider range lets you install the fix as soon as it is out.
- **Only the latest release receives security fixes**: The security policy now says so. Fixes are not backported to earlier versions.

## [7.32.1] - 2026-12-25

### Fixed

- **Learners who skip part of a course were counted on the main path**: A track without content can be used to skip part of a course, for example when a learner answers that they don't want the optional lessons. The completion funnel counted those learners on the main path, so the skipped content looked like a drop, and the **Tracks** table on the course's Analytics tab showed no one on the track. They now have a route of their own in the funnel and are counted in the table. This includes learners who already took such a track; there is nothing to migrate.

## [7.32.0] - 2026-12-25

### Added

- **A completion funnel for each route**: On the analytics page, a course that branches now has a separate funnel for each route learners took, such as "Main path → Remedial". Each one lists only the content on that route, in the order learners receive it, so content a route skips no longer looks like learners leaving. The five most common routes are shown, and any others are summed up in one line. A funnel for all learners up to the first branch comes first, so those who stop before they are routed are still counted. Courses that don't branch keep their single funnel.

### Changed

- **The completion funnel API returns routes**: `GET /api/analytics/organizations/<organization_id>/completion-funnel/` has a new `branching_courses` field with the funnel of each route. The items in `data` are the same, but content on the main path now comes before content on tracks. If you relied on them being sorted by `priority` alone, sort them yourself.

## [7.31.1] - 2026-12-25

### Fixed

- **Uneven rows in the completion funnel**: On the analytics page, long titles wrapped onto several lines and made their rows taller, which distorted the shape of the funnel. Each title now stays on one line, and one that doesn't fit is shortened with "…"; hover over it to see it in full. The title column is also wider on larger screens.

## [7.31.0] - 2026-12-25

### Added

- **Suspend an organization**: Make an organization inactive to suspend it without deleting anything, for example when its subscription has ended. Its members can still view and export everything, but the platform refuses every change with a 403 and shows a notice. This includes reviewing assignments, so a learner whose next lesson depends on a review waits until the organization is active again. Learners who are already enrolled still get their lessons and reminders, and can submit work and unsubscribe. Platform admins are not restricted. From your own code, such as a subscription webhook, set `organization.status` to `Organization.Status.INACTIVE` or `Organization.Status.ACTIVE` and save.
- **`INACTIVE_ORGANIZATION_URL` setting**: Adds a link to that notice, for example to the page where a subscription can be renewed. Without it, the notice has no link.

### Changed

- **Draft and Published are now Inactive and Active**: This renames the organization statuses added in 7.30.0. Run `python manage.py migrate` when you upgrade; it converts existing organizations, so **drafts become inactive and their members can no longer edit them**. If you use organizations in draft to prepare them, make them active and turn off **Public Organization** instead. In the platform API, `status` is now `active` or `inactive`, `draft` and `published` are rejected when you create or update an organization, and `?status=` no longer recognizes them and returns every organization. In Python, `Organization.Status.DRAFT` and `Organization.Status.PUBLISHED` are now `INACTIVE` and `ACTIVE`.
- **Only platform admins can change the status**: An organization's own admins see the status but can't edit it, and the platform API refuses the change with a 403.
- **The organization API enrolls no one in an inactive organization**: Creating an enrollment returns a 403. Unlocking gates still works.
- **Newsletters of an inactive organization are on hold**: They take no new subscribers, and scheduled sendouts wait. Those that fell due in the meantime are sent as soon as the organization is active again. If you use your own `SENDOUT_QUEUE`, add this check to it yourself.
- **The organization dropdown lists only active organizations**: Open an inactive one from the organizations page.
- **Google group enrollment checks the organization**: Enrolling a group now returns a 404 if the course does not belong to the organization in the URL.

## [7.30.1] - 2026-12-25

### Security

- **Assignment submissions could take other people's private files**: Fixed a vulnerability where a learner with an assignment link, who knew or guessed where another private file was stored, could submit that file as their own, including one from another organization. The original was deleted, and staff who review the learner's assignment could open the file. A submission now only accepts files uploaded for that same assignment. All versions from 0.3.9 to 7.30.0 are affected. Upgrading is recommended for all users. Thanks to [@Yanchon918s](https://github.com/Yanchon918s) for the report. (GHSA-487m-9v6q-hxqq)

  Upgrading does not bring back files that were already taken. To find submissions whose file is missing, and submissions that may show an old version (see below), run this in `python manage.py shell`:

  ```python
  from django_email_learning.models import AssignmentSubmission
  from django_email_learning.services.utils import PRIVATE_FILE_STORAGE

  for submission in AssignmentSubmission.objects.exclude(file_submission=None).exclude(file_submission=""):
      name = submission.file_submission.name
      if not PRIVATE_FILE_STORAGE.exists(name):
          print("File missing:", submission.pk, name)
      elif len(PRIVATE_FILE_STORAGE.listdir(name.rsplit("/", 1)[0])[1]) > 1:
          print("Several files, check for a newer one:", submission.pk, name)
  ```

  A missing file can also have another cause, such as a manual cleanup. Several files are normal when a learner resubmitted a file with a different name.

### Fixed

- **Reviewers saw the old file after a resubmission**: When a learner resubmitted a file with the same name as before, the submission kept showing the earlier file. It now shows the new one. Resubmissions made before upgrading are not corrected, but the newer file is still in the same folder of your private file storage.
- **Clear message when a submitted file is refused**: A file that is missing or larger than 10 MB now shows the learner what is wrong. It used to cause a server error.

## [7.30.0] - 2026-12-25

### Added

- **Draft organizations**: An organization now has a status, **Draft** or **Published**, so you can prepare it before anyone outside sees it. A draft's organization page and course pages return 404, even if it is set to public. Its public setting is kept and applies once you publish. Existing organizations become published, and new ones are published unless you choose Draft. Run `python manage.py migrate` when you upgrade.
- **Drafts take no new sign-ups**: Enrolling through the public form, a form embedded on another site or an email to the course is turned off for a draft. Enrollment emails are ignored without a reply and are not picked up after publishing. Members and the organization API can still enroll learners, and learners who already signed up can confirm, get their emails and unsubscribe. Newsletter sign-ups stay open. If you use your own `IMAP_INTERFACE`, add this check to it yourself.
- **Status in the organization form and list**: Set the status when you create or edit an organization. The organizations page labels drafts and has a filter for published or draft organizations, which works together with the search.
- **`status` in the platform API**: Organization responses include `status` (`draft` or `published`). You can send it when you create or update an organization, and filter the list with `?status=draft` or `?status=published`.

### Changed

- **`cryptography` 50.0.2 → 51.0.1**: Installs now require `>=51.0.1,<51.1.0`, so `cryptography` is updated when you upgrade. If your project pins an older version, change that pin first.
- **Development dependencies**: `mypy` 2.4.1 → 2.5.0, `types-qrcode` 8.2.0.20260518 → 8.3.0.20261218 and `@testing-library/jest-dom` 7.0.1 → 8.0.0. `django-email-learning` does not install any of them.

## [7.29.1] - 2026-12-24

### Security

- **Indirect dependencies of the `ai` and `google` extras**: The versions this project is developed and tested with now include the fixes for known vulnerabilities. Upgrading `django-email-learning` does not update these packages in an existing environment, so if you installed either extra, update them yourself. A basic install does not include them.
  - Both extras: `certifi` 2026.2.25 → 2026.11.20 (critical) and `idna` 3.11 → 3.22 (moderate)
  - `ai`: `anyio` 4.12.1 → 4.16.0 (critical)
  - `google`: `oauthlib` 3.3.1 → 4.0.1 (high), `pyasn1` 0.6.4 → 0.6.5 (high), `urllib3` 2.6.3 → 2.8.1 (high) and `requests` 2.32.5 → 2.34.2 (moderate)
- **Development dependencies**: `virtualenv` 20.35.4 → 21.19.0 (high), `filelock` 3.20.0 → 4.7.0 (moderate), `sqlparse` 0.6.0 → 0.6.1 (moderate) and `pygments` 2.19.2 → 2.21.1 (low). `django-email-learning` does not install any of them, but Django itself uses `sqlparse`, so update it in your own environment too.

## [7.29.0] - 2026-12-24

### Added

- **Welcome screen for new organizations**: Until an organization has a course, its dashboard shows one main action, creating the first course, and the four steps to a first learner. Viewers still see the normal dashboard.
- **What needs you, at the top of the dashboard**: A list of assignments waiting for review, learners who haven't confirmed their enrollment, and courses that are ready to enable, each with a button to where you handle it. People only see what their role can act on. Unconfirmed learners are listed from 1 to 30 days after they enroll.
- **Your courses on the dashboard**: The five newest courses, with how many learners have finished. A course without learners links to its next step instead, for example "Enable the course". The enrolled learners total also shows how many joined in the last week.
- **Help and guides link**: The platform menu links to this package's documentation. Set the new `HELP_URL` setting to your own help page, or to `None` to remove the link.
- **"Unverified" in the learners filter**: The status filter on the learners page can now show learners who haven't confirmed their enrollment.

### Changed

- **Setup steps lead to a first learner**: The dashboard used to count an empty, disabled course as done. It now lists creating a course, publishing a lesson, enabling the course and enrolling a learner, with a button on the next step. Everyone who can edit courses sees these steps; the organization setup list is only shown to organization admins.
- **"Create course" on the dashboard opens the form directly**: After you save, it continues to the new course.
- **Clearer message on disabled courses**: If nothing is published yet, the message on the course page says to publish a lesson first. Viewers are no longer offered to enable the course.
- **New dashboard sections**: `DASHBOARD.SECTIONS` accepts `needs_attention` and `courses`, and both are in the default list. If you set `SECTIONS` yourself, add them to show the new lists. The welcome screen is part of `setup_progress`.

## [7.28.0] - 2026-12-24

### Added

- **Search on the organizations page**: A search box above the list filters organizations as you type. It matches any part of the name, regardless of case.
- **Pagination on the organizations page**: The list now shows 20 organizations per page.
- **Search and pagination in the platform API**: `GET /organizations/` accepts `search`, `page` and `page_size` (default 20, maximum 100). Paginated responses also include `count`, `page`, `page_size`, `total_pages` and `has_more`. Requests without `page` or `page_size` still return every organization.

### Changed

- **"Add an Organization" button moved**: It is now at the end of the search row, and the page goes to the new organization after you create one.
- **Organizations are always listed in the order they were created**: Before, the order was not guaranteed. This also applies to the organization switcher.

## [7.27.0] - 2026-12-24

### Fixed

- **Enrolling in a course ignored the newsletter subscriber limit**: A learner who opted in to the newsletter while enrolling was subscribed even when the newsletter had reached `NEWSLETTERS.MAX_SUBSCRIBER_PER_NEWSLETTER` (default 500). Now the learner is still enrolled but not subscribed, and a warning is logged. This applies to the public and embedded enrollment forms and the organization API, whose responses are unchanged. Newsletters already over the limit keep their subscribers, but new opt-ins are skipped until there is room.

  If you override `get_max_subscribers()` to set your own limit, add the same override to `EnrollView`, `EmbeddableEnrollView` and the organization API's `EnrollmentsView`. Otherwise enrollments use the limit from the setting.

- **Newsletter settings documentation**: The newsletter page named a setting that doesn't exist, `MAX_SUBSCRIBERS`, and said there was no limit by default. The setting is `MAX_SUBSCRIBER_PER_NEWSLETTER` and defaults to 500.

### Changed

- **Full newsletters are no longer offered when enrolling**: The organization page hides the newsletter checkbox for a course whose newsletter is full. The embedded enrollment form still shows it.

## [7.26.1] - 2026-12-24

### Security

- **Course updates could use another organization's newsletter or IMAP connection**: Fixed a vulnerability where an admin, editor or instructor of one organization could link their course to a newsletter or IMAP connection belonging to another organization. Learners who opted in on that course were then added to the other organization's newsletter. Both are now looked up within the course's own organization. Upgrading is recommended for all users, especially installations with more than one organization. Thanks to [@rix4uni](https://github.com/rix4uni) for the report. (GHSA-p46h-xccv-r9x4)

  Upgrading does not remove links that already exist. This query finds the affected courses:

  ```python
  from django.db.models import F, Q
  from django_email_learning.models import Course

  Course.objects.filter(
      (Q(newsletter__isnull=False) & ~Q(newsletter__organization_id=F("organization_id")))
      | (Q(imap_connection__isnull=False) & ~Q(imap_connection__organization_id=F("organization_id")))
  )
  ```

- **Formula injection in CSV exports**: Fixed a vulnerability where a learner could enroll by email with an address that a spreadsheet would treat as a formula when an admin opened an exported CSV file. In the analytics and newsletter subscriber exports, text that starts like a formula (for example with `=`, `+`, `-` or `@`) now gets a leading `'`. Allow for this if you import these files into another tool. Upgrading is recommended for all users. Thanks to [@nicholaswilliamsons09](https://github.com/nicholaswilliamsons09) for the report. (GHSA-fv79-h2cq-c8pr)
- **Development dependencies**: `cross-spawn` 7.0.6 → 7.1.2 (critical), `parse5` 8.0.1 → 8.1.1 (high), `zod` 4.3.6 → 4.6.7 (high) and `semver` 6.3.1 → 6.3.2 (moderate) clear all open `npm audit` findings. None of them reaches the served assets or installs of `django-email-learning`.

### Fixed

- **Unknown newsletter or IMAP connection on course update**: The course update API now returns a 409 with an error message instead of a 500 when the given ID does not exist.

### Changed

- **Frontend dependency updates**: `@tiptap` 3.31.3 → 3.35.3, `@mui/material` and `@mui/icons-material` 9.5.0 → 9.6.0, `@mui/lab` 9.0.0-beta.10 → 9.0.0-beta.11, `@mui/x-charts` 9.17.0 → 9.20.0, `@melloware/coloris` 0.25.1 → 0.26.0, the `@fontsource-variable` fonts 5.3.0 → 5.3.2 and `terser` 5.51.3 → 5.51.4.
- **Python dependency updates**: `qrcode` 8.2 → 8.3.1, `google-auth-oauthlib` 1.5.0 → 1.6.0 and `pytest-env` 1.8.5 → 1.11.2 in `poetry.lock`. The version ranges for installs are unchanged.

## [7.26.0] - 2026-12-23

### Security

- **Stored XSS in assignment submissions**: Fixed a vulnerability where a learner could upload an HTML or SVG file that was served inline and could run scripts in a reviewer's authenticated session. Private files are now served as downloads with `X-Content-Type-Options: nosniff`. Upgrading is recommended for all users. Thanks to [@p-w](https://github.com/p-w) for the report and fix. (GHSA-g7xf-q76j-767j)

## [7.25.1] - 2026-12-19

### Changed

- **Dependency updates**: Updated some Python and JavaScript dependencies. No code changes.

## [7.25.0] - 2026-11-25

### Changed

- **Add new Open AI GPT 6 models to replace the deprecated models.** gpt-6-luna, gpt-6.1-terra and gpt-6.1-sol models are added to the Language models enum.

## [7.24.1] - 2026-11-13

### Changed

- **Return 410 Gone for expired quizzes.** Expired quizzes now return a 410 status instead of a 500 server error.

## [7.24.0] - 2026-11-08

### Changed

- **Code style in email updated.** style of code blocks in email is update to use dark background smaller font and spacing adjustment.

## [7.23.1] - 2026-11-03

### Fixed

- **Lesson progress layout fixed for email clients.** The flex-based progress style from the previous release isn't supported by some email providers, so it no longer uses flex.

## [7.23.0] - 2026-11-03

### Changed

- **Email template and lesson styling updated.** Minor adjustments to the base email template's width, padding, and font size. The lesson progress and title section also has a new look.

## [7.22.0] - 2026-10-23

### Added

- **Gates can email learners as soon as they unlock.** The gate editor has an **Email learners when the gate unlocks** switch under the message, off by default. When it's on, the gate has an unlocked message with its own subject, which defaults to the gate's title, and the same buttons as the gate message. It is sent once, straight after the unlock commits, whether the learner was waiting at the gate or hasn't reached it yet, for example to confirm a payment. It is not sent when a timeout continues past the gate, or to an enrollment that is still unverified. A failure to send it is logged and does not undo the unlock. The platform API takes and returns `unlocked_subject` and `unlocked_message` on gates; empty sends nothing. Run `migrate` after upgrading.
- **The gate editor can show your own components.** List them in `GATE_EDITOR.CUSTOM_COMPONENTS` in `DJANGO_EMAIL_LEARNING`, each with a `TAG_NAME`, `SCRIPT_URL` and `STYLE_URL`, for example to unlock a gate when a learner pays through your payment provider. The editor creates each one below the gate's settings with `organization-id`, `course-id`, `content-id` (left off until a new gate is saved) and `can-edit` attributes. Override `CourseView.get_gate_editor_components()` to choose them per course.

## [7.21.1] - 2026-10-22

### Security

- **`dompurify` updated to 3.4.17**: picks up the fixes for three critical advisories. [GHSA-cg2g-xh64-v4q7](https://github.com/advisories/GHSA-cg2g-xh64-v4q7): with `SAFE_FOR_TEMPLATES`, template expressions split across nodes survived in attached shadow root content on the DOM output modes. [GHSA-mrv2-3pqr-j5jr](https://github.com/advisories/GHSA-mrv2-3pqr-j5jr): with `IN_PLACE` sanitizing, a hook that removed a parent or sibling node left the event handlers of the detached subtree armed, which completes the fix for GHSA-p98j-92pf-mc4p from 7.6.1. [GHSA-c6gr-qvv4-5v3f](https://github.com/advisories/GHSA-c6gr-qvv4-5v3f): the guard against SMIL `attributeName=href` was skipped when `PARSER_MEDIA_TYPE` was `application/xhtml+xml`. 3.4.16 was inside the affected ranges. It is a runtime dependency that ships in the served assets, so the `package.json` floor is raised from `^3.4.16` to `^3.4.17` and a fresh install cannot resolve back to a vulnerable version.
- **Development dependencies**: `vite` 8.2.2 → 8.3.5 clears six advisories (high). Among them are cross-origin script execution through custom middleware, files outside `server.fs.allow` being served, and command execution through `launch-editor`'s handling of editor CLI flags. `rolldown`, `postcss` and `nanoid` move with it. Vite only runs the frontend build and dev server, so none of this reaches the served assets or installs of `django-email-learning`. `npm audit` on the frontend now reports no vulnerabilities.

## [7.21.0] - 2026-10-22

### Added

- **The organization page can show your own tabs.** List them in `ORGANIZATION.CUSTOM_TABS` in `DJANGO_EMAIL_LEARNING`, each with a `NAME`, a `LABEL`, and the `SCRIPT_URL`, `STYLE_URL` and `COMPONENT_TAG` of a custom element, the same way as the sidebar and dashboard custom components. They come after the built-in tabs, and `?tab=<NAME>` opens one, so it can be linked to. Override `SingleOrganization.get_organization_custom_tabs()` to build them per organization.

## [7.20.0] - 2026-10-16

### Added

- **Courses can show an optional price.** The course form has a **Price** section with an amount (up to two digits after the decimal point), a currency picked from the ISO 4217 codes, and an optional subtitle. Use the subtitle to tell learners how the price applies, for example "Paid from the first lesson", "First 3 lessons free, then paid" or "One-time payment". The public course page shows the price, formatted for the currency, with the subtitle under it, above the enroll button, and adds it to the page's structured data as an `Offer`. The price is information only and nothing charges learners; take payments yourself, for example behind an enrollment or content gate. The course API takes and returns `price`, `price_currency` and `price_subtitle`; a price needs a currency, a subtitle needs a price, and sending null clears a field. Leave the price empty to show none, as before. Run `migrate` after upgrading.

## [7.19.1] - 2026-10-16

### Changed

- **The enrollment-verified page invites the learner to share the course.** Under the success message, it shows the same "Share this course" buttons as the public course page, in place of "You can now close this window". Courses without a public page keep the close-window hint, so the learner is never given a link that doesn't open. The error and unsubscribe pages are unchanged.

## [7.19.0] - 2026-10-16

### Added

- **The `send_enrollment_reminders` command reminds learners who haven't verified their enrollment.** Each unverified enrollment in an enabled course is reminded once, between 24 hours and 7 days after enrolling. In a course confirmed by email link, the learner gets a built-in reminder with a fresh verification link, and the IMAP verification code where the course has an IMAP connection. Enrollments older than the window are never reminded, so the first run doesn't email learners who abandoned their enrollment long ago. The window is set with `ENROLLMENT_REMINDERS` (`AFTER_HOURS`, `MAX_AGE_DAYS`) in `DJANGO_EMAIL_LEARNING`, and `--hours` / `--max-age-days` override it for one run. It can also be triggered through the jobs API at `/api/jobs/send_enrollment_reminders/`. A reminder is recorded on the enrollment as it is sent, so later runs skip it, and a failed send is retried on the next run. Schedule it alongside `deliver_contents`, for example hourly.
- **Gated courses can send their own reminder.** The emails tab has a **Send a reminder** switch under the enrollment email, off by default. When it's on, the reminder has its own subject and body, with the same placeholders and buttons as the other emails. An empty message sends nothing.
- **Reminders show in the learner's timeline.** It shows *Enrollment Reminder Sent* and, the first time the learner opens it, *Opened Enrollment Reminder*. Both say whether it was the verification reminder or a gated course's reminder.
- **Admins can verify any unverified enrollment from the learners page.** In a course confirmed by email link, the enrollment view shows a **Verify enrollment** button for a learner who can't use their link. The enrollment becomes active and the learner gets the welcome email, without following the link. The timeline shows *Enrollment Confirmed* and which admin did it. `POST /api/platform/organizations/<id>/enrollments/<id>/confirm/` no longer returns `409` for courses without an enrollment gate.

### Fixed

- **Verification links no longer expire.** They expired an hour after the email was sent, so a learner who opened it later couldn't verify, and their enrollment stayed unverified. Links in emails sent before this release still expire. Learners whose enrollment is less than `MAX_AGE_DAYS` old get a working link in their reminder; run `send_enrollment_reminders --max-age-days <n>` once to reach older ones.

Run `migrate`. The migration only adds fields, all nullable or with defaults.

## [7.18.0] - 2026-10-16

### Added

- **Courses can confirm enrollments through an enrollment gate instead of the learner's verification link.** Under the course's new "Enrollment confirmation" setting, *Email link* is the default and works as before. With *Enrollment gate*, a new enrollment waits until an outside system confirms it, for example once a payment clears. The gate has its own key, which can't match the key of a gate in the course. Your system confirms an enrollment with the existing `POST /api/v1/enrollments/<id>/unlock/`, naming that key. The enrollment then becomes active, its first content is scheduled and the welcome email goes out. Calling it again changes nothing. Organization admins can also confirm from the enrollment view on the learners page (`POST /api/platform/organizations/<id>/enrollments/<id>/confirm/`). In a gated course, learners can't verify themselves by link or IMAP reply. Enrollments started active by an admin, a Google Groups import or the organization API with `verified: true` skip the gate as before.
- **Editable enrollment and welcome emails.** The course edit form has a new "Enrollment & welcome emails" tab. The welcome email, sent once an enrollment is confirmed, can always be edited. In a gated course you can also edit the enrollment email, which is sent on enrollment in place of the verification email. Courses confirmed by email link keep the built-in verification email, so the link can't be removed. Subjects and bodies take `{{ course_title }}` and `{{ organization_name }}` placeholders, and buttons can carry the learner's enrollment id and email. A course that hasn't edited an email sends the default, in the course's language. **Restore default** puts it back.
- **The learners page shows enrollments waiting at the enrollment gate.** The list shows *Waiting at the enrollment gate* instead of *Unverified*. Once an enrollment is confirmed, the timeline shows *Enrollment Confirmed* and how: through the API, or by which admin.
- **Opens of the first enrollment email are tracked.** The verification email and the enrollment email now carry a tracking pixel. The learner's first open shows in the timeline as *Opened Enrollment Email*, naming which email it was.
- **The public enroll endpoint returns `confirmation` (`"link"` or `"gate"`)** alongside `"status": "enrolled"`. The public course and organization pages, and the embeddable form, tell learners of a gated course that the next steps were emailed to them, instead of asking them to verify.
- New documentation page: *Enrollment Confirmation and Emails*.

### Changed

- **The welcome email is rendered from the course's content.** It used to be a fixed template, and its default content is the same text. The course image still shows above it, and the newsletter unsubscribe line still follows it.

Run `migrate`. The two migrations only add fields, all nullable or with defaults. Enrollments confirmed before this release have no confirmation source recorded, so their timeline still shows *Learner Verified Email*.

## [7.17.1] - 2026-10-15

### Changed

- **Clicking a learner on the learners page opens their progress directly when there's only one enrollment to show.** With a course selected in the filter, it opens the learner's enrollment in that course. A learner with a single enrollment opens it instead of a one-row course list. Learners with several enrollments and no course selected still get the list.
- **The learners list API returns `enrollment_id` when filtered by `course_id`**, alongside the existing `enrollment_status` and `enrollment_progress`.

### Fixed

- **A learner who re-enrolled in a course now shows their latest enrollment when the learners page is filtered to it.** The list picked one of their enrollments in the course in no fixed order, so a row could show the status and progress of an old deactivated enrollment.

## [7.17.0] - 2026-10-15

### Changed

- **The learners page now opens filtered to active enrollments.** The status filter starts on "Active" rather than "All Statuses". A `status` value in the URL still takes priority, and "All Statuses" can still be picked.
- **An organization with only one course has that course selected on the learners page.** The course filter starts on that course rather than "All Courses", so the list shows each learner's progress in it. A `course_id` in the URL still takes priority. The list waits for the courses to load, so it is fetched once with the default applied.
- **Reset on the learners page returns the filters to these defaults** rather than clearing them, and the button only shows when the filters differ from the defaults.

## [7.16.1] - 2026-10-13

### Fixed

- **The page a learner opens to answer a decision point now works in the published package.** The build script left `decision_public.html` out of the templates it rewrites, so the packaged page still pointed at the Vite dev asset instead of the built script and stylesheet. The page has been broken this way since decision points were added in 7.2.0.

## [7.16.0] - 2026-10-13

### Added

- **`GateUnlockSource.INTEGRATION`, for gates unlocked by the host project's own code.** A project that unlocks gates itself - for example from a payment provider's webhook - can pass it to `unlock_gate()` rather than recording the unlock as `api` or `admin`. The learner's timeline shows it as "Unlocked by an integration". Run `migrate`: the migration only updates the field's choices, so it doesn't touch existing rows.

## [7.15.1] - 2026-10-13

### Fixed

- **A gate unlocked before the learner reaches it no longer shows in their progress.** The learner already passed such a gate without stopping and without its message, but the timeline still showed "Gate reached" and the path a delivered gate step. Its delivery is now recorded as skipped (`canceled`) rather than `delivered`, and the path leaves out a gate that is unlocked but was never delivered. The "Gate unlocked" event still shows when and how it was unlocked. If the unlock lands while the gate's message is being sent, the delivery stays `delivered`, since the learner did get that email.

## [7.15.0] - 2026-10-11

### Added

- **Illustrations on the result of an AMP quiz or decision email.** After submitting in the email, a learner sees a small illustration above the result of a blocking quiz (passed, try again, retry tomorrow, or enrollment ended) and of a decision. A non-blocking quiz shows none, since its answer feedback is the content. The quiz and decision submit endpoints return the image's absolute URL as `illustration`, or `null`. The images ship as static files under `emails/`, so run `collectstatic` on deploy; they load from `SITE_BASE_URL`, which must be a public `https` address for Gmail to fetch them.
- **The result fades in** instead of appearing all at once.

### Changed

- **Buttons in AMP emails are flat and use the organization's brand colour.** Submit and Try again had a browser-default border and a fixed blue; they are now borderless, lighter (15px, medium weight, 8px corners) and drawn in the brand colour.
- **Button text and fill always contrast by at least 4.5:1 (WCAG AA).** Buttons in course content, newsletters and gate messages, the editor's preview of them, and the AMP buttons now choose dark or white text by actual contrast with the brand colour. Before, a brightness estimate put white text on many greens, cyans and blues at under 3.2:1. Where neither text colour reaches 4.5:1, the fill is shifted a shade darker or lighter until one does; most brand colours are used exactly as set. The text colour on the public pages' brand-coloured buttons is chosen the same way. The fallback for a missing brand colour is now `#4A5EC0`, the organization default.

### Fixed

- **After submitting in an AMP email, focus moves to the result,** and back to the questions on "Try again", rather than staying on the button that was just hidden. This targets scrolling in Gmail's mobile app that sometimes needed a second tap after submitting.
- **"Try again" sat a blank line too far below its message.**

## [7.14.1] - 2026-10-11

### Changed

- **A gate's message email no longer repeats the gate's title above the message.** The title is already the subject, so the body now opens with the message itself. The plain-text part drops its title line too. Projects that override `emails/gate.html` or `emails/gate.txt` are unaffected.

## [7.14.0] - 2026-10-10

### Changed

- **Branching reads a course's structure in a fixed number of queries.** The new `django_email_learning.services.course_graph.CourseGraph` holds one course's contents, tracks and routing rules, each read in a single query the first time something needs it and discarded with the request or job that built it — nothing is cached between requests, so every process reads the same rows. The walk to the next content, where a track rejoins, a track's ancestry and `Course.validate_branching()` are all answered from it, so their cost no longer grows with how deeply tracks nest or how many tracks and rules a course holds: re-checking a course is three queries, a step on a course that does not branch stays one, and leaving the innermost of ten nested tracks is two.
  - `ContentTrack.clean()` and `ContentTransition.clean()` run their checks against other rows through the same graph, so each rule on where a track may branch and rejoin is written once. `Course.validate_branching()` re-checks those rules; checks on a row's own fields still run when that row is saved.
  - `ContentTrack.ancestors()` and `ContentTrack.continuation()` become `CourseGraph.ancestors(track)` and `CourseGraph.continuation(track)`, and `CoursePath` gives way to `CourseGraph.for_courses()` with `content_sequence_service.first_in(graph)` and `remaining_after(graph, content)` — one walk now serves both delivery and progress.

### Fixed

- **The embed script can now be loaded in CORS mode.** `del-enroll-form.js` was served without `Access-Control-Allow-Origin`, so any page fetching it in CORS mode had it blocked and the widgets never rendered. That covers a `type="module"` import, a `crossorigin` attribute or an SRI hash — and Astro, for one, turns a plain `<script src>` into a module import unless it is marked `is:inline`. The script is generic and credential-free, so it is now served with `Access-Control-Allow-Origin: *`.
- **Embed endpoint errors are readable cross-origin.** A request with an unknown embed token got its 404 without CORS headers, so the widget saw an opaque network failure rather than the response. `PublicCorsMixin` now wraps the token check, and a preflight answers `204` without resolving the token, so it reveals nothing about which tokens are valid. With `EMBEDDABLE_ENROLLMENT_ENABLED` off, a preflight still gets the same `404` as any other request.

## [7.13.1] - 2026-10-10

### Fixed

- **"What's coming up next?" in lesson emails** now describes an assignment, a decision or a gate. Before, only a following lesson or quiz got a line, so the others left the heading with nothing under it. A gate names what the learner is waiting on, such as "Payment", instead of a delay, and a gate the learner has already unlocked is skipped in favour of what follows it. The new lines are translatable strings.

## [7.13.0] - 2026-10-09

### Added

- **Share buttons on the public course page.** The enroll card has a "Share this course" row with links for X, LinkedIn, Facebook, WhatsApp, Telegram and email, and a button that copies the course link. Where the browser supports it, one more button opens the phone's or browser's own share menu. The success message shown after enrolling asks the learner to share the course too. These are plain share links, so the page loads no scripts from the social networks. The labels are new translatable strings.
- **The course page's app context** includes `shareUrl`, the course's canonical public URL.

### Changed

- **The course page's `og:url`** is now the canonical course URL. Before, it repeated whatever address the visitor arrived on, so query strings such as `?utm_source=...` were copied into link previews.

## [7.12.0] - 2026-10-09

### Added

- **Gates: course content that holds learners until something outside the course happens.** A gate is a new content type for making the rest of a course depend on a payment, an account being created or a form being submitted. Learners who reach a gate wait there until it is unlocked. A gate has a title, a key unique within its course (such as `payment`), and an optional message emailed as the learner arrives. It can also have a timeout counted from when the learner reaches it; when it runs out, the gate either deactivates the enrollment, with the new reason `gate_expired` and an email saying so, or lets the learner continue. Migration `0037` adds the `Gate` and `GateUnlock` models. See the new *Gates* page in the docs.
  - **Unlocking from your own system:** `POST /api/v1/enrollments/<id>/unlock/` with `{"gate": "<key>"}`, under a new `enrollments:update` API key scope. Without `gate`, it unlocks the gate the learner is waiting at. A gate can be unlocked before the learner reaches it, so they pass straight through when they get there. Unlocking again changes nothing and answers `already_unlocked`, so retried webhooks are safe.
  - **Unlocking from the platform:** organization admins get an **Unlock** button in the enrollment view.
  - **A waiting enrollment stays `active`.** The platform shows it as *Waiting at gate*: the learners list gains a **Waiting** status filter, and the enrollment's path and timeline show when the learner reached the gate and who unlocked it. Organization API enrollment responses include `waiting_at_gate`.
  - **Waiting learners don't count toward the learner cap**, and unlocking never checks the cap, so a learner who has paid is never held back because the organization filled up in the meantime.
  - **Signals:** `gate_reached` and `gate_unlocked` in `django_email_learning.signals` let a project react in code, for example by starting a checkout when a learner arrives. Both are sent after the transaction commits.
  - **The public course page** shows lessons behind a published gate with a lock and "Unlocks after …".
- **Buttons in the content editor.** A new **Insert Button** tool adds a button that links to any page, and can add the learner's **enrollment ID** and **email** to the link's query string. The values are filled in for each learner as the email is sent, and are never stored in the content. Parameter names can be changed to whatever the page expects, such as `client_reference_id` and `prefilled_email` for a Stripe payment link. A value that isn't available is left off: newsletters have no enrollment, and neither does a lesson an admin sends to themselves. Buttons work in lessons, gate messages and newsletters, are drawn in the organization's brand colour, and can be aligned left, centre or right. In the editor a button is selected rather than followed when clicked, and is edited from an icon that appears on hover.

### Changed

- **Projects that override the `emails/lesson.html` template** should render `{{ lesson_content|safe }}` in place of `{{ lesson.content|safe }}`, so the lesson's buttons get their learner values and styling. `lesson` is still in the context, so an override that keeps the old line still renders, just with buttons shown as plain links. `emails/lesson.txt` now renders `lesson_text`.
- **Platform pages' app context** includes the active organization's `brandColor`.

### Fixed

- **Plain-text lesson emails were double-escaped.** Text such as "Fish & chips" arrived as `Fish &amp;amp; chips`, and the unsubscribe link contained `&amp;` in place of `&`, which broke it in text-only mail clients. Plain-text lesson and gate emails are now real text, with block elements on lines of their own.
- **The plain-text part of a newsletter was the raw HTML body.** It is now text.
- **Creating course content that is refused on save left its lesson, quiz or other content behind.** Creating content is now all-or-nothing.

## [7.11.1] - 2026-10-07

### Fixed

- **`source-map-js` updated to 1.2.2** — picks up the fix for [GHSA-68fv-2mgg-jv7q](https://github.com/advisories/GHSA-68fv-2mgg-jv7q) (high): crafted section offsets in an indexed source map could block the event loop, a denial of service. 1.2.1 was inside the affected `>=1.0.0 <1.2.2` range. It reaches the project as a development dependency, through `vite` (via `postcss` and `sass`) for the frontend build and through `jsdom` for the frontend tests, so it never ships in the served assets or in installs of `django-email-learning`. Only `frontend/package-lock.json` moves, and `npm audit` on the frontend now reports no vulnerabilities.

## [7.11.0] - 2026-10-07

### Added

- **Sendouts with nobody to send to are skipped.** A sendout that fell due while its newsletter had no confirmed subscribers got no deliveries, so nothing ever completed it: it stayed Scheduled for good and was claimed again on every poll, and enough of them could fill the 50-sendout claim batch and keep other sendouts from going out. Such a sendout now moves to a new **Skipped** status with `skipped_reason="no_confirmed_subscribers"`, and a `sendout_skipped` metric is emitted with the reason. Subscribers who confirm later don't receive it. A sendout that already has deliveries is never skipped, so one partway through sending still finishes even if everyone has since unsubscribed. Migration `0036` adds the `skipped_reason` field; `blocked_reason` is unchanged.
  - **The platform shows the reason** as a tooltip next to the Skipped status, and a skipped sendout has no delete button. The API returns `skipped_reason`, accepts `?status=skipped`, and answers `409` to editing or deleting a skipped sendout, as it does for a sent one.
  - **Custom metric recorders** get a new `sendout_skipped(sendout_id, newsletter_id, reason)` method on `MetricRecorderProtocol`. Recorders that subclass the protocol inherit a no-op; ones that don't need to add it.

### Fixed

- **A sendout can't be scheduled in the past.** Creating one with a date that had already passed was accepted and sent on the next job run. The API now answers `400` ("Scheduled date must be in the future."), and the sendout dialog refuses to save it and greys out past times in the date picker. When editing, only a changed date is checked, so a sendout whose date has passed, such as a blocked one, can still have its subject or body fixed without being rescheduled.
- **Blocked and skipped sendouts no longer hold up the rest of the queue.** When every sendout in a claimed batch was blocked by `SENDOUT_ALLOWED_RESOLVER` (or, now, skipped), the job ended its run without looking further, so due sendouts behind them waited for the next run. The queue now claims the next batch straight away.

## [7.10.0] - 2026-10-06

### Changed

- **A course needs published content to be enabled.** Before, any content was enough, even if none of it was published, so an enabled course could take enrollments it had nothing to send. Content published only inside a track does not count, because every enrollment starts on the main path. On the course page, the disabled banner only links "enable it" once there is published content.
- **A course is disabled when its last published content goes.** Unpublishing or deleting the last published content on the main path, or moving it into a track, disables the course, and the course page shows it as disabled straight away. Courses that are already enabled without published content stay enabled until their content next changes.

## [7.9.0] - 2026-10-05

### Changed

- **The course content table is tidier.** Rows varied in height and carried a lot of controls: a Type column of stacked chips, an edit pencil on every title, and one to three action icons with delete first.
  - **The type is an icon before the title**, with its name as a tooltip, and the Type column is gone. Practice, the attempt limit and branching are one muted line under the title instead of chips, so rows keep one height.
  - **Clicking anywhere on a row opens the content.** Its actions sit in a "⋯" menu: edit, move to another track, send a lesson to yourself, and delete, last and in red. The publish switch, the menu and the drag handle keep their own clicks.
  - **Unpublished content is muted** and labelled "Not published".
  - **Tracks use their colour from the Flow view**: a track's header, its rows and its "Rejoins at" or "Ends the course" line share it, in place of two shades of the primary colour. Once a course has tracks, main path rows get a neutral grey edge of their own, so a track reads as branching off it.
  - **The drag handle shows when hovering a row**, and always on touch screens.

### Fixed

- **Progress bars use the primary colour instead of a gradient.** A theme override painted every progress bar with a primary-to-secondary gradient, which also hid the green that the quiz analytics give a correct answer's bar. Bars are now the primary colour, or the colour a page sets for them.

## [7.8.2] - 2026-10-05

### Changed

- **The course page's enrollment figures take less space.** Total, active and weekly enrollments had a full-width bar of their own above the tabs. They are now small boxes at the start of the row with the public course page and "Add to your site" buttons. As before, they are hidden on screens narrower than the `md` breakpoint (900px) and while the course is disabled.

## [7.8.1] - 2026-10-05

### Fixed

- **Scrolling over the course flow map scrolls the page instead of zooming the map.** With the pointer over the map, the mouse wheel zoomed it, so scrolling down a course page could zoom the map by accident. The map now zooms only with Ctrl held (Cmd on macOS), or with a trackpad pinch; the zoom buttons, double-click and dragging to pan are unchanged.

## [7.8.0] - 2026-10-05

### Added

- **The `LOGO` setting takes a `MARK` variant**, the logo without its text, with `LIGHT_BACKGROUND` and `DARK_BACKGROUND` like the lockups. It is shown in the collapsed platform sidebar. Without it the `VERTICAL_LOCKUP` is shown there, and without any custom logo the library's own mark.

### Changed

- **The platform sidebar collapses to an icon-only drawer on medium screens.** From the `md` breakpoint (900px) up to `xl` (1536px) the 250px sidebar took a large share of the width; it is now 64px wide, showing each page's icon with its name as a tooltip, and the logo mark in place of the full logo. A small arrow on it opens the full sidebar, with the organization selector, over the page content, and an arrow on that collapses it again. From `xl` up the full sidebar stays open as before, and phones keep the menu button in the top bar.

## [7.7.1] - 2026-10-05

### Fixed

- **An organization whose name contains an underscore can be saved.** The generated slug kept the underscores `slugify` leaves in a name, so `Acme_Academy` became `acme_academy`, which the slug validator rejects, and creating the organization raised a `ValidationError`. Runs of underscores and hyphens now become a single hyphen: `acme-academy`. Migration `0035` rewrites slugs already saved this way the same way, adding a `-2`, `-3`, ... suffix if the result is taken, so links to the old `/@acme_academy/` address stop working.

## [7.7.0] - 2026-10-05

### Changed

- **The public course page has a two-column layout with a sidebar.** The full-width 16:9 course image was about 640px tall, which pushed the title below the fold on laptop screens. The title and the course content (description, who it is for, topics, references) now fill the main column, and a sidebar beside it holds the course image, the enroll button, the provider and the instructors. The image keeps its 16:9 ratio at sidebar width, so nothing in it is cropped. RTL courses put the sidebar on the left.
  - **The sidebar sticks while it fits in the viewport**, keeping the enroll button on screen. When it is too tall to stick, it scrolls with the page and the fixed bottom enroll bar appears once the button leaves the screen, as before.
  - **On mobile the page is a single column**: title, the image card with the enroll button, the course content, then the provider and instructors.

### Added

- **Quick facts on the public course page's enroll card**: that the course is delivered by email, its number of published lessons, and its language in that language's own name.

## [7.6.1] - 2026-10-05

### Security

- **`dompurify` updated to 3.4.16** — picks up the fix for [GHSA-p98j-92pf-mc4p](https://github.com/advisories/GHSA-p98j-92pf-mc4p) (low): with `IN_PLACE` sanitizing, an `afterSanitize` hook that removed a node left the event handlers of the detached subtree armed, a path to DOM XSS. 3.4.15 was inside the affected `3.4.13 - 3.4.15` range. It is a runtime dependency that ships in the served assets, so the `package.json` floor is raised from `^3.4.12` to `^3.4.16` and a fresh install cannot resolve back to a vulnerable version.
- **Development dependencies**: `undici` 8.9.0 → 8.11.2, pulled in by `jsdom` for the frontend tests, clears ten advisories (high), among them denial of service, response splitting in the retry interceptor and a TLS certificate validation bypass in `BalancedPool`. `brace-expansion` 5.0.9 → 5.0.12, pulled in by `eslint`, clears three denial-of-service advisories (high). Neither reaches the served assets or installs of `django-email-learning`. `npm audit` on the frontend now reports no vulnerabilities.

## [7.6.0] - 2026-10-05

### Added

- **Organizations have a slug, and their public pages live at it**: `public/@<organization_slug>/` and `public/@<organization_slug>/courses/<course_slug>/`, under the prefix the library's URLs are included at. The slug is generated from the name when an organization is created — *Acme Academy* becomes `acme-academy` — and stays put when the organization is renamed, so shared links keep working.
  - **A taken or reserved slug gets the next free number**: `acme-academy-2`, `acme-academy-3`, ... A name with nothing to slugify, such as one written entirely in a non-Latin script, becomes `organization`. If another organization takes the slug between generating it and saving, the save picks the next free one and retries.
  - **`RESERVED_ORGANIZATION_SLUGS`** lists slugs no new organization is given, so no organization's page can pass itself off as the platform's own. It replaces the default list: `admin`, `administrator`, `api`, `help`, `official`, `platform`, `public`, `staff`, `support`, `system`.
  - **Staff can change a slug in the Django admin**, where a blank one is generated again from the current name. Slugs are lowercase letters, numbers and single hyphens, at most 50 characters.
  - **API**: `slug` on the platform's organization responses.
- **`PUBLIC_URL_NAMES`** lets a host project serve the public pages at its own address — the site root, say — by mounting `OrganizationView` and `CourseView` on its own routes and naming them here. `Organization.public_url`, `Course.public_url`, the platform's "public view" links and the pages' JSON-LD all reverse these names. The organization route takes an `organization_slug` kwarg and the course route `organization_slug` and `course_slug`.
- **`Organization.get_public_path()` and `Course.get_public_path()`** return the page's path whether or not it is currently public.

### Changed

- **The id-based public addresses redirect to the slug ones.** `public/organizations/<organization_id>/` and `public/organizations/<organization_id>/courses/<course_slug>/` answer with a permanent (301) redirect, keeping the query string. Their URL names, `organization_view` and `course_view`, still reverse. The redirect is only given while the organization (and course) is public — otherwise they return 404 as before, so a private organization's slug is never revealed.
- **The public views redirect to the address named in `PUBLIC_URL_NAMES`** when reached at any other, including the library's own `public/@<organization_slug>/` routes when the host serves the pages elsewhere. Subclasses that override `get_context_data` can read the resolved `self.organization` (`OrganizationView`) or `self.course` (`CourseView`), set in `get()`.

### Migrations

- `0032_organization_slug` adds `Organization.slug`, nullable and unique.
- `0033_populate_organization_slug` gives every existing organization a slug from its name, oldest first, so when two names slugify alike the older organization keeps the plain slug. It honours `RESERVED_ORGANIZATION_SLUGS`. Reversing it is a no-op.
- `0034_alter_organization_slug` makes the slug required.

## [7.5.0] - 2026-10-02

### Changed

- **The course page's content toolbar is one row.** The create actions — a button each for Add Lesson, Add Quiz, Add Assignment and Add Decision, plus Add Track — wrapped across the row beside the Enroll Learner menu, with the Table/Flow toggle on a second row below. They are now a single **Add** menu listing Lesson, Quiz, Assignment, Decision and, for admins and editors, Track, set apart below a divider. The view toggle sits on one side of the row and Add and Enroll Learner on the other.
- **The Add and Enroll Learner menus show an icon and a one-line description for each entry**, such as "Let learners choose their path" for Decision, or "Enroll one learner by email address" for Manual Email.
- **On mobile, Add and Enroll Learner each take a full-width row**, and their menus open as wide as the button. The Table/Flow toggle shows its icons only.
- **The Submitted Assignments tab shows once the course has a submission, and Course Analytics once it has an enrollment.** A new course offered both as empty tabs; enrolling the first learner from the Enroll Learner menu brings Course Analytics up straight away.

## [7.4.1] - 2026-10-02

### Fixed

- **The public course page lists only published lessons.** Its lesson list, and the `teaches` field of its JSON-LD, included the titles of unpublished lessons as well.
- **The flow view draws a track with no content.** A track that holds nothing — one a rule routes onto only to skip some of the main path before it rejoins — had no box, and the arrow onto it ran straight down the main path to where it rejoins, over the content it skips. It is now a box beside the skipped content holding a "No content - skips ahead" placeholder, with the route leading into it and an arrow back out to where it rejoins or to the end of the course. A track with no content that no rule routes onto is still left off the map.

## [7.4.0] - 2026-10-01

### Added

- **The public organization and course pages use the organization's own favicon** in place of the library's. When a logo is uploaded, a 64×64 transparent PNG is rendered from it — transparent margins trimmed, scaled without distortion and centred — and replaced whenever the logo changes. The pages fall back in order:
  - **the logo itself**, when there is no PNG: a vector (SVG) logo, which cannot be rendered, or a logo uploaded before this release;
  - **the vertical lockup** of the `LOGO` setting, for an organization without a logo. With both `LIGHT_BACKGROUND` and `DARK_BACKGROUND` set, each is offered behind a `prefers-color-scheme` media query so the browser picks the one drawn for its tab; with one, that one is used;
  - **the library's favicon**, as before.

  The other pages built on `public/base.html` keep the library's favicon, which can be replaced by overriding its new `favicon` block.
- **`generate_organization_favicons`** renders the PNG for every organization whose logo has none yet; run it once after upgrading so logos uploaded before this release stop serving at full size as favicons. `--all` re-renders every organization's.

### Migrations

- `0031_organization_favicon` adds `Organization.favicon`, an empty image field. Additive and reversible, with no data migration — `generate_organization_favicons` fills it for existing logos.

## [7.3.1] - 2026-10-01

### Fixed

- **The organization logo is centred on the public organization and course pages when the host site resets images to `display: block`** — Tailwind's preflight does, for one. Both pages centred the logo with `text-align` on its container, which only moves inline content, so under such a reset the logo sat flush left; on the organization page that showed on mobile, on the course page at every width. The logo now centres itself with auto margins, which holds whatever the host's CSS does to images.

### Changed

- **On mobile, the course page's enroll button sits below the course image, full width,** instead of over the bottom of it. The dark gradient laid over the image is dropped at that width too: it was there to keep the course title legible on the picture, and on mobile the title is shown above the image instead. Desktop is unchanged.

## [7.3.0] - 2026-09-21

### Added

- **A course can print up to four custom label/value pairs on its certificates** — "CPD Points" / "5", "Level" / "Advanced", or whatever the course awards. The **Certificate Fields** section of the course form edits them, and it is only shown while **Send Certificate on Completion** is on; switching the certificate off hides the fields and leaves them stored, so turning it back on restores them. Both halves of a pair are required, and each is held to the same rules as a course title (no URLs, control, zero-width or mixed-script characters).
  - **A certificate keeps the values it was issued with.** `Certificate.custom_fields` copies the course's fields as the certificate is created, and the certificate page renders that copy — editing or removing a field on the course never changes a certificate already awarded. Certificates issued before this release carry an empty list and render as they did.
  - **API**: `certificate_fields`, a list of `{"label", "value"}`, on `POST …/courses/`, `POST …/courses/<course_id>/` and every course response. On an update the list replaces the course's fields outright; `[]` clears them and omitting the key leaves them alone.

### Changed

- **The certificate's logo, issue date, QR code and number are pinned to the bottom of the sheet.** They were centred along with everything above them, so on a fixed-size sheet a long name — or the new certificate fields — pushed them over the border. The block above now gives up its own slack instead, and the footer sits in the same place whatever the certificate carries.
- **The certificate credits the issuing organization by name**, without the appended "Team".

### Migrations

- `0030_certificate_custom_fields_certificatefield` creates `CertificateField` and adds `Certificate.custom_fields`, defaulting to an empty list. Additive and reversible, with no data migration.

## [7.2.1] - 2026-09-14

### Fixed

- **Job threads no longer hold a database connection while idle.** `ThreadPoolJobExecutor` and the `DELIVERY_WORKERS` threads of `DeliverContentsJob` closed their connection only at the start of their next task, so between tasks each idle thread kept one checked out. With Django's connection pool (`OPTIONS["pool"]`) that starved the other threads of the same process — the request threads, when jobs are triggered over HTTP — until they failed with `PoolTimeout: couldn't get a connection`. Both now release the connection when the task ends, whether it succeeded or raised.

## [7.2.0] - 2026-09-14

### Added

- **Branching courses: learners can be routed down separate tracks** — by their quiz result, or by the answer they pick on a new decision point. A course without routing rules behaves exactly as before.
  - **Tracks** (`ContentTrack`) are named runs of content beside the main path. A track branches off the main path or another track, nested up to ten levels deep, and rejoins the course at a chosen content — only ever outward from where it sits — or ends the course. **Add Track** creates one, each track's header in the content table edits or deletes it (a track still holding content cannot be deleted), and **Move to** or the new **Track** field in the content forms places content on it.
  - **Routing rules** (`ContentTransition`) on a quiz or a decision point name a condition — `passed`, `failed`, `score_gte`, `score_lt`, `option_selected` or `default` — and a target track. They are checked in order and the first match wins; an `otherwise` rule must come last. The **Branching** tab of a quiz or decision point edits them, saved as a whole through `PUT …/contents/<content_id>/transitions/`. Rules only route by a result: when there is none — a deadline passing, unpublished content — the learner continues in order. Any rule, move, reorder or track edit that would rejoin a track at or before its branch point is refused.
  - **A quiz with routing rules routes on its first submission**, with no retry, no attempt limit and no two-strikes deactivation: failing is a destination rather than the end of the enrollment.
  - **Decision points** — the `decision` content type, backed by `DecisionPoint`, `DecisionOption` and `DecisionResponse` — ask one question with two or more answers and no right answer. They are sent like a quiz, with deadlines and reminders; the first answer is final, retires the link and routes the learner, and with `AMP_ENABLED` the email can be answered in place. A decision point is never blocking, so a missed deadline moves the learner on. **Add Decision** opens its form, and an answer a learner has already picked cannot be removed.
  - **Flow view** on the Content tab — a Table / Flow toggle, drawn with the new `@xyflow/react` frontend dependency — shows a branching course as a diagram: each track as a box, and every move a learner can make as an arrow labelled with its rule. Unpublished content is faded, and the routes it cannot take are dotted.
  - **Path taken** in the enrollment dialog on the Learners page, and a **Tracks** table on the course Analytics tab — routed onto it, finished, still on it, left the course — served by the new `GET /api/analytics/organizations/<organization_id>/track-breakdown/?course_id=<course_id>`.
  - **API**: `…/courses/<course_id>/tracks/` and `…/contents/<content_id>/transitions/` author tracks and rules, readable by every organization role and writable by admins and editors. The contents listing carries each content's `track_id` plus the course's `tracks` and `transitions`, and `GET …/enrollments/<enrollment_id>/` carries `path` and `has_branching`.

### Changed

- **Progress on a branching course is reported two ways.** `Enrollment.learner_progress_percentage()`, what learners are shown, is `None` for every learner on a course with any routing rule: no single total is right for everyone once a course routes anyone. `Enrollment.progress_percentage()`, what the platform reports, is measured against the learner's own route — what they have been sent plus what is still ahead of them — so it reaches 100% on a route that skips content, and can go down when a learner is routed onto a longer track. `bulk_progress_percentages()` still runs a fixed number of queries however many enrollments it covers.
- **Course content is reordered within one track at a time.** The reorder endpoint refuses a list spanning two tracks and rolls back with a 409 when the new order would break routing; the content table sends the new order once, on drop.
- **The course sequence rule lives in one place**, `content_sequence_service` (`first_content()` and `next_content()`), used by the delivery job, the quiz and assignment paths, the inactivity job, enrollment activation and the "up next" teaser in lesson emails. No behaviour change for courses without routing rules.

### Migrations

- `0027_contenttrack_and_more` creates `ContentTrack` and adds the nullable `CourseContent.track`. It replaces `unique_priority_per_course` with `unique_priority_per_course_spine` for the main path and `unique_priority_per_track` for tracks, because a single constraint over all three columns would have stopped enforcing anything on the main path: both supported backends treat null tracks as distinct.
- `0028_contenttransition` creates `ContentTransition`.
- `0029_decisionpoint` creates `DecisionPoint`, `DecisionOption` and `DecisionResponse`, and adds the nullable `CourseContent.decision` and `ContentTransition.option`.

All three are additive and reversible, with no data migration.

## [7.1.0] - 2026-09-10

### Added

- **Per-question quiz analytics, with a new "Analytics" tab in the quiz dialog** — until now a `QuizSubmission` stored only a score, so an author could see *that* a quiz was hard but never *which question* was hard. The detail was in hand at grade time and thrown away: `QuizSubmissionRequest` carries the learner's chosen answers, they are fed to `calculate_score_and_passed()`, and the row was then written without them. Two nullable `JSONField`s on `QuizSubmission` now capture it, written through `quiz_analytics_service.record_quiz_submission()` from `QuizSubmissionView.process_quiz_submission` — the single grading path behind both the hosted quiz page and the in-Gmail AMP form.
  - **The asked set is recorded, not just the answers.** A quiz whose `selection_strategy` is `random` shows each learner a different subset, pinned into the delivery token at send time, so the quiz's current question list is not a valid denominator for "% correct". `asked_question_ids` stores the subset that was actually graded against, falling back to the full question list for an `all` quiz exactly as the grader does. It is not reconstructable after the fact — the subset only ever existed inside the (by then expired) JWT — which is why the capture lands ahead of the UI.
  - **Statistics are based on each learner's first attempt only.** Learners get up to ten attempts, and a non-blocking quiz hands back the complete answer key (`is_correct` for every option) in its submission response — so any later attempt may have been answered with the answers already on screen, which would make a badly-worded question look easy. Later attempts are still stored and are reported separately as `repeat_attempts`. A question counts as correct only when the learner picked *exactly* the correct options, deliberately stricter than the partial-credit score learners see.
  - **Low-N samples show counts, never percentages.** Below five first attempts the API returns `null` for every rate rather than leaving the threshold to the client, and the tab renders the raw counts with an explanation.
  - `GET /api/platform/organizations/<organization_id>/quizzes/<quiz_id>/analytics/` serves the aggregation, readable by every organization role. Analytics are scoped per `Quiz`: `CourseContent.quiz` is a plain `ForeignKey` and the `unique_quiz_per_course` constraint only bars reuse *within* a course, so one quiz shared across two courses pools both audiences. That is reported in `shared_with` and surfaced as a warning in the tab rather than silently merged or silently split.
  - The frontend is a separate `QuizAnalytics.jsx`, lazily loaded and fetched only once the tab is opened; `QuizForm.jsx` stays pure authoring behind a `Questions` tab that is kept mounted, so switching to Analytics and back does not discard unsaved edits.

### Migrations

- `0026_quizsubmission_asked_question_ids_and_more` adds `asked_question_ids` and `selected_answer_ids` to `QuizSubmission`. Both are nullable and additive, with no data migration: **submissions recorded before this release cannot be backfilled**. They still count towards `total_submissions` and are reported as `legacy_submissions`, but are excluded from per-question statistics.

## [7.0.4] - 2026-09-10

### Changed

- **Dependency maintenance** — eleven Renovate updates. Every one resolves inside an existing version range, so the only manifest edit in the release is the `vitest` floor below; everything else moves in `poetry.lock` and `frontend/package-lock.json` alone.
  - *Shipped frontend packages*: `dompurify` 3.4.14 → 3.4.15, a hardening release (better DOM-clobbering defence when XML content is involved, plus assorted edge cases) rather than a fix for a published advisory — `npm audit` on the frontend reports no vulnerabilities. `@mui/x-charts` 9.12.0 → 9.13.0, moving `@mui/x-charts-vendor`, `@mui/x-internals` and `@mui/x-internal-gestures` with it.
  - *Backend*: `pydantic` 2.13.4 → 2.13.5 (with `pydantic-core` 2.46.4 → 2.46.5) is the only runtime dependency of the distribution to move. `django` 6.1 → 6.1.1 and `ruff` 0.16.5 → 0.16.6 sit in the `dev` group; Django 6.1.1 is a bugfix release — an HTML-safe form-media regression where `mark_safe()` strings were treated as asset paths, an `AlterField` regression that rewrote schema for a Python-level `on_delete` change, and a `distinct(*fields)`/`order_by()`/`values()` crash — with no security content.
  - *Tooling*: **`vitest` 4.1.11 → 5.0.0**, the release's only major and the reason `frontend/package.json` raises its floor from `^4.1.5` to `^5.0.0`. Dev-only, and all 49 frontend test files (408 tests) pass on it unchanged. Alongside it, `eslint` 10.9.1 → 10.10.0, `globals` 17.11.0 → 17.12.0, `eslint-plugin-react-refresh` 0.5.5 → 0.5.6, `@testing-library/user-event` 14.6.6 → 14.6.7 and `sass-embedded` 1.103.1 → 1.104.0.

## [7.0.3] - 2026-09-10

### Security

- **`sqlparse` updated to 0.6.0** — 0.5.4 sits inside the affected range of the five advisories fixed by sqlparse 0.6.0. The most severe is [GHSA-prg7-hcfm-mfcr](https://github.com/advisories/GHSA-prg7-hcfm-mfcr) / CVE-2026-59893 (high, CVSS 7.5): the lexer matched the closing delimiter of a dollar-quoted literal with a backreference, so text carrying many unclosed `$tag$` openers (and, through the same pattern, unclosed multiline comments) drove the regex engine into quadratic CPU consumption. The others are all denial of service too — [GHSA-cfqr-cjx5-5jcm](https://github.com/advisories/GHSA-cfqr-cjx5-5jcm) (quadratic CPU in `format(sql, reindent=True)` on long lists of tuples), CVE-2026-54284 (repeated work when grouping deeply nested or very wide statements), and [GHSA-f2ff-p2ww-7p4p](https://github.com/advisories/GHSA-f2ff-p2ww-7p4p) / CVE-2026-71491 (statements consisting only of comments) — except [GHSA-3496-9g83-7v6x](https://github.com/advisories/GHSA-3496-9g83-7v6x) / CVE-2026-59894, which escapes backslashes in the `python` and `php` output formats so a generated snippet cannot be broken out of its string literal. Only `poetry.lock` moves: sqlparse arrives as a transitive dependency of Django, which this project declares in the `dev` dependency group rather than as a runtime requirement, so the bump covers the development and test environment here and does not reach installs of `django-email-learning` — those resolve sqlparse through the consumer's own Django, which is where it needs to be upgraded. sqlparse 0.6.0 also raises its Python floor from 3.8 to 3.10, well under this project's `>=3.12`.

## [7.0.2] - 2026-09-04

### Security

- **`@tiptap` updated to 3.31.3** — Picks up the fix for [GHSA-cp6q-959q-f8rh](https://github.com/advisories/GHSA-cp6q-959q-f8rh) (moderate): `mergeAttributes()` turned an own `__proto__` key into inherited executable DOM attributes, so attribute data reaching the editor could add handlers such as `onerror` to rendered nodes. `@tiptap/core` was pinned at 3.29.2, inside the affected `<= 3.30.3` range. Unlike the earlier `nanoid` bump this is a runtime dependency that **does** ship in the served assets, as part of the lesson content editor bundle. The whole `@tiptap` family moves together because the packages carry exact-match peer dependencies on each other, and the `package.json` floors are raised from `^3.13.0`/`^3.19.0` to `^3.31.3` so a fresh install cannot resolve back to a vulnerable version. `npm audit` on the frontend now reports no vulnerabilities.

## [7.0.1] - 2026-09-04

### Fixed

- **A stale `active_organization_id` in the session no longer 500s every platform page** — the session value was trusted without checking it still resolved, so once the organization it named was deleted, or the user's membership in it revoked (or a superuser pointed the session at an arbitrary id via `UpdateSessionView`), `BasePlatformView.get_shared_context` raised `Organization.DoesNotExist` on every platform view — the dashboard included — for the rest of that session, with no way out short of clearing cookies. `get_or_set_active_organization` now re-checks the stored id against the user's memberships (against existing organizations, for superusers), discards it when it no longer holds, and resolves a current organization the same way it does on a first visit.

## [7.0.0] - 2026-09-04

### Added

- **Injection-hardening validation for organization and course names** — `Organization.name` and `Course.title` are rendered verbatim into emails (subject lines, `From` headers, footers), so both now reject values that contain an `http(s)://` URL, newlines/control characters or Unicode line separators, zero-width and bidirectional-formatting characters, or a mix of scripts typical of homoglyph attacks (e.g. a Cyrillic "о" inside a Latin word). Every check runs against the NFKC-normalized form so compatibility look-alikes (`ｈｔｔｐ`) cannot slip past. Bare domains (`evil.com`) and `www.` hosts are deliberately allowed, so ordinary titles like `Node.js` stay valid. The shared `validate_safe_name` validator lives in `django_email_learning/models/validators.py` and is reusable for any other free-text field that reaches an email. Enforced at the model layer (`full_clean()`), surfaced as `400`s by the platform organization API, and mirrored by a 60-character cap on the organization form's name field.

### Changed

- **BREAKING: `Organization.name` is capped at 60 characters** — migration `0025` shrinks the column from `varchar(200)` to `varchar(60)`. On PostgreSQL and MySQL the `ALTER` fails if any existing row is longer, so shorten those names **before** upgrading:
  ```python
  from django.db.models.functions import Length

  Organization.objects.annotate(n=Length("name")).filter(n__gt=60).values_list("id", "name")
  ```
  SQLite does not enforce the length and will migrate without complaint.
- **BREAKING: existing organization names and course titles that fail the new validation become un-saveable** — the checks run in `full_clean()`, which both models call from `save()`. Rows already holding an `http(s)://` URL, a newline, a zero-width/bidi character, or mixed scripts are left untouched in the database and still render, but the next save of that object raises `ValidationError` until the name is corrected — including a partial `save(update_fields=[...])` that does not touch the name at all. Audit before upgrading if you allow user-supplied organization names.

## [6.1.0] - 2026-08-31

### Added

- **Per-course organization branding in email footers** — a new **Show organization branding in email footer** toggle on the course form (off by default) adds the organization's logo (when set), name and social links to the footer of every course-scoped email: lessons, quizzes, assignments, both reminder types, assignment reviews, enrollment verification, certificate finalization, and deadline-deactivation notices. Applies to the HTML part of each email only; the plain-text and AMP alternatives are unchanged. Backed by the additive `Course.show_organization_footer` field (migration `0024`, default `False`, no backfill). The social links render as plain text links, shared with newsletter sendouts via `emails/_social_links.html`.
- Newsletter email footers now render social links as plain text links too. The previous inline-SVG icons rendered blank in Gmail, which strips `<svg>` from HTML email.

### Changed

- The **"Powered by Django Email Learning"** email footer credit moved from `emails/lesson.html` into a `{% block credit %}` in `emails/base.html`, so it now appears on every base email (course content, reminders, enrollment, certificate, password reset) and library users can override or remove it by overriding `{% block credit %}` (or the whole `{% block footer %}`). Newsletter sendouts opt out of the base footer entirely.

## [6.0.2] - 2026-08-31

### Fixed

- **Deleting course content that learners had already reached silently destroyed their data and stranded them mid-course** — `DELETE /organizations/<id>/courses/<id>/course-contents/<id>/` called `CourseContent.delete()` with no guard, so Django cascaded through every `ContentDelivery` for that content: pending `DeliverySchedule` rows vanished without being marked `CANCELED`, learners' quiz/assignment submissions and their feedback were permanently deleted, delivery history disappeared from analytics, and any learner sitting on that content stopped progressing because the `ContentDelivery` that would have triggered the next one was gone. `CourseContent.delete()` now refuses (HTTP 409) once any `ContentDelivery` references the content; the message points the caller to unpublish instead. Content that no learner has reached still deletes normally. The course page now surfaces the rejection (and any other delete failure) as an error alert instead of only logging it to the console.
- **Unpublishing content mid-course stranded learners sitting on it** — `DeliverContentsJob.process_delivery` canceled the delivery for unpublished content but never scheduled what came next, so the enrollment stalled forever. It now skips the unpublished content the same way a delivered lesson advances the learner: the next published content is scheduled, or the enrollment graduates if there is none. This makes "unpublish" the safe way to pull content out of a running course.

## [6.0.1] - 2026-08-31

### Fixed

- **Deadline-less quiz/assignment reminders now actually recur** — `reminder_interval_days` is documented as "send reminder emails every N days", but `SendRemindersJob` marked `reminder_state = SENT` after the first send and nothing ever re-armed it, so a learner who never attempted the quiz got exactly one reminder, N days after delivery. For content with **no deadline** (`deadline_days = 0`) and a positive `reminder_interval_days`, a successful send now re-arms `remind_at` for another nudge N days later, up to a cap of **3 reminder emails** total (`ContentDelivery.MAX_RECURRING_REMINDERS`), after which the delivery settles in `SENT`. Submitting, graduating or failing still flips `reminder_state` to `NOT_APPLICABLE` and stops the reminders early. Content **with** a deadline is unchanged: a single reminder, sent one day before the deadline (ten hours before for a one-day deadline).
- **Reminder for the second quiz attempt was never sent** — When a learner failed a `limited_attempts` quiz for the first time, the retry delivery recomputed `remind_at` but left `reminder_state` at `NOT_APPLICABLE` (set earlier in the submission handler), so the reminder queue — which only picks up `PENDING` rows — skipped it. The retry now re-arms the reminder (`reminder_state = PENDING`, `reminder_count` reset to 0) whenever a new `remind_at` is scheduled.

### Changed

- **New `ContentDelivery.reminder_count` field** (migration `0023`) tracks how many reminder emails a delivery has received, backing the 3-reminder cap. Additive column with a default of `0`; no data backfill required.
- The `reminder_interval_days` help text on `Quiz` and `Assignment`, and the **Reminder Interval Days** tooltip in the course form, now state that at most 3 reminders are sent and that they stop once the learner completes the item.

## [6.0.0] - 2026-08-30

### Added

- **Per-course "From" address** — A course can now send its content from its organization's own address instead of the platform-wide `DJANGO_EMAIL_LEARNING["FROM_EMAIL"]`. The course create/edit form gets a **Send course emails from** selector with **Platform default** and **Organization address**; the second shows a live preview of the resulting address (`<Organization Name> <org-slug-<id>@your-domain>`) and is disabled, with an explanation, until the installation opts in. Opting in is a single new setting, `DJANGO_EMAIL_LEARNING["DOMAIN_WIDE_EMAIL"] = {"ENABLED": True, "DOMAIN": "learn.example.com"}` — turn it on only once SPF/DKIM/DMARC authorise your mail service to send for any local part on that domain. When enabled, the organization address is used for every course-scoped email: lessons, quizzes, assignments, reminders, assignment reviews, certificate finalization, enrollment verification and confirmation, and deadline-deactivation notices. The stored per-course choice is never rewritten — disabling the switch transparently falls back to `FROM_EMAIL`, and re-enabling it restores the organization address. The organization's local part includes its id because organization names are not unique. The AMP quiz-submission origin check now also trusts any sender at the configured domain. If you send AMP (dynamic) emails, note that Gmail's dynamic-email registration is per-domain, so the organization domain must be registered separately from your default `FROM_EMAIL` domain.

### Changed

- **BREAKING: `NEWSLETTERS.FROM_DOMAIN` removed** — Newsletter sendouts now share the new top-level `DOMAIN_WIDE_EMAIL` switch with course content instead of their own `NEWSLETTERS.FROM_DOMAIN` setting. When `DOMAIN_WIDE_EMAIL` is enabled, sendouts are sent from the organization address; otherwise they fall back to `NEWSLETTERS.FROM_EMAIL`, then the top-level `FROM_EMAIL`, then `webmaster@localhost` as before. The generated local part also changes: it is now `organization-slug-<id>` (e.g. `acme-inc-7`) rather than the previous `snake_cased_name` (`acme_inc`), which fixes newsletter senders from different organizations sharing an address when their names matched. Deployments using `NEWSLETTERS.FROM_DOMAIN` must move the domain to `DJANGO_EMAIL_LEARNING["DOMAIN_WIDE_EMAIL"]` and re-verify any address allow-lists.

## [5.5.3] - 2026-08-29

### Fixed

- **Course unsubscribe confirmation rejected real submissions from Safari** — 5.5.2's confirmation gate required the request to carry `Sec-Fetch-User: ?1`, but Safari never sends that header (it implements `Sec-Fetch-Site`/`Mode`/`Dest` only), so ticking the box and choosing **Unsubscribe** in Safari just redisplayed the "please tick the box" message. The required checkbox is now the sole human gate; Fetch Metadata is used only to reject clearly automated submissions — a cross-site origin, or a scripted `fetch()`/XHR instead of a same-origin form navigation.
- **Confirmation checkbox and its label now sit on one line** — the checkbox is wrapped in a centered flex row instead of a full-width block, so the box and "Yes, unsubscribe me from this course" render together rather than stacked.

## [5.5.2] - 2026-08-29

### Security

- **Course unsubscribe now requires a genuine human confirmation** — Moving the unsubscribe mutation to a `POST` (5.x) stopped plain link-fetchers, but not JS-executing email link scanners and headless-browser mail sandboxes, which render the confirmation page and submit its form anyway — silently unsubscribing learners who never clicked. The confirm form now carries a required checkbox, so `UnsubscribeView.post` only unsubscribes when it is ticked; submissions whose Fetch Metadata headers show a cross-site origin or a scripted `fetch()`/XHR (rather than a same-origin form navigation) are rejected outright. Anything rejected re-renders the confirmation page and changes nothing. The confirm button is relabelled "Unsubscribe" so consent-autoclicker browser extensions stop matching it.
- **Unsubscribe token kept out of the confirm request's `Referer`** — The unsubscribe pages now send `Referrer-Policy: strict-origin`, so the confirm `POST` no longer carries the JWT from the emailed link in its `Referer` header, where it was landing in access logs and traces. The token still appears once in the initial `GET` URL — redact that at the CDN/log-ingestion layer.

## [5.5.1] - 2026-08-29

### Fixed

- **Enrolling a learner who was previously cancelled on the same course no longer 500s** — The manual enrollment endpoint (`POST /api/platform/organizations/<id>/courses/<id>/enrollments/`) re-fetched the enrollment it had just created with a lookup by learner email and course. A learner who had a deactivated enrollment for that course — from an earlier admin cancellation or self-unsubscribe — still has that row on file, so the lookup matched two enrollments and raised `MultipleObjectsReturned`. The lookup now excludes deactivated enrollments, so re-enrolling such a learner succeeds and returns the new active enrollment.

## [5.5.0] - 2026-08-28

### Added

- **Course Info tab on the platform course page** — The course detail page gets a new **Course Info** tab (after **Course Analytics**) that shows the full course settings form — title, description, target audience, language, public and certificate switches, external references, IMAP connection, newsletter link, instructors and course image — without leaving the page to open the edit dialog. It opens read-only: every field is disabled and the sub-forms for IMAP, newsletter and instructors are non-interactive, so it reads as a summary. A pencil (edit) button in the top-right toggles the form into an editable state with **Cancel** and **Update** buttons; saving, cancelling, or switching to another tab returns it to read-only. The slug stays disabled throughout, since it can never be changed after creation.

### Fixed

- **`CourseForm` locale keys were missing from the course detail page** — Rendering the course settings form on the course detail page (for the new tab) hit a `TypeError` because `CourseView.get_locale_messages()` did not provide the keys `CourseForm` relies on. All of the form's locale keys are now included in the course detail view's context, along with the new tab labels and the "Course updated successfully." confirmation message.

## [5.4.0] - 2026-08-28

### Added

- **The public course page lists its instructors** — When a course has instructors assigned, their names and photos now appear on the course's public page as a bordered, divided list under an **Instructors** heading, between the course info and the topics list — matching the existing "Topics covered" and "External References" sections. An instructor without a photo gets an initial-letter avatar in the organization's brand colour. Courses with no instructors are unchanged. The instructor name shown is the display name set on the organization membership.

### Fixed

- **Editing a course that has instructors no longer fails with a 400** — The platform course API returned each instructor as `{display_name, photo}` with no id, so the edit form could not round-trip the assigned instructors and sent `null` ids back on save, which the update endpoint rejected. `InstructorResponse` now includes the `OrganizationUser` id, the form filters out any missing ids, and the course edit form submits a valid instructor list.

## [5.3.0] - 2026-08-28

### Changed

- **The organization page opens on General Info** — It opened on Members, which is the tab an admin is least likely to want first: the page's own identity — name, description, logo, public page — lived one click away behind a tab that, for most organizations, lists a handful of people who rarely change. General Info is now the tab you land on. Links that name a tab explicitly are unaffected, including the dashboard's setup shortcuts and the newsletter breadcrumbs.
- **`?tab=` is validated before it selects a tab** — The organization page already accepted a `tab` query parameter, but took whatever the URL said. A misspelled name, or `?tab=api_keys` from someone without the organization API feature, selected a tab that was not on the page: an empty panel below a tab strip with nothing highlighted. The parameter is now checked against the tabs that actually render for that user, and anything else falls back to General Info. Accepted values are `general_info`, `members`, `newsletters`, and `api_keys`.

## [5.2.1] - 2026-08-25

### Security

- **`nanoid` updated to 3.3.18** — Picks up the fix for [GHSA-2v37-7h3g-55p8](https://github.com/advisories/GHSA-2v37-7h3g-55p8) (high): a custom generator could loop indefinitely when asked for a size of zero. It reaches the project as a transitive dependency of `postcss`, which Vite uses to build the frontend, so it is a build-time dependency only and never ships in the served assets. `npm audit` on the frontend now reports no vulnerabilities.

## [5.2.0] - 2026-08-25

> **Upgrading.** Run the migrations. The only schema change is a new choice on the enrollment deactivation reason; nothing existing is rewritten.

### Added

- **Cancel a learner's enrollment from the Learners page** — Organization admins get a **Cancel enrollment** button in the enrollment dialog's header, for enrollments that are still running. Cancelling deactivates the enrollment and cancels every content delivery still scheduled for that learner, so the course stops arriving in their inbox — a delivery already being sent is left alone, since that email is on its way either way. The learner is not notified, and can be enrolled in the same course again afterwards, which leaves the cancelled enrollment in place as a record. The action asks for confirmation first, because the enrollment state machine has no way back out of deactivated. Behind it is a new admin-only endpoint, `POST /api/platform/organizations/<id>/enrollments/<id>/cancel/`, which returns `409` and changes nothing if the enrollment reached a final state in the meantime.
- **`revoked` deactivation reason** — A cancellation by an admin is recorded as `revoked` rather than reusing `canceled`, which means the learner unsubscribed themselves. Both end the enrollment, but the enrollment timeline and the `user_enrollment_deactivated` metric — which is broken down by reason — can now tell "we cut this learner off" from "this learner opted out". Existing rows keep whatever reason they already had.

## [5.1.2] - 2026-08-19

> **Upgrading.** Run the migrations. Deliveries stranded in `processing` by the bugs below are returned to the queue by the first `deliver_contents` run after you upgrade, and go out on the run after that — nothing to clean up by hand.

### Fixed

- **Content deliveries could get stuck in `processing` and never be sent** — A delivery schedule is moved to `processing` before its email is sent, and moved out of it by whatever happens next — delivered, canceled, rescheduled, blocked. The queue only ever looks for `scheduled` rows, so any path that claimed a schedule without finishing it hid that delivery from every later job run, silently and for good: no error, no retry, and the job still reporting success. The learner simply stopped receiving their course. Four such paths are fixed. The delivery and reminder queues claimed a batch of due schedules while being *constructed*, and the jobs built their queue before checking whether another instance was already running — so two overlapping runs meant the second one claimed up to fifty schedules and then exited without touching any of them. Queue construction and claiming are now both deferred until the job actually starts pulling work. Sending a delivery by hand from the Learners page claimed the row before the block that guards the delivery, so an error while loading the schedule escaped with the row still claimed; the load now happens inside that guard and releases the claim. And a content row whose type had nothing to send returned without changing the status at all, leaving the schedule claimed with nothing logged — it is now blocked and counted in the blocked-delivery metric, rather than handed back to the job to fail on again every run.
- **A worker killed mid-delivery left its schedule claimed forever** — A process that dies between claiming a schedule and sending it — a deploy restarting the container, an OOM kill, a request killed by the web server's timeout — never gets to run any cleanup, so no amount of error handling releases the row. Schedules now record when they were claimed, and each `deliver_contents` run returns claims older than `STALE_CLAIM_HOURS` (default 2) to the queue, logging the ids it recovered. Deliveries that are genuinely in flight are never touched, including one being sent by hand from the Learners page.

### Added

- **`STALE_CLAIM_HOURS`** — Optional integer setting controlling how long a delivery may sit claimed before the `deliver_contents` job treats it as abandoned and requeues it. Defaults to `2` hours. Raise it if a single delivery can legitimately take longer than that to send.

## [5.1.1] - 2026-08-19

### Security

- Updated `cryptography` and `dompurify` to their latest versions to pick up upstream security fixes.

### Changed

- Routine dependency updates (Django/Python tooling, Vite, eslint, React ecosystem) — no functional changes.

## [5.1.0] - 2026-08-15

### Added

- **Send a learner's next content immediately from the Learners page** — The enrollment dialog now shows, under the course title, when the learner's next content is scheduled to arrive and which content it is, with a **send now** link beside it for organization admins. Sending runs the delivery there and then: the email goes out, the schedule is marked delivered, and the follow-up work happens exactly as it would during a job run — the next content is scheduled, or the enrollment graduates if that was the last one. Bringing the schedule's time forward was never equivalent, because the delivery job runs on a cron and the content would still wait for its next tick. Behind it is a new admin-only endpoint, `POST /api/platform/organizations/<id>/enrollments/<id>/delivery-schedules/<id>/send/`, and a `next_delivery` field on the enrollment detail response (`null` when nothing is scheduled). The schedule is claimed with the same `SCHEDULED → PROCESSING` compare-and-set the delivery queue uses, so a job run happening at the same moment cannot send the same content twice; a delivery that is no longer scheduled returns `409` and is left untouched, and one that fails to send is retried or blocked by the job's own retry logic.

## [5.0.0] - 2026-08-15

> **Upgrading.** No migrations. One thing to check before you upgrade: if you call `POST /api/v1/enrollments/` and rely on the learner receiving a verification link, add `"verified": false` to the request body — that is now opt-in, and the default creates the enrollment active instead. Callers that read `status` from the `201` response get `active` rather than `unverified`. Nothing else in the API changed.

### Changed

- **`POST /api/v1/enrollments/` creates a verified enrollment by default** (breaking) — The endpoint used to always create an `unverified` enrollment and email the learner a verification link, so nothing was delivered until they clicked it. It now creates the enrollment **active** by default: the first content is scheduled straight away and the learner gets the "enrollment verified" email that opens the course, with no verification link. This matches what a key-authenticated integration usually wants — the caller has already established the address in its own signup flow, and asking the learner to confirm a second time was a step nobody needed. A new `verified` field in the request body restores the old behaviour: send `"verified": false` to create the enrollment unverified and email the verification link, exactly as before. **Anything relying on the previous default needs to start sending `"verified": false`**, including code that reads `enrollment.status` from the `201` response — it is now `active` rather than `unverified`. One new failure mode comes with it: a verified enrollment can only be created for a course with at least one published content, since activation is what schedules the first delivery; enrolling into a course with nothing published returns `500` and creates nothing, so the call can be retried once the course has content. `subscribe_to_newsletter` still opts the learner in, and the subscription is now confirmed in the same request when the enrollment is created verified.

## [4.1.0] - 2026-08-08

### Added

- **`GET /api/v1/ping/` for checking an organization API key** — Returns `200` with `{"status": "ok"}` for any valid, non-revoked, unexpired organization key, and the usual `401`/`403` otherwise. It requires no scope, so an integrator can confirm its credential reaches the right deployment without holding a permission for an unrelated resource, and it reads and writes nothing. Rate limited per key like every other v1 endpoint.
- **The OpenAPI document's title is configurable** — Set `DJANGO_EMAIL_LEARNING["OPENAPI"]["TITLE"]` to replace the default `"Django Email Learning — Organization API"` in `GET /api/v1/openapi.json`, so a deployment serving the API under its own product name doesn't hand integrators a document titled after the library.

## [4.0.0] - 2026-08-07

> **Upgrading.** Run the migrations and you're done — existing API keys keep authenticating, because the backfill derives the new hash from the stored ciphertext and credentials issued before this release are still accepted. Two things to know before you upgrade. Keys can no longer be *read back*: the API Keys page now shows each key's id and status instead of the key itself, so anyone who has lost their key must issue a replacement. And if your own code imports `ApiKey` from `django_email_learning.models`, note that `key`, `salt`, `generate_key()` and the inherited `decrypt_password()` are gone — use `ApiKey.create()`, which returns the model and the one-time token together.

### Added

- **Organization API keys and a new organization-scoped API** — Organization admins can now issue API keys for their own organization via `POST /api/platform/organizations/<id>/api-keys/`, and use them against a new `/api/v1/` surface. v1 covers one endpoint, `POST /api/v1/enrollments/`, which enrolls an email address in one of the organization's courses. Keys carry explicit scopes — `enrollments:create` is the only one for now, and an organization key must carry at least one — plus an optional expiry. The organization is taken from the key itself rather than from the URL or request body, so a key can only ever act on the organization it was issued for; a slug or id belonging to another organization reads as `404`. Only organization *admins* can issue keys, since a key acts with whatever scopes it carries. Requests are rate limited per key (defaults 120/60s, configurable via `DJANGO_EMAIL_LEARNING["ORGANIZATION_API_RATE_LIMITS"]`). This is separate from the existing unauthenticated `/api/public/` embed surface. Keys are managed from a new **API Keys** tab on the organization page, which lists each key's id, scopes, status and last use, and shows the key itself only once, at creation. See the new [Organization API](https://django-email-learning.readthedocs.io/en/latest/technical/organization-api.html) reference.
- **`ORGANIZATION_API` platform feature and permission hooks for key management** — A new `PlatformFeature.ORGANIZATION_API`, present by default, controls whether the organization page shows its API Keys tab; remove it from `get_available_features()` to hide it. The API side has its own control: override `can_create_organization_api_key(request, organization)` on `OrganizationApiKeyView` or `can_delete_organization_api_key(request, organization)` on `SingleOrganizationApiKeyView`. Both default to `True` and reject with `403` before any database work when they return `False`, following the same pattern as the existing `can_create_course` hook. They receive the resolved `Organization` rather than its id, so a check can read its state without a second query.
- **OpenAPI 3.1 schema for the organization API** — `GET /api/v1/openapi.json` serves a machine-readable description of the v1 API for Swagger UI, Redoc or a client generator. It takes no API key, since it describes the API's shape and carries no organization data; set `DJANGO_EMAIL_LEARNING["ORGANIZATION_API_DOCS_ENABLED"] = False` to stop serving it. The document is generated from the running code rather than maintained separately — paths from the URLconf, schemas from the Pydantic models the views validate with, and security requirements from the scopes the auth decorator enforces — and a test fails the build if a routed endpoint has no documentation. No new dependency.
- **API keys now support naming, expiry, revocation and last-used tracking** — Both platform and organization keys take a `name` and an optional `expires_at`, record `last_used_at` on each authenticated request (at minute resolution, so recording activity doesn't cost a write per request), and can be revoked.

### Security

- **API keys are stored hashed instead of reversibly encrypted** (breaking) — Keys were held as Fernet ciphertext under `ENCRYPTION_SECRET_KEY`, which meant anyone with the database and that setting could recover every key in plaintext; the listing endpoint and the settings UI both did exactly that on every page load. Keys are now stored as a SHA-256 hash of a 256-bit random secret and the full token is returned **once**, at creation. The token format is `elk_<key_id>_<secret>`, where `key_id` is a non-secret public identifier that makes verification a single indexed lookup instead of decrypting every candidate row. **Existing keys keep working** — a data migration derives the new hash from the stored ciphertext, and the pre-4.0.0 JWT resolves through the same lookup — but they can no longer be *read back*: the API Keys page now shows each key's `key_id` and status rather than the key itself, and an operator who has lost a key must issue a replacement. Support for the legacy JWT format will be removed in a future release.
- **The JWT wrapper around API keys is no longer issued** (breaking) — Keys were handed out as a JWT signed with `JWT_SECRET_KEY` and a fixed `exp` of `datetime.max`. It never expired and carried no claim that wasn't already the credential; its only real function was smuggling the row's `salt` to narrow the old decrypt-and-compare lookup, which the new `key_id` does directly. New keys are issued as the bare token. Existing JWTs are still accepted.
- **Organization keys cannot reach platform endpoints, and vice versa** — The two kinds are distinguished by an explicit `key_type` column with a database check constraint tying it to the presence of an organization, rather than by inferring "platform" from the organization being null. A dropped filter therefore cannot silently produce a key with deployment-wide authority; `check_api_key` asserts the platform type positively, and the job-trigger endpoints return `403` for an organization key.

### Changed

- **`POST /api/platform/api_keys/` returns `token` instead of `key`** (breaking) — The creation response now carries the full token as `token`, alongside metadata including `key_id`, `name`, `key_type`, `scopes`, `expires_at`, `revoked_at` and `last_used_at`. `GET /api/platform/api_keys/` returns that same metadata and **never** returns a usable credential; it is also now filtered to platform keys only. Anything reading `key` from either response needs updating.
- **`DELETE /api/platform/api_keys/<id>/` revokes rather than deletes** (breaking) — The row is retained with `revoked_at` set, so the audit trail of which keys existed and when each was last used survives. The response message changed from `"API Key deleted successfully"` to `"API Key revoked successfully"`. Revoked keys fail authentication with `401`.
- **`rotate_encryption_key` no longer processes API keys** — Hashes cannot be re-encrypted and do not need rotating. The command still rotates `ImapConnection.password`. Rotating `ENCRYPTION_SECRET_KEY` no longer invalidates API keys.

## [3.0.0] - 2026-08-05

> **A deliberately small major.** Nothing here requires a migration on the scale of 2.0.0 — for most projects the upgrade is a no-op. The major bump reflects that two changes alter behavior existing callers can observe, not that the release is large. Read the two entries below if you query organizations by name or render the `Organization` model directly.

### Changed

- **`Organization.name` is no longer unique** (breaking) — Global uniqueness on the organization name meant one tenant's choice of name blocked an unrelated tenant from using theirs, which is a real collision for organizations that genuinely share a name. Nothing in the library resolved an organization by name — URLs, permission checks and the active-organization session value are all keyed on `id` — so the constraint provided no isolation, only friction. Creating a second organization with an existing name now succeeds instead of returning `409`. Downstream code calling `Organization.objects.get(name=...)` should move to `id`, as it will raise `MultipleObjectsReturned` once duplicates exist. If you need a unique, human-readable handle for URLs, add a dedicated unique `slug` field rather than relying on `name`.
- **`Organization.__str__` now includes the id** (breaking) — Returns `"Acme (#3)"` rather than `"Acme"`, so same-named organizations stay distinguishable wherever a human picks one, such as admin foreign key dropdowns. Email templates and public pages are unaffected: they render `organization.name` directly rather than the model.

## [2.17.0] - 2026-08-03

### Added

- **1000-character limit on course and organization descriptions** — The `description` field on both models now enforces a maximum of 1000 characters, matching the API request/response schemas. The course and organization forms show a live "X/1000 characters used" counter and cap input at the limit; existing descriptions already over 1000 characters are unaffected until the record is next saved.

### Changed

- **`Course` and `Organization` now run full validation on save** (breaking) — Both models call `full_clean()` from `save()`, so invalid data now raises `ValidationError` at save time instead of either succeeding silently or surfacing later as a raw `IntegrityError` (a duplicate `embed_token`, for example, used to raise `IntegrityError` and now raises `ValidationError`). Code that creates these models directly through the ORM, rather than through the API, must supply all required fields, including `Course.slug`.
- **Dependency updates** — `ruff` to 0.16.x, `django` to 6.0.7, `django-stubs` to 6.0.7, `pre-commit` to 4.6.1, and `pillow` to 12.3.0.

## [2.16.0] - 2026-08-03

### Security

- **Unsubscribe links unsubscribed on GET** (breaking) — Both unsubscribe flows performed their mutation from a `GET`, so anything that fetches a URL on the recipient's behalf — mail client link prefetching, corporate link scanners, chat previews — could silently unsubscribe them. The course unsubscribe page already showed a confirmation step, but confirming was a plain link to `?confirm=true`, which is still a `GET`; the mutation now lives in a CSRF-protected `POST` submitted by a form on that page, with the token moved from the query string into a form field. Newsletter unsubscribe had no confirmation at all and now serves a confirmation page on `GET`, deleting the subscriber only on `POST`. Newsletter sendouts additionally carry `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` headers so that mail clients honoring [RFC 8058](https://www.rfc-editor.org/rfc/rfc8058) unsubscribe via a one-click `POST` rather than following the link; the headers are only set when `SITE_BASE_URL` is configured. Anything linking to these URLs and expecting a `GET` to unsubscribe needs to issue a `POST` instead.
- **API error responses echoed exception detail** — Several endpoints returned `str(exception)` straight to the client: JWT decode failures on the personalised file-upload, assignment, quiz and certificate-form endpoints; blocked-email and learner-cap errors on enrollment; and the job execution status view, which returned the stored job error verbatim. Each now returns a fixed, generic message plus an `error_id`, with the real detail logged against that same id, so operators can still correlate a report to the underlying failure without exposing internals. Enrollment also gained a catch-all returning `500` with the same shape instead of propagating. Clients matching on error *strings* rather than status codes will need updating.
- **Updated `pyasn1` for CVE-2026-59884** — Bumped 0.6.2 to 0.6.4 in `poetry.lock`.

### Added

- **Public-profile notice on the dashboard** — The dashboard's "Complete your organization profile" setup item now shows an inline notice when the organization's profile page is public, with a link that opens the public page in a new tab. Previously nothing on the dashboard indicated whether that page was visible to the world.

### Changed

- **Frontend dependency updates** — `@testing-library/jest-dom` to v7, the TipTap monorepo to 3.29.2, `eslint` to 10.8.0, and `globals` to 17.8.0.
- **Removed `uv.lock`** — The project's lockfile is `poetry.lock`; `uv.lock` was a stray second lockfile that could drift from it. Deleted and added to `.gitignore`.

### Fixed

- **Enrollment verification subscribed learners who had not opted in** (breaking) — Verifying an enrollment auto-created a subscription to the course's linked newsletter for every learner, regardless of whether they ticked the newsletter checkbox at signup. Opt-in is decided at enrollment time via `subscribe_to_newsletter`, and verification now only *confirms* a subscription that already exists, rather than creating one. Learners auto-subscribed by the previous behavior are unaffected and remain subscribed; going forward, only those who opted in are added.

## [2.15.0] - 2026-08-01

### Security

- **URLs from the server-rendered app context reached the DOM unvalidated** — The frontend reads its configuration from the `#app-context` script tag, and a good deal of that is organization-editable (the organization logo and public link, course images, social links, the terms of service link, uploaded file URLs) or comes from deployment settings. Those values were being used directly as `href` and `src` attributes and as `fetch()` targets, so a stored `javascript:` or `data:text/html` URL would have run on click — on the public organization and course pages, that means against anonymous visitors. Added a shared `sanitizeUrl` module with three helpers (links, image sources, endpoint bases) and applied it to every app-context URL, to the server-response URLs reaching the same sinks (learner and instructor photos, lesson image and assignment file URLs, certificate links), and to the link and image URLs typed into the content editor, which are stored and re-rendered into lesson pages and emails. Sanitization rejects rather than rewrites, so legitimate URLs — including relative ones — are unchanged. No exploitation is known; this closes the class of defect rather than a specific report.

### Changed

- **Frontend linting works again and runs on commit** — `eslint .` had been failing immediately for every file: `eslint-plugin-react-hooks` 7 still ships its recommended config in the legacy eslintrc shape, which ESLint 10's flat config rejects outright. Pointed at the flat variant, excluded generated coverage reports from linting, and gave test files their Vitest and Node globals; the React Compiler diagnostics that `react-hooks` 7 newly enables are set to warnings for now, since existing components trip them widely. Added an `eslint` pre-commit hook that lints staged frontend files using the repo's own ESLint, so its version and plugins always match `package.json`; CI runs the same lint in the frontend job, which already has Node installed and only runs when `frontend/` changes. Also removed `frontend/src/render-callback.jsx`, which was unreferenced and would have thrown on load.

## [2.14.0] - 2026-07-30

### Changed

- **Job status is restricted to platform admins** (breaking) — `/api/platform/status/jobs/` was readable by any organization member and now requires a platform admin, returning `403` otherwise. The Dashboard's content delivery health card was gated only on having active courses, so organization members were being shown this data; both it and the sidebar indicator are now gated on the platform admin flag and skip the request entirely for everyone else. Any integration calling this endpoint with a non-platform-admin session needs to be updated.

### Fixed

- **Raw frontend source emitted into the build output** — `frontend/public` holds source entries rather than static assets, so Vite's default `publicDir` handling also copied it verbatim into `dist/`, producing raw `.jsx` files and unbuilt `index.html` next to the built assets. These were never packaged (only `dist/assets` ships), so this is build hygiene rather than a shipped-content change; built entries and manifest keys are unchanged.
- **`make frontend-dev` did not exist** — the target was misspelled `fronend-dev` while the help text advertised `frontend-dev`. Renamed, along with `start-dev`'s reference to it, and `.PHONY` corrected to match the actual targets.

## [2.13.2] - 2026-07-30

### Fixed

- **Course embed widget showed a broken image instead of no image** — With "Show course image" turned off (or for a course with no image at all), the widget rendered an `<img>` pointing at the embedding page's own URL rather than omitting the image. The embed script's image sanitizer resolved its input as a relative URL, and an empty value resolves to the host page instead of being rejected.

## [2.13.1] - 2026-07-30

### Changed

- **Job execution lookup index** — Added a composite index on `JobExecution` (`job_name`, `started_at` descending) so the "latest run per job" queries behind the job status views are served straight from the index instead of scanning and sorting.

## [2.13.0] - 2026-07-30

### Added

- **Organization Brand Color** - A new field for the organization is added to select the brand color which will be used in the organization and course public pages.

## [2.12.2] - 2026-07-29

### Fixed

- **Oversized headings on the public organization and course pages** — The global `h1`-`h3` styles use fluid `clamp()` sizing meant for marketing pages; pinned smaller, fixed font sizes locally on these two public pages instead.

## [2.12.1] - 2026-07-29

### Added

- **Dismissible Sponsor section** — The Dashboard's Sponsor card can now be closed with an X button in its top-right corner, in addition to removing it via `DASHBOARD.SECTIONS`. Dismissal is remembered in a cookie, so it stays hidden on future visits.

### Changed

- **Sponsor/Star button styling** — Both Dashboard buttons now share the same outlined style; the sponsor button keeps its pink accent on the heart icon only, and the GitHub icon on the star button is black.

## [2.12.0] - 2026-07-28

### Added

- **Sponsor dashboard section** — A new built-in `sponsor` section (added to the default `DASHBOARD.SECTIONS`) shows a small card on the Dashboard asking users to sponsor the project via GitHub Sponsors or star it on GitHub, with a note on how to remove it via config. Also documented `DASHBOARD.SECTIONS`/`DASHBOARD.CUSTOM_COMPONENTS`, which previously had no docs page.

## [2.11.1] - 2026-07-28

### Fixed

- **Certificate page broken by the new heading styles** — The certificate is a fixed-physical-size printable document (A4 landscape), but its title and description used `h1`/`h3`, which now carry the app-wide display font and viewport-relative fluid sizing. Pinned the certificate's typography back to its original fixed font and sizes.

## [2.11.0] - 2026-07-28

### Changed

- **Applied the AvaCode design system across the docs site and admin frontend** — Both now load Inter and Bricolage Grotesque, with headings set in the display font per the design system's type scale. The admin app's primary color and table row hover/default backgrounds were retinted to match, and the navbar/sidebar logo assets were regenerated in Bricolage Grotesque.

### Fixed

- **Docs site custom styles were never actually applied** — `docs/source/conf.py` was missing `html_static_path`, so `custom.css` 404'd silently and none of its rules ever took effect.
- **Dashboard nav item always showed as active** — its link is the platform section's root, so a path-prefix check incorrectly matched it against every other page under it.
- **Vite dev server font 404s** — font files loaded via `@fontsource` 404'd under Django's static path in dev mode.

## [2.10.3] - 2026-07-25

## Fixed

- **Enhanced Analytics page frontend** Changed the API calls to run in batches of 2 requests instead of all at once, since they can be database-heavy queries, and also fixed the version/API mismatch between MUI and X-Charts.

## [2.10.2] - 2026-07-24

### Fixed

- **Fixed the organization-member invitation email subject** — The subject now clearly indicates that the recipient has been added to an organization, rather than implying a password reset.

## [2.10.1] - 2026-07-24

### Fixed

- **Fix N+1 query causing slow analytics page loads** - Added extra indexes and fixed the N+1 query for progress percentage

## [2.10.0] — 2026-07-24

### Added

- **"Public page" button on the organization single page** — Mirrors the course page's implementation: a link to the organization's public page plus a copy-link button, shown only when the organization is public. See [#748](https://github.com/AvaCodeSolutions/django-email-learning/issues/748).

## [2.9.0] — 2026-07-24

### Added

- **Configurable dashboard sections** — The Dashboard's sections (setup checklist, overview, quick actions) can now be reordered, dropped, or extended via `DASHBOARD.SECTIONS` in settings (or by overriding `Dashboard.get_dashboard_sections()`), defaulting to `[setup_progress, overview, quick_actions]`. Any number of named `custom_component:<name>` slots can be placed anywhere in that order, resolved against `DASHBOARD.CUSTOM_COMPONENTS` using the same `{componentTag, scriptUrl, styleUrl}` shape as `SIDEBAR.CUSTOM_COMPONENT`. The Welcome greeting always renders first and isn't configurable.

### Fixed

- **Dashboard newsletter checklist item and quick action showed up without newsletter-creation access** — Both were gated only on the newsletters feature being viewable, not on whether the organization can actually create a new one. They now require both flags; the newsletter subscriber count on the overview still only depends on the feature being viewable, since that's a separate concern from being able to create a new newsletter.
- **Dashboard overview showed a placeholder message instead of just hiding** — When there are no active courses or newsletter subscribers to show, the Overview section now hides entirely instead of rendering an explanatory placeholder box.
- **Dashboard cards were flush against the screen edges on mobile** — Added small horizontal padding to the outer container on mobile viewports.

## [2.8.1] — 2026-07-24

### Fixed

- **Dashboard 403'd when it was the first page loaded after login** — The Dashboard was gated by a decorator that only reads the session's active organization rather than resolving it, so a session with no active organization seeded yet (the state right after login) failed the check before the view had a chance to seed it. Every other page using that decorator was only ever reached after a page without it had already seeded the session, so the bug only showed up now that Dashboard is the landing page. Dashboard no longer uses that decorator, matching the same pattern the Courses page already used.

## [2.8.0] — 2026-07-24

### Added

- **Platform Dashboard as the new landing page** — Logging in now lands on a new Dashboard page instead of redirecting straight to Courses. It greets the user, shows a setup checklist (create a course, invite your team, complete the organization profile, set up a newsletter) that only lists incomplete steps and disappears once everything's done, and an overview of active courses, enrolled learners, newsletter subscribers, and content delivery health that only shows cards backed by real data.

## [2.7.0] — 2026-07-23

### Added

- **General Info tab on the platform organization page** — The single organization page now has a read-only-by-default "General Info" tab showing the organization's name, description, social links, visibility, and logo, using the same form as the create/edit dialog. An edit icon toggles the form into an editable state; canceling or navigating away discards unsaved changes. The logo now shows as a circular avatar with a placeholder icon and label when none is set, instead of a plain upload button. See [#684](https://github.com/AvaCodeSolutions/django-email-learning/issues/684).

## [2.6.0] — 2026-07-23

### Added

- **"Add to your site" embed-code button for newsletters** — The newsletter detail page now shows an "Add to your site" button (mirroring the course page's) that opens a dialog with a live preview and a ready-to-paste `<script>` tag plus a `<del-newsletter-form>` custom element tag, with color pickers for the subscribe button's background/text color. See [#749](https://github.com/AvaCodeSolutions/django-email-learning/issues/749).

### Fixed

- **Newsletter subscriptions were never confirmed by the subscriber** — Filling out a newsletter subscribe form (public page or embed widget) immediately marked the subscriber as subscribed with no ownership check, so anyone could subscribe an email address they didn't control. Subscribers are now sent a confirmation email and only receive sendouts once they click the confirmation link; the subscribers list and CSV export show each subscriber's confirmation status. Subscriptions created alongside course enrollment (checkbox at signup, or auto-subscribe on verify) are confirmed automatically once the enrollment itself is verified, since that already proves ownership of the email address. See [#751](https://github.com/AvaCodeSolutions/django-email-learning/issues/751).

## [2.5.0] — 2026-07-20

### Added

- **Embed dialog customization: live preview, colors, and optional fields** — The "Add to your site" dialog now shows a live preview of the widget above the code, a color picker for the button's background/text color, and switches to include/exclude the newsletter checkbox, course title, and course image (when the course has one) in the copied snippet.

### Security

- **Fixed XSS in the `del-enroll-form` embed widget** — The widget built its shadow DOM via string-concatenated `innerHTML` with an escaping helper that didn't escape quotes, so a crafted `course_image`, `button_bg_color`, or `button_text_color` attribute value could break out of its HTML attribute and inject a live event handler. Rebuilt the widget's DOM using `createElement`/`textContent`/`setAttribute` (making attribute breakout structurally impossible), and added URL/color format validation as defense in depth. Not exploitable through the platform's own dialog (which already escaped/validated these values), but the widget is a public embeddable contract, so any site author sourcing attribute values from elsewhere (a CMS field, a query param) was exposed.

## [2.4.1] — 2026-07-20

### Fixed

- **AI edit-text input length mismatch and unclear error** — The AI-edit eligibility check allows selections covering multiple top-level blocks (up to 1000 chars of plain text), but the edit-text endpoint's input validation still capped the (markup-included) payload at 500 chars, so a legitimately-eligible multi-block selection could fail with a generic, unhelpful error. Raised the backend limit to 2000 chars to match, and the AI-edit error now shows a specific, actionable message ("try a shorter block" / "try selecting more text") when a selection is still too long or too short, instead of a generic failure message.

## [2.4.0] — 2026-07-20

### Added

- **AI-edit review flow, hint, and expanded block support** — AI-edited text is no longer applied instantly: the AI-edit bubble menu now shows the suggested text for review, with Accept/Reject actions and a note that AI responses can be inaccurate and should be reviewed before accepting. The lesson editor also shows a helper hint near the Save/Back buttons pointing out that a paragraph can be selected for AI rewriting, shown only when AI edit is an allowed feature for the organization. AI-edit eligibility is expanded beyond a single whole paragraph to any selection that exactly covers one or more contiguous top-level blocks (heading, paragraph, bullet list, or blockquote) — e.g. a heading with the paragraph below it, a bullet list, or a heading+list+paragraph group. See [#743](https://github.com/AvaCodeSolutions/django-email-learning/issues/743).

### Fixed

- **Sidebar/navbar not refreshing after switching organizations** — Switching organizations via the dropdown persisted the new active organization to the session but never refreshed the page, so role-gated sidebar/navbar items (parsed once at initial page load) stayed stale until a manual reload even though the user's access had changed. The page now reloads after a successful organization switch. See [#741](https://github.com/AvaCodeSolutions/django-email-learning/issues/741).

## [2.3.0] — 2026-07-20

### Added

- **Embeddable public enroll & newsletter-subscribe API** — Opt-in cross-origin endpoints (`DJANGO_EMAIL_LEARNING["EMBEDDABLE_ENROLLMENT_ENABLED"]`) at `/api/public/embed/<embed_token>/...`, for embedding the enroll/subscribe forms on third-party sites. Each organization gets its own `embed_token` (a publishable identifier, not a secret) instead of a caller-supplied `organization_id`, with independent per-IP/per-email/per-token rate limits (`EMBEDDABLE_ENROLLMENT_RATE_LIMITS`). See [#737](https://github.com/AvaCodeSolutions/django-email-learning/issues/737).
- **"Add to your site" embed-code button** — On the course detail page, public and enabled courses now show an "Add to your site" button that opens a dialog with a ready-to-paste `<script>` tag and a `<del-enroll-form>` custom element tag, letting organizations embed the enrollment form on their own website with no coding required. Automatically includes a newsletter subscribe checkbox when the course has a linked newsletter. See [#738](https://github.com/AvaCodeSolutions/django-email-learning/issues/738).

## [2.2.1] — 2026-07-18

### Added

- **`SocialLink` icons in newsletters** — Added the social links icon to the footer of newsletter email template.

## [2.2.0] — 2026-07-18

### Added

- **7 new `SocialLink` platforms** — Facebook, Instagram, TikTok, X (Twitter), WhatsApp Channel, Telegram Channel, and Substack, alongside the existing Website/YouTube/LinkedIn. Purely additive (existing data untouched). Available in both the platform admin organization form and the public organization page. See [#733](https://github.com/AvaCodeSolutions/django-email-learning/issues/733).

### Changed

- **Public organization page social links redesigned** — replaced the outlined text+icon buttons with compact circular icon-only buttons (label shown as a tooltip on hover), centered on mobile. Each icon now hovers to its own brand color instead of a generic accent color.

## [2.1.4] — 2026-07-16

### Changed

- **Course form tooltip UX on mobile** — the slug field's explanatory tooltip no longer relies on hover (unclear/inconsistent on touch); it now shows as helper text under the field while focused, and clears on blur. All tooltips in the course form (slug, IMAP connection, newsletter, instructors) now open on click/tap instead of hover or touch-hold. The three icon-only info buttons also gained an `aria-label`, since they previously had no accessible name at all.

## [2.1.3] — 2026-07-16

### Added

- **Course slug auto-populates from the title when creating a course** — the slug field now live-derives from the title as you type (lowercased, hyphenated, capped at 50 characters), until you edit the slug field directly, at which point auto-sync stops and the slug stays exactly as typed. Edit mode is unaffected — the slug field there was already locked once a course exists. See [#730](https://github.com/AvaCodeSolutions/django-email-learning/issues/730).

## [2.1.2] — 2026-07-16

### Fixed

- **Organization logo deleted on every unrelated field update** — `OrganizationForm`'s local logo state was never seeded from the organization's existing logo, so it was indistinguishable from "user explicitly removed the logo." Saving any change (name, description, `is_public`, social links) on an organization that already had a logo silently wiped it. Fixed by seeding from the existing logo path and only signaling a change when it actually differs from that baseline, matching the pattern already used for course images. See [#725](https://github.com/AvaCodeSolutions/django-email-learning/issues/725).

## [2.1.1] — 2026-07-16

### Changed

- **Platform UI restyle** — no functional/API changes, visual only:
  - Primary color changed from purple (`#7c86ff`) to indigo (`#4f46e5`); several places that had the old purple hardcoded as a literal instead of a theme reference were fixed to track the theme color going forward.
  - Sidebar: the active nav item no longer renders as a clickable link when it's the exact current page (still highlighted, and still a link, when a sub-page of that section is active); lighter active/hover backgrounds; icon color now derives from the surrounding text color instead of a fixed purple.
  - Buttons: dropped the gradient hover overlay on contained buttons in favor of a flat color that darkens on hover; increased default padding.
  - Tables: removed alternating row stripes in favor of one flat light-gray tint for all rows; header is now white/bold in light mode instead of purple-tinted.
  - Public organization/course pages: hero boxes and the newsletter subscription box switched from a light-purple wash to light gray, and the newsletter box's email field/submit button are now a single attached control; mobile-only centering fixes for the org logo, org name, and course card enroll buttons.

## [2.1.0] — 2026-07-16

### Changed

- **`Organization.website`/`youtube_channel`/`linkedin_page` replaced by a `SocialLink` model** — these three fixed `URLField`s are gone; social links are now stored as `SocialLink` rows (`organization` FK, `platform` enum currently `website`/`youtube`/`linkedin`, `url`), so adding a new platform in the future is just a new enum choice rather than a schema change.
  - `GET`/`POST` responses for `/api/platform/organizations/` and `/api/platform/organizations/<id>/`, and the public organization/course pages, now return `social_links: [{platform, url}, ...]` instead of the flat `website`/`youtube_channel`/`linkedin_page` fields. The bundled platform admin form and public organization page (both included in this package) are updated to match.
  - `POST` requests to create or update an organization now take `social_links: [{platform, url}, ...]` instead of the three flat fields. On update, omitting `social_links` leaves existing links untouched; passing a list fully replaces them.
  - Existing data is migrated automatically: a data migration backfills `SocialLink` rows from the old fields before they're dropped, so no manual backfill step is needed when upgrading.
  - The platform admin organization form and the public organization page now render a generic, repeatable list of social links instead of three hardcoded fields.
  - See [#722](https://github.com/AvaCodeSolutions/django-email-learning/issues/722) for the full design rationale.

## [2.0.1] — 2026-07-16

### Fixed

- **Missing OAuth scope for Google group enrollment** — `GoogleGroupEnrollmentHandler` requested `admin.directory.user.readonly` and `admin.directory.group.readonly` but not `admin.directory.group.member.readonly`, which is required to read group membership. Added the missing scope.

## [2.0.0] — 2026-07-15

### Changed

- **Job-trigger HTTP endpoints now run asynchronously** — `deliver_contents`, `check_imap_connections`, `send_quiz_reminders`, `deactivate_inactive_enrollments`, and `send_newsletters` now hand the job off to a pluggable executor instead of running it inline and blocking the request until it finishes. This is a breaking change to the response contract of all five endpoints:
  - A successful trigger now returns `202` immediately with a `job_execution_id`, before the job has actually finished. Job success/failure is **no longer reflected in the trigger response** — poll the new `GET /api/jobs/executions/<job_execution_id>/` endpoint instead.
  - Hitting an endpoint while that job is already running now returns `409` with the `job_execution_id` of the in-progress execution, instead of silently returning `202` without doing anything (the previous, undocumented behavior).
  - `500` is now reserved for the rare case where the job couldn't even be handed off to the executor (e.g. the configured backend is unreachable), rather than the job itself failing.
  - By default, jobs run on an in-process `ThreadPoolExecutor` (size configurable via the new `JOB_EXECUTOR_MAX_WORKERS` setting, default `4`). Library users can plug in Celery, RQ, Django-Q, or another backend by implementing `JobExecutorProtocol` (`django_email_learning.ports.job_executor_protocol`) and pointing the new `JOB_EXECUTOR` setting at it — see the installation docs.
  - See the [async job execution issue](https://github.com/AvaCodeSolutions/django-email-learning/issues/720) for the full design rationale.

### Added

- **New `GET /api/jobs/executions/<job_execution_id>/` endpoint** — returns `job_name`, `status` (`running`/`completed`/`failed`/`stale`), `started_at`, `finished_at`, and `error` for a specific job execution. Use this to check the outcome of a job triggered via the endpoints above.
- **`JobStatus.FAILED`** and a new `JobExecution.error` field — a job that raises now gets an explicit `failed` row with the exception message attached, instead of being left at `running` until the 2-hour staleness sweep reclassifies it as `stale`. Requires a new migration.
- **`JOB_EXECUTOR` / `JOB_EXECUTOR_MAX_WORKERS` settings** — see above.

## [1.19.0] — 2026-07-14

### Fixed

- **Stored XSS via unsanitized user text on public pages** — `Course.description`/`target_audience`, `Organization.description`, and `Certificate.name_on_certificate` are plain-text-intended fields (no rich-text editor exists for any of them) but were rendered via `dangerouslySetInnerHTML` on public, unauthenticated pages with no sanitization at any layer. A payload like `<img src=x onerror=alert(document.cookie)>` executed immediately for any visitor — including on the same page as the public enrollment form. Fixed at both layers: a new `strip_html()` helper strips all markup at write time (pydantic validators for `Course`/`Organization`, and `SubmitCertificateFormView`), and the affected React components (`Course.jsx`, `Organization.jsx`, `Certificate.jsx`) now use plain JSX interpolation instead of `dangerouslySetInnerHTML`, as defense in depth. Also fixed a JSON-LD script-tag injection on the same public course/organization pages: `json.dumps()` doesn't escape `<`/`>`, so a description containing `</script><script>...</script>` could close the JSON-LD `<script>` block early regardless of JSON string quoting; the JSON is now escaped the same way Django's `json_script` template filter does. See [GHSA-w7h2-pp89-53q3](https://github.com/AvaCodeSolutions/django-email-learning/security/advisories/GHSA-w7h2-pp89-53q3).
- **No server-side sanitization on rich-text fields** — `Lesson.content` and `Sendout.body` are genuinely HTML-intended (both use the `ContentEditor` rich-text editor), but the API accepted whatever HTML was POSTed with no validation, so the editor's own UI restrictions could be bypassed with a direct request. Added a `sanitize_rich_text()` helper, an allowlist restricted to the tags/attributes the editor actually produces — paragraphs, headings, bold/italic, links, images (including width/height), lists, blockquotes, code blocks, and `text-align` styling — stripping `script`/`iframe`/`on*` attributes/`javascript:` hrefs/arbitrary CSS regardless of what's submitted.

---

## [1.18.0] — 2026-07-13

### Fixed

- **Cross-organization IDOR across course, learner, assignment, and organization-membership API views** — several API views verified the requester belongs to the `organization_id` in the URL, but then fetched the actual object (a `Course`, `CourseContent`, `Learner`, `Enrollment`, `AssignmentSubmission`, or `OrganizationUser`) by its own ID alone, without checking it belonged to that organization. This let a member of one organization read, modify, or delete another organization's data by substituting a different ID:
  - `SingleCourseView`, `CourseContentView`, `ReorderCourseContentView`, and `SingleCourseContentView` now scope every `Course`/`CourseContent` lookup by `organization_id`. The two delete paths were the most severe — any editor/instructor/admin of their own organization could previously delete another organization's entire course or any content item in it.
  - `SingleOrganizationUserView.delete` now scopes by `organization_id`, closing a path that let an organization admin remove any user's membership from *any other* organization.
  - `GetOrCreateUserByEmail` now authorizes against the organization named in the request body instead of the requester's own active organization, closing a path that let an org admin trigger an invite/password-reset email that named an organization they have no relationship to.
  - `SingleLearnerView`, `EnrollmentView`, and `EnrollmentsStatisticsView` now scope their queries by `organization_id`.
  - `SubmittedAssignmentDetailView` now scopes by `organization_id` and `course_id`.

  See [GHSA-q8c3-pjqw-h7rw](https://github.com/AvaCodeSolutions/django-email-learning/security/advisories/GHSA-q8c3-pjqw-h7rw).

---

## [1.17.0] — 2026-07-13

### Fixed

- **Cross-organization course access (IDOR) on the course detail page** — `CourseView` didn't verify that the requested `course_id` belonged to an organization the requester is a member of, so any authenticated member of any organization could view another organization's course details by changing the ID in the URL. `is_an_organization_member()` now requires an explicit way to resolve which organization a request should be checked against — either an `organization_id` in the URL, or a `resolve_org_id` callable that looks up the requested object's owning organization — and fails closed (403) instead of silently falling back to an organization the requester happens to belong to. See [GHSA-6w35-hmhh-pv63](https://github.com/AvaCodeSolutions/django-email-learning/security/advisories/GHSA-6w35-hmhh-pv63).
- **Removed the "first org membership" fallback from `is_an_organization_member()`** — views that authorize against the requester's active organization rather than a specific object (`Learners`, `Analytics`, the organizations list, `PrivateFileView`, `JobsStatus`, the session-update endpoint) previously fell back to an arbitrary org membership if the session hadn't been seeded yet, which isn't necessarily the org the requester is actually working in. This fallback now only ever consults the session and denies the request if it's empty, rather than guessing. If your app's login redirect lands directly on one of those views instead of a page that populates the session first (e.g. the courses list), that first request may now get a 403 — redirect through a page that sets `active_organization_id` first, or set it explicitly before those requests.

---

## [1.16.0] — 2026-07-12

### Added

- **Configurable `SENDOUT_ALLOWED_RESOLVER` for newsletter sendouts** — `DJANGO_EMAIL_LEARNING["NEWSLETTERS"]["SENDOUT_ALLOWED_RESOLVER"]` is a dotted-path callable `(sendout: Sendout) -> bool`, checked once per due sendout in `DatabaseSendoutQueue` right before it's fanned out to subscribers. Defaults to always-allowed. Mirrors the existing `LEARNERS_CAP_RESOLVER` pattern, and is useful for e.g. capping how many sendouts an organization can send per period. A denied sendout is moved straight to a new terminal `Sendout.Status.BLOCKED` state (`blocked_reason="denied_by_resolver"`) rather than retried, since a cap that's already hit this poll will almost certainly still be hit moments later.
- **`SENDOUT_BLOCKED_MESSAGE` setting** — an optional plain string shown as a tooltip next to a sendout's "Blocked" status in the platform UI, so library users can explain to admins why sendouts get blocked, instead of a generic fallback message.

---

## [1.15.0] — 2026-07-11

### Added

- **Organization logo on verify-enrollment/unsubscribe/OAuth result pages** — these pages now resolve the relevant organization (via the enrollment, the unsubscribe token, or the course tied to the OAuth session) and show its uploaded logo, falling back to the platform-wide `DJANGO_EMAIL_LEARNING["LOGO"]` setting (or the built-in default) when the organization has none.
- **"You can now close this window" hint** — shown under the success/error message on the verify-enrollment/unsubscribe/OAuth result pages once there's nothing left for the user to do.

### Changed

- **Redesigned verify-enrollment/unsubscribe/OAuth result page layout** — the card now fills the viewport height instead of hugging the top with a lot of empty space below on desktop, content is positioned using a golden-ratio split rather than dead-centering, and the drop shadow is softer.

---

## [1.14.1] — 2026-07-10

### Fixed

- **Learners cap counted every learner, not just active ones** — `Organization.can_enroll_learner()` counted every `Learner` row against `MAX_LEARNERS_PER_ORGANIZATION`, regardless of enrollment status, so a learner with no enrollment (or only an unverified/completed/deactivated one) still counted toward the cap. It now counts only distinct learners with at least one active enrollment.

---

## [1.14.0] — 2026-07-10

### Fixed

- **Learner photos stored in private storage, not public** — `Learner.photo` (including photos imported during Google Workspace group enrollment) was previously saved via Django's default public media storage, so anyone with the URL could view a learner's photo without authentication. It now uses the existing private-storage mechanism (`PRIVATE_FILE_STORAGE_ALIAS`/`PRIVATE_FILE_STORAGE_LOCATION`, or a local `private_files/` folder if unconfigured), served through an access-controlled endpoint. `PrivateFileView`'s allowed roles were broadened from admin/instructor to admin/editor/instructor/viewer to match who can already see the Learners page. Existing photos already in public storage are left as-is and continue to work via a fallback; only new photos go to private storage going forward.
- **Google Workspace group enrollment OAuth redirect failing with "Scope has changed"** — Google commonly grants additional scopes (`openid`, `userinfo.email`, `userinfo.profile`) beyond what's requested, especially once a user has previously authorized the same OAuth client for another purpose. `oauthlib` treated any such scope mismatch as fatal, turning an otherwise-successful authorization into a 400. `OAUTHLIB_RELAX_TOKEN_SCOPE` is now set before the token exchange so a superset of granted scopes is no longer rejected.

---

## [1.13.3] — 2026-07-09

### Changed

- **Minor style improvement** — x-padding removed from the navbar custom component for the mobile view so it can be adjusted by component creators.

---

## [1.13.2] — 2026-07-09

### Fixed

- **`navbarCustomComponents` hidden on mobile** — these were only rendered in the top `AppBar` (`display: { xs: 'none', md: 'flex' }`), so they simply disappeared below the `md` breakpoint with no fallback. They now also render as individual rows inside the sidebar `Drawer` on mobile, grouped above the existing `sidebarCustomComponent` slot at the bottom of the sidebar. Desktop (`md+`) behavior is unchanged.

---

## [1.13.1] — 2026-07-09

### Changed

- **Optimized logo file sizes** — resized static logo assets to their actual display dimensions.

---

## [1.13.0] — 2026-07-09

### Added

- **Configurable learners-per-organization cap** — `Organization.get_learners_cap()`/`can_enroll_learner()` let you cap how many learners an organization can enroll, enforced in `EnrollCommand.execute()` across every enrollment path (platform, public, OAuth group enrollment, IMAP). Defaults to unlimited via `DJANGO_EMAIL_LEARNING["LEARNERS"]["MAX_LEARNERS_PER_ORGANIZATION"]`; set `LEARNERS_CAP_RESOLVER` to a dotted path to a `callable(organization) -> int` for custom per-organization logic (e.g. tiered plans). Exposed as a boolean only — `can_enroll_learner` in the platform organization API and `enrollmentOpen` in the public `appContext` — so clients can gate the UI without leaking capacity numbers.

---

## [1.12.0] — 2026-07-08

### Added

- **`can_add_member` feature flag and hook** — mirrors `can_create_course`: a `can_add_member` entry is included in `appContext.availableFeatures` by default (overridable by subclassing `get_available_features()`), and a new `OrganizationMemberCreationMixin.can_add_member()` hook (default `True`, overridable) is checked before creating an organization member via the API, with its result echoed back in the response. The "Add User" button on the organization page is disabled with a tooltip when not allowed.

---

## [1.11.2] — 2026-07-08

### Fixed

- **Organization member management security** — the role/profile update endpoint (`POST /organizations/<id>/users/<user_id>/`) had no authorization check at all; it now correctly requires the admin role, matching the existing delete endpoint.
- **Self-removal/self-demotion prevention** — an organization admin can no longer remove their own membership or change their own role. They can still update their own display name and photo. Another admin must perform those actions instead.

---

## [1.11.1] — 2026-07-06

### Added

- **Member avatars in the organization Members table** — shows each member's photo if set, or a first-letter fallback otherwise, matching the existing Learners table.

---

## [1.11.0] — 2026-07-06

### Added

- **`NEWSLETTERS.FROM_DOMAIN` setting** — generates a per-organization newsletter sender address (`<snake_cased_organization_name>@<FROM_DOMAIN>`, with the organization's name as the display name) instead of sending every newsletter from the same fixed address. Overrides `NEWSLETTERS.FROM_EMAIL` and the top-level `FROM_EMAIL` when set.

---

## [1.10.3] — 2026-07-05

### Fixed

- **Sidebar navigation** — the light/dark theme toggle moved out of the top navbar into its own "Appearance" section in the sidebar, with outlined icons.

---

## [1.10.2] — 2026-07-05

### Fixed

- **Analytics downloads** — CSV download buttons are now disabled when there's no data to export instead of producing an empty file.

---

## [1.10.1] — 2026-07-05

### Fixed

- **Course public page** — no-image courses now show a placeholder instead of hiding the title/enroll button, and the organization info box no longer leaves an empty column when there's no logo.
- **Organization logo removal** — removing an existing organization logo and saving now actually clears it on the backend.

---

## [1.10.0] — 2026-07-05

### Changed

- **Public organization/course page UX polish** — smaller layout, copy, and styling improvements across the public organization and course pages (course card image placeholder, enrollment button state, social link buttons, header layout, and related spacing fixes).

---

## [1.9.0] — 2026-07-05

### Added

- **Public course page link on the course detail page** — when a course is enabled, public, and belongs to a public organization, its page now shows a "Public page" button (with a globe icon) that opens the course's public page in a new tab, plus a copy-link icon to copy the URL directly. Backed by a new `Course.public_url` model property, mirroring the existing `Organization.public_url`.
- **Public-organization guard on the "Public Course" toggle** — the course form now forces "Public Course" off and disables the toggle when the organization itself isn't public, since a course can't be publicly reachable in that case. The new `organizationIsPublic` flag is exposed on the shared platform `appContext`.
- **Clearer form guidance** — the external references helper text now explains that these links are shown to learners on the course's public page before they enroll, and the course form gained divider separators between the References, IMAP Connection, Newsletter, and Upload Image sections for visual consistency.

---

## [1.8.0] — 2026-07-04

### Added

- **`PRIVATE_FILE_STORAGE_ALIAS` setting** — private files can now be backed by a completely different storage backend than public media (e.g. a separate S3 bucket), by pointing this setting at an entry in the project's own `STORAGES` setting. Previously, `PRIVATE_FILE_STORAGE_LOCATION` only let you change the path within a hard-coded `FileSystemStorage`, with no way to use S3/GCS/Azure for private files. `PRIVATE_FILE_STORAGE_LOCATION` remains the default when no alias is set.

---

## [1.7.1] — 2026-07-03

### Added

- **"enable it" only links when the course has content** — the single-course page's disabled-course banner now renders "enable it" as a clickable link only when the course actually has at least one piece of content; otherwise it's plain text, since enabling would just fail the existing "no content" guard.

### Fixed

- **`isInstructor` context now matches `can_act_as_instructor()`** — `BasePlatformView`'s `appContext.isInstructor` previously ran its own inline `role="instructor"` check, diverging from `OrganizationUser.can_act_as_instructor()` (used everywhere else), which also requires a `display_name` and additionally covers admins. Also removed an unused `isInstructore` typo in `Course.jsx` that was dead code.

---

## [1.7.0] — 2026-07-03

### Added

- **Enable/disable error feedback and inline "enable it" action** — `EnableCourseSwitchPopup` now shows the API's error message (e.g. the "no content" guard from 1.5.0) as an alert inside the confirmation dialog instead of failing silently, and disables its buttons while the request is in flight. The single-course page's disabled-course banner now renders "enable it" as a clickable link that opens the same confirmation dialog; on success the banner, enrollment analytics summary, and enroll button all update immediately without a page reload.
- **`window.DialogAPI` available on every platform page** — moved from the single-course page to the shared navbar layer (`Base.jsx`), so `window.DialogAPI` (`show`, `close`, `setMaxWidth`, `setCloseOnBackdropClick`, `getDialogBackdropClickSetting`) is available consistently across the whole platform instead of disappearing as soon as the user navigates away from a course. The course page keeps its own separate local dialog for its internal forms, unaffected.

---

## [1.6.0] — 2026-07-03

### Added

- **Script/style URL support for navbar custom components** — each entry in `appContext.navbarCustomComponents` can now include `styleUrl`/`scriptUrl` in addition to `html`, matching the `WebComponent` shape already used for the course-page and sidebar custom components. `BasePlatformView` collects the unique `styleUrl`/`scriptUrl` values across all navbar slots and injects one `<link>`/plain `<script src="...">` tag per unique URL (deduplicated across slots, no `type="module"`).

---

## [1.5.0] — 2026-07-03

### Added

- **Disabled-course guards on the course page and API** — the single-course page now exposes `appContext.courseEnabled` and shows a warning banner while hiding the enrollment analytics summary when a course is disabled. The "Enroll Learner" button (manual email and Google Workspace group enrollment) is disabled while the course is disabled. Server-side, enabling a course (`enabled: true`) with no `CourseContent` now fails with a clear `409` error instead of silently succeeding.

---

## [1.4.0] — 2026-07-02

### Added

- **`navbarCustomComponents` slot for the desktop navbar** — `appContext.navbarCustomComponents` (default `[]`) lets views fill the previously empty space in the desktop navbar with one or more independent widgets. Views populate it directly in `get_context_data` (the same pattern `CustomComponentCourseView` already uses for `customComponent`) with a list of `{slot, html}` entries, each rendered via `dangerouslySetInnerHTML` in `MenuBar.jsx`, keyed by slot, and shown only at `md`+ widths.

---

## [1.3.0] — 2026-07-01

### Added

- **`NewsletterAccessMixin` for newsletter API views** — library users can now override `newsletter_access_allowed(request, *args, **kwargs) -> bool` (default `True`) to gate access to the newsletter feature (e.g. behind a plan or feature flag), independent of the existing role-based `accessible_for` checks. Applied to all newsletter API views (`NewsletterView`, `SingleNewsletterView`, `SendoutView`, `SingleSendoutView`, `SubscriberView`, `SingleSubscriberView`, `SubscribersCsvExportView`).
- **`EditTextView` access hook and `instructor` role** — `EditTextView` now supports an overridable `ai_edit_text_access_allowed(request, *args, **kwargs) -> bool` hook (default `True`), checked before the role-based access check. The `instructor` role has also been added to the allowed roles for AI text editing, matching the pattern already used for content-editing actions elsewhere (courses, learners, oauth).
- **`BaseOAuthSessionHandler` and overridable OAuth request serializer** — `BaseGroupEnrollmentHandler` now extends a new shared `BaseOAuthSessionHandler`, so future non-enrollment OAuth handlers (e.g. authentication-only) won't inherit enrollment-specific fields like `course_id`. The shared base adds an `access_allowed(request) -> bool` hook (default `True`), checked in `SessionsView` before the role-based check. A new `OAuthSessionRequestMixin` with `get_create_session_request_class()` lets library users plug in a custom `CreateSessionRequest` to support their own handler types, kept in sync between `SessionsView` and `RedirectView`.

---

## [1.2.4] — 2026-06-30

### Changed

- **Split `platform/api/views.py` into domain modules** — the 600+ line flat file has been replaced with a `platform/api/views/` package grouping views by domain (`courses`, `learners`, `organisations`, `newsletters`, `oauth`, `assignments`, `misc`). All existing imports and URL configs are unchanged.
- **Split `platform/views.py` into domain modules** — same treatment for the platform-facing views, now organised under `platform/views/` (`base`, `courses`, `learners`, `organisations`, `newsletters`, `misc`).
- **Split `platform/api/serializers.py` into domain modules** — the 1462-line flat serializers file is now a `platform/api/serializers/` package with one module per domain plus a `common.py` for shared types that prevents circular imports. All 60+ classes remain importable from the same path.
- **Ruff configuration** — added `[tool.ruff]` config to `pyproject.toml` with `target-version = "py312"`, isort rule set (`I`), and `known-first-party` for consistent import ordering across the codebase.
- **ESLint updated to v10.6.0.**

---

## [1.2.3] — 2026-06-29

### Fixed

- **`ImageUpload` component uploaded to wrong organisation** — the component hardcoded `/organizations/1/files/` in its upload URL, causing image uploads to always target org 1 regardless of the active organisation. An `organizationId` prop has been added and all four call sites (`OrganizationForm`, `UserForm`, `CourseForm`, `CreateInstructorForm`) now pass the correct org ID.

---

## [1.2.2] — 2026-06-29

### Fixed

- **Org admin can now edit their organisation** — users with the `org_admin` role were incorrectly blocked from editing their organisation's name, description, logo, and other fields. The API was guarded by `is_platform_admin()` instead of the role-scoped `accessible_for` check, and the frontend edit button was hidden behind `isPlatformAdmin`. Both are now fixed: org admins can edit their own organisation but not others, and platform admins retain full access including delete.

---

## [1.2.1] — 2026-06-29

### Added

- **`can_create_course` in create and delete responses** — the `POST /courses/` (create) and `DELETE /courses/{id}/` (delete) API responses now include a `can_create_course: bool` field, evaluated after the operation completes. This allows the frontend to update its UI immediately after a mutation without an extra round-trip.
- **Frontend reacts to `can_create_course`** — the *Add Course* button is now disabled (rather than hidden) when `can_create_course` is `false`, and re-enables automatically after a course is deleted if the hook permits it.
- **Customisable blocked-state message** — library users can set `cannotCreateCourseMessage` in the app context to a plain string or HTML (including links) which is displayed as an info alert below the disabled button. Useful for directing users to an upgrade page when a plan limit is reached.

---

## [1.2.0] — 2026-06-29

### Added

- **`CourseView.can_create_course()` hook** — library users can now subclass `CourseView` and override `can_create_course(request, organization_id) -> bool` to inject custom course creation logic (e.g. plan-based limits, feature flags, subscription checks). The default implementation returns `True`, so existing behaviour is unchanged. Returning `False` rejects the request with a `403` before any database work happens.

---

## [1.1.1] — 2026-06-27

### Fixed

- `send_newsletters`: when every subscriber delivery permanently fails, `scheduled_at` is now bumped 10 minutes into the future after resetting deliveries. Previously the sendout's past `scheduled_at` caused the next job run to pick it up immediately, creating a tight retry loop against a broken email configuration.

---

## [1.1.0] — 2026-06-26

Newsletter feature: organisations can now manage newsletters, grow a subscriber list, and send scheduled email campaigns directly from the platform.

### Added

- **Newsletter management** — create and manage newsletters per organisation with title and language; link a newsletter to a course so learners auto-subscribe on enrollment
- **Subscriber management** — public subscription form on the organisation page; per-subscriber unsubscribe token and one-click unsubscribe link in every email; configurable max-subscriber cap (`DJANGO_EMAIL_LEARNING["NEWSLETTERS"]["MAX_SUBSCRIBERS"]`); subscriber list with CSV export in the org admin UI
- **Sendout scheduling** — create and schedule sendouts with subject, rich-text body, and inline image uploads; edit or delete a sendout before it is sent
- **Automated email delivery** — `send_newsletters` management command and matching HTTP trigger endpoint (`/api/jobs/send_newsletters/`); per-subscriber `SendoutDelivery` tracking with configurable retry limit (`NEWSLETTERS.MAX_RETRIES`, default 3); best-effort completion (marked SENT when ≥1 subscriber received it); automatic reset and dual-channel alert (log + metric) when every delivery fails, indicating a configuration-level issue
- **HTML email template** — `emails/newsletter_sendout.html` is attached as an alternative part; plain-text fallback included; descriptive unsubscribe sentence rendered from the template
- **New settings keys** under `DJANGO_EMAIL_LEARNING`:
  - `NEWSLETTERS.FROM_EMAIL` — sender address for newsletter emails (falls back to `FROM_EMAIL`, then `webmaster@localhost`)
  - `NEWSLETTERS.MAX_RETRIES` — per-subscriber delivery retry limit (default `3`)
  - `NEWSLETTERS.MAX_SUBSCRIBERS` — subscriber cap per newsletter (default unlimited)
  - `SENDOUT_QUEUE` — optional custom queue class (defaults to `DatabaseSendoutQueue`)
- **New metric** — `sendout_all_deliveries_failed` emitted when every subscriber delivery permanently fails for a sendout

### Migration note

This release ships a single squashed migration (`0002_newsletter_feature`) that covers the entire newsletter feature. New installs will apply it automatically.

If you are upgrading from a pre-release build that already has `0002`–`0005` applied, fake the squashed migration instead of running it:

```bash
python manage.py migrate --fake django_email_learning 0002_newsletter_feature
```

---

## [1.0.0] — 2026-06-22

First stable release. The public API, data models, and migration history are
now considered stable. Future releases will follow semantic versioning.

### Highlights

- Complete course authoring platform with lesson, quiz, and assignment content types
- Learner enrollment lifecycle (enroll → verify → deliver → graduate → certificate)
- Role-based access control (admin, editor, instructor, viewer)
- IMAP integration for email-based learner interactions
- Google Workspace bulk enrollment (optional)
- AI-assisted lesson editing (optional)
- Platform feature flags via `PlatformFeature` enum with override support
- Configurable quiz defaults (blocking, deadline, limited attempts, reminder interval)
- Certificate email on course completion (per-course opt-in via `send_certificate`)
- REST API for all platform and learner-facing operations
- Squashed migration history — new installs use a single `0001_initial` migration

### Upgrade note for beta installs

If you are upgrading from a beta version that already has an applied migration
history, fake the squashed migration rather than running it:

```bash
python manage.py migrate --fake django_email_learning 0001_initial
```
