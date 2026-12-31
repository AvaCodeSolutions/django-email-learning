import { describe, it, expect, beforeEach, vi } from 'vitest';
import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '../test-utils';
import Course from '../../../platform/course/Course';

vi.mock('../../render.jsx');
vi.mock('vite/modulepreload-polyfill', () => ({}));
vi.mock('@melloware/coloris', () => {
  const coloris = vi.fn();
  coloris.init = vi.fn();
  return { default: coloris };
});

const localeMessages = {
  course_management: 'Courses',
  course_disabled_banner: 'This course is disabled. Learners cannot be enrolled until you ENABLE_LINK.',
  course_disabled_banner_link: 'enable it',
  course_disabled_banner_no_content: 'This course is disabled. Add a lesson and publish it first.',
  course_disabled_banner_read_only: 'This course is disabled. Learners cannot be enrolled.',
  enable_course: 'Enable COURSE_NAME',
  course_enable_confirmation: 'Are you sure you want to enable the course COURSE_NAME?',
  cancel: 'Cancel',
  continue: 'Continue',
  server_error: 'Server error occurred. Please try again later.',
  enroll_learner: 'Enroll Learner',
  tab_manage_course_content: 'Manage Course Content',
  tab_submitted_assignments: 'Submitted Assignments',
  tab_course_analytics: 'Course Analytics',
  total_enrollments: 'Total Enrollments',
  add_to_your_site: 'Add to your site',
  embed_customize_form_title: 'Customize your form',
  embed_code_dialog_title: 'Embed on your site',
  embed_code_dialog_description: 'Paste this snippet into your own website.',
  embed_code_loading: 'Loading embed code...',
  embed_code_error: "Couldn't load the embed code. Please try again.",
  copy_embed_code: 'Copy embed code',
  embed_code_copied: 'Copied!',
  embed_preview_title: 'Preview',
  embed_include_course_title: 'Show course title',
  embed_include_course_image: 'Show course image',
  embed_include_newsletter_check: 'Include newsletter subscribe checkbox',
  embed_button_bg_color_label: 'Button background',
  embed_button_text_color_label: 'Button text color',
  close: 'Close',
  delete: 'Delete',
  delete_content_confirmation: 'Are you sure you want to delete the content: CONTENT_TITLE?',
  content_delete_failed: 'Failed to delete content. Please try again.',
  title: 'Title',
  type: 'Type',
  published: 'Published',
  actions: 'Actions',
  add: 'Add',
  lesson: 'Lesson',
  quiz: 'Quiz',
  assignment: 'Assignment',
  decision: 'Decision',
  track: 'Track',
};

// An enabled course always has published content on its main spine; without it the
// page treats the course as disabled.
const publishedContents = [
  { id: 1, title: 'Intro lesson', type: 'lesson', waiting_period: null, is_published: true, track_id: null },
];

const baseAppContext = {
  courseId: '5',
  courseTitle: 'Sample Course',
  userRole: 'admin',
  localeMessages,
};

describe('Course', () => {
  beforeEach(() => {
    window.localStorage.setItem('activeOrganizationId', '1');
    global.fetch.mockImplementation((url) => {
      if (url.includes('/contents')) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: publishedContents }) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    });
  });

  it('does not show the disabled banner when the course is enabled', () => {
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, courseEnabled: true },
    });
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('does not show the disabled banner when courseEnabled is not provided', () => {
    renderWithProviders(<Course />, { appContext: baseAppContext });
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('shows the disabled banner with a linked "enable it" when the course has published content', () => {
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, courseEnabled: false, courseHasPublishedContent: true },
    });
    expect(screen.getByRole('alert')).toHaveTextContent(
      'This course is disabled. Learners cannot be enrolled until you enable it.'
    );
    expect(screen.getByRole('button', { name: 'enable it' })).toBeInTheDocument();
  });

  it('says to publish a lesson first when the course has no published content', () => {
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, courseEnabled: false, courseHasPublishedContent: false },
    });
    expect(screen.getByRole('alert')).toHaveTextContent(
      'This course is disabled. Add a lesson and publish it first.'
    );
    expect(screen.queryByRole('button', { name: 'enable it' })).not.toBeInTheDocument();
  });

  it('does not offer to enable the course to a viewer', () => {
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, userRole: 'viewer', courseEnabled: false, courseHasPublishedContent: true },
    });
    expect(screen.getByRole('alert')).toHaveTextContent('This course is disabled. Learners cannot be enrolled.');
    expect(screen.queryByRole('button', { name: 'enable it' })).not.toBeInTheDocument();
  });

  it('opens the enable confirmation dialog when "enable it" is clicked', async () => {
    const user = userEvent.setup();
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, courseEnabled: false, courseHasPublishedContent: true },
    });
    await user.click(screen.getByRole('button', { name: 'enable it' }));
    expect(await screen.findByText('Enable Sample Course')).toBeInTheDocument();
  });

  it('hides the disabled banner and re-enables the Enroll button after confirming enable', async () => {
    const user = userEvent.setup();
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, courseEnabled: false, courseHasPublishedContent: true },
    });
    await user.click(screen.getByRole('button', { name: 'enable it' }));
    await user.click(await screen.findByRole('button', { name: 'Continue' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: localeMessages.enroll_learner })).toBeEnabled();
  });

  it('disables the Enroll Learner button when the course is disabled', () => {
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, courseEnabled: false },
    });
    expect(screen.getByRole('button', { name: localeMessages.enroll_learner })).toBeDisabled();
  });

  it('keeps the Enroll Learner button enabled when the course is enabled', () => {
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, courseEnabled: true },
    });
    expect(screen.getByRole('button', { name: localeMessages.enroll_learner })).toBeEnabled();
  });

  it('hides the enrollment analytics summary when the course is disabled', () => {
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, courseEnabled: false },
    });
    expect(screen.queryByText(localeMessages.total_enrollments)).not.toBeInTheDocument();
  });

  it('shows the enrollment analytics summary when the course is enabled', () => {
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, courseEnabled: true },
    });
    expect(screen.getByText(localeMessages.total_enrollments)).toBeInTheDocument();
  });

  it('shows the enrollment summary in the same row as the public link buttons', () => {
    renderWithProviders(<Course />, {
      appContext: {
        ...baseAppContext,
        courseEnabled: true,
        coursePublicUrl: 'https://example.com/public/organization/1/courses/sample-course/',
      },
    });
    const publicLink = document.querySelector('a[href="https://example.com/public/organization/1/courses/sample-course/"]');
    // label -> stat pill -> stats group -> the shared row
    const row = screen.getByText(localeMessages.total_enrollments).parentElement.parentElement.parentElement;
    expect(row).toContainElement(publicLink);
    expect(row).not.toContainElement(screen.getByRole('tablist'));
  });

  it('keeps the Add menu disabled until the content structure loads', async () => {
    let resolveContents;
    const contentsPromise = new Promise((resolve) => {
      resolveContents = resolve;
    });
    global.fetch.mockImplementation((url) => {
      if (url.includes('/contents')) {
        return contentsPromise;
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    });

    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, courseEnabled: true },
    });

    expect(screen.getByRole('button', { name: 'Add' })).toBeDisabled();

    resolveContents({ ok: true, json: () => Promise.resolve({ course_contents: [], tracks: [], transitions: [] }) });

    await waitFor(() => expect(screen.getByRole('button', { name: 'Add' })).toBeEnabled());
  });

  it('lists every content type and tracks in the Add menu', async () => {
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, courseEnabled: true },
    });

    const addButton = screen.getByRole('button', { name: 'Add' });
    await waitFor(() => expect(addButton).toBeEnabled());
    await userEvent.click(addButton);

    const menu = await screen.findByRole('menu');
    for (const label of ['Lesson', 'Quiz', 'Assignment', 'Decision', 'Track']) {
      expect(within(menu).getByRole('menuitem', { name: label })).toBeInTheDocument();
    }
  });

  it('hides the Track entry from users who cannot edit branching', async () => {
    renderWithProviders(<Course />, {
      appContext: { ...baseAppContext, userRole: 'instructor', courseEnabled: true },
    });

    const addButton = screen.getByRole('button', { name: 'Add' });
    await waitFor(() => expect(addButton).toBeEnabled());
    await userEvent.click(addButton);

    const menu = await screen.findByRole('menu');
    expect(within(menu).getByRole('menuitem', { name: 'Lesson' })).toBeInTheDocument();
    expect(within(menu).queryByRole('menuitem', { name: 'Track' })).not.toBeInTheDocument();
  });

  describe('activity tabs', () => {
    const mockActivity = ({ enrollments = 0, submissions = 0 }) => {
      global.fetch.mockImplementation((url) => {
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: publishedContents }) });
        }
        if (url.includes('/submitted_assignments/')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ items: [], count: submissions, page: 1, has_more: false }) });
        }
        if (url.endsWith('/courses/5/')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({
            enrollments_count: { unverified: 0, active: enrollments, deactivated: 0, completed: 0 },
          }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
    };

    it('hides the Submitted Assignments and Course Analytics tabs for a course with no activity', async () => {
      mockActivity({ enrollments: 0, submissions: 0 });
      renderWithProviders(<Course />, {
        appContext: { ...baseAppContext, isInstructor: true, courseEnabled: true },
      });

      await waitFor(() => expect(global.fetch).toHaveBeenCalledWith(expect.stringContaining('/submitted_assignments/?page_size=1'), expect.anything()));
      expect(screen.queryByRole('tab', { name: /Submitted Assignments/ })).not.toBeInTheDocument();
      expect(screen.queryByRole('tab', { name: /Course Analytics/ })).not.toBeInTheDocument();
    });

    it('opens on the submitted assignments when linked to with ?tab=submitted_assignments', async () => {
      window.history.replaceState(null, '', '/?tab=submitted_assignments');
      mockActivity({ enrollments: 1, submissions: 1 });
      renderWithProviders(<Course />, {
        appContext: { ...baseAppContext, isInstructor: true, courseEnabled: true },
      });
      window.history.replaceState(null, '', '/');

      expect(await screen.findByRole('tab', { name: /Submitted Assignments/, selected: true })).toBeInTheDocument();
    });

    it('shows the tabs once the course has a submission and an enrollment', async () => {
      mockActivity({ enrollments: 1, submissions: 1 });
      renderWithProviders(<Course />, {
        appContext: { ...baseAppContext, isInstructor: true, courseEnabled: true },
      });

      expect(await screen.findByRole('tab', { name: /Submitted Assignments/ })).toBeInTheDocument();
      expect(await screen.findByRole('tab', { name: /Course Analytics/ })).toBeInTheDocument();
    });

    it('keeps Submitted Assignments hidden from non-instructors even with submissions', async () => {
      mockActivity({ enrollments: 1, submissions: 1 });
      renderWithProviders(<Course />, {
        appContext: { ...baseAppContext, isInstructor: false, courseEnabled: true },
      });

      expect(await screen.findByRole('tab', { name: /Course Analytics/ })).toBeInTheDocument();
      expect(screen.queryByRole('tab', { name: /Submitted Assignments/ })).not.toBeInTheDocument();
    });
  });

  describe('"Add to your site" embed button', () => {
    const publicContext = {
      ...baseAppContext,
      courseEnabled: true,
      coursePublicUrl: 'https://example.com/public/organization/1/courses/sample-course/',
    };

    it('is hidden when embeddable enrollment is disabled', () => {
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, embeddableEnrollmentEnabled: false },
      });
      expect(screen.queryByRole('button', { name: 'Add to your site' })).not.toBeInTheDocument();
    });

    it('is hidden when the course has no public page', () => {
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, coursePublicUrl: null, embeddableEnrollmentEnabled: true },
      });
      expect(screen.queryByRole('button', { name: 'Add to your site' })).not.toBeInTheDocument();
    });

    it('is shown when embeddable enrollment is enabled and the course is public', () => {
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, embeddableEnrollmentEnabled: true },
      });
      expect(screen.getByRole('button', { name: 'Add to your site' })).toBeInTheDocument();
    });

    it('fetches and displays the embed snippet on click', async () => {
      const user = userEvent.setup();
      global.fetch.mockImplementation((url) => {
        if (url.includes('/embed_snippet/')) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                script_html: '<script src="https://example.com/embed/del-enroll-form.js"></script>',
                widget_html: '<del-enroll-form token="tok" course_id="sample-course"></del-enroll-form>',
              }),
          });
        }
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: publishedContents }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));

      expect(
        await screen.findByText('<script src="https://example.com/embed/del-enroll-form.js"></script>')
      ).toBeInTheDocument();
      expect(
        screen.getByText(
          '<del-enroll-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" course_id="sample-course"></del-enroll-form>'
        )
      ).toBeInTheDocument();
    });

    it('shows an error message when the embed snippet fails to load', async () => {
      const user = userEvent.setup();
      global.fetch.mockImplementation((url) => {
        if (url.includes('/embed_snippet/')) {
          return Promise.resolve({ ok: false, status: 409, json: () => Promise.resolve({ error: 'nope' }) });
        }
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: publishedContents }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));

      expect(await screen.findByRole('alert')).toHaveTextContent(localeMessages.embed_code_error);
    });

    it('closes the dialog when Close is clicked', async () => {
      const user = userEvent.setup();
      global.fetch.mockImplementation((url) => {
        if (url.includes('/embed_snippet/')) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                script_html: '<script src="https://example.com/embed/del-enroll-form.js"></script>',
                widget_html: '<del-enroll-form token="tok" course_id="sample-course"></del-enroll-form>',
              }),
          });
        }
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: publishedContents }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));
      await screen.findByText(
        '<del-enroll-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" course_id="sample-course"></del-enroll-form>'
      );
      await user.click(screen.getByRole('button', { name: 'Close' }));

      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    });

    it('does not show the newsletter checkbox switch when the course has no linked newsletter', async () => {
      const user = userEvent.setup();
      global.fetch.mockImplementation((url) => {
        if (url.includes('/embed_snippet/')) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                script_html: '<script src="https://example.com/embed/del-enroll-form.js"></script>',
                widget_html: '<del-enroll-form token="tok" course_id="sample-course"></del-enroll-form>',
              }),
          });
        }
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: publishedContents }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));
      await screen.findByText(
        '<del-enroll-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" course_id="sample-course"></del-enroll-form>'
      );

      expect(screen.queryByText('Include newsletter subscribe checkbox')).not.toBeInTheDocument();
    });

    it('shows a newsletter checkbox switch and removes the checkbox from the snippet when turned off', async () => {
      const user = userEvent.setup();
      global.fetch.mockImplementation((url) => {
        if (url.includes('/embed_snippet/')) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                script_html: '<script src="https://example.com/embed/del-enroll-form.js"></script>',
                widget_html:
                  '<del-enroll-form token="tok" course_id="sample-course" news_letter_check newsletter_title="Weekly"></del-enroll-form>',
              }),
          });
        }
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: publishedContents }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));
      await screen.findByText(
        '<del-enroll-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" course_id="sample-course" news_letter_check newsletter_title="Weekly"></del-enroll-form>'
      );

      const toggle = screen.getByRole('switch', { name: 'Include newsletter subscribe checkbox' });
      expect(toggle).toBeChecked();

      await user.click(toggle);

      expect(toggle).not.toBeChecked();
      await screen.findByText(
        '<del-enroll-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" course_id="sample-course"></del-enroll-form>'
      );
    });

    it('reflects a custom button background color typed into the color field', async () => {
      const user = userEvent.setup();
      global.fetch.mockImplementation((url) => {
        if (url.includes('/embed_snippet/')) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                script_html: '<script src="https://example.com/embed/del-enroll-form.js"></script>',
                widget_html: '<del-enroll-form token="tok" course_id="sample-course"></del-enroll-form>',
              }),
          });
        }
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: publishedContents }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));
      await screen.findByText(
        '<del-enroll-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" course_id="sample-course"></del-enroll-form>'
      );

      const bgColorField = screen.getByLabelText('Button background');
      await user.clear(bgColorField);
      await user.type(bgColorField, '#16a34a');

      await screen.findByText(
        '<del-enroll-form button_bg_color="#16a34a" button_text_color="#ffffff" token="tok" course_id="sample-course"></del-enroll-form>'
      );
    });

    it('shows a course title switch and removes course_title from the snippet when turned off', async () => {
      const user = userEvent.setup();
      global.fetch.mockImplementation((url) => {
        if (url.includes('/embed_snippet/')) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                script_html: '<script src="https://example.com/embed/del-enroll-form.js"></script>',
                widget_html:
                  '<del-enroll-form token="tok" course_id="sample-course" course_title="Sample Course"></del-enroll-form>',
              }),
          });
        }
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: publishedContents }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));
      await screen.findByText(
        '<del-enroll-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" course_id="sample-course" course_title="Sample Course"></del-enroll-form>'
      );

      const toggle = screen.getByRole('switch', { name: 'Show course title' });
      expect(toggle).toBeChecked();

      await user.click(toggle);

      expect(toggle).not.toBeChecked();
      await screen.findByText(
        '<del-enroll-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" course_id="sample-course"></del-enroll-form>'
      );
    });

    it('does not show the course image switch when the course has no image', async () => {
      const user = userEvent.setup();
      global.fetch.mockImplementation((url) => {
        if (url.includes('/embed_snippet/')) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                script_html: '<script src="https://example.com/embed/del-enroll-form.js"></script>',
                widget_html: '<del-enroll-form token="tok" course_id="sample-course"></del-enroll-form>',
              }),
          });
        }
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: publishedContents }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));
      await screen.findByText(
        '<del-enroll-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" course_id="sample-course"></del-enroll-form>'
      );

      expect(screen.queryByText('Show course image')).not.toBeInTheDocument();
    });

    it('shows a course image switch and removes course_image from the snippet when turned off', async () => {
      const user = userEvent.setup();
      global.fetch.mockImplementation((url) => {
        if (url.includes('/embed_snippet/')) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                script_html: '<script src="https://example.com/embed/del-enroll-form.js"></script>',
                widget_html:
                  '<del-enroll-form token="tok" course_id="sample-course" course_title="Sample Course" course_image="https://example.com/course.jpg"></del-enroll-form>',
              }),
          });
        }
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: publishedContents }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Course />, {
        appContext: { ...publicContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));
      await screen.findByText(
        '<del-enroll-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" course_id="sample-course" course_title="Sample Course" course_image="https://example.com/course.jpg"></del-enroll-form>'
      );

      const toggle = screen.getByRole('switch', { name: 'Show course image' });
      expect(toggle).toBeChecked();

      await user.click(toggle);

      expect(toggle).not.toBeChecked();
      await screen.findByText(
        '<del-enroll-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" course_id="sample-course" course_title="Sample Course"></del-enroll-form>'
      );
    });
  });

  describe('deleting course content', () => {
    const contents = [
      { id: '7', title: 'Welcome Lesson', type: 'lesson', waiting_period: null, is_published: true },
    ];

    const mockFetchWithDeleteResponse = (deleteResponse) => {
      global.fetch.mockImplementation((url, options) => {
        if (options?.method === 'DELETE') {
          return Promise.resolve(deleteResponse);
        }
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: contents }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
    };

    it('surfaces the server message when deletion is rejected with a 409', async () => {
      const user = userEvent.setup();
      mockFetchWithDeleteResponse({
        ok: false,
        status: 409,
        json: () =>
          Promise.resolve({
            error:
              'Cannot delete content that has already been scheduled or delivered to learners. Unpublish it instead.',
          }),
      });
      renderWithProviders(<Course />, { appContext: { ...baseAppContext, courseEnabled: true } });

      const rowMenuButtons = await screen.findAllByRole('button', { name: /^More actions: Welcome Lesson/ });
      await user.click(rowMenuButtons[0]);
      await user.click(screen.getByRole('menuitem', { name: 'Delete' }));
      await screen.findByText('Are you sure you want to delete the content: Welcome Lesson?');
      const dialog = screen.getByRole('dialog');
      await user.click(within(dialog).getByRole('button', { name: 'Delete' }));

      expect(await screen.findByRole('alert')).toHaveTextContent(
        'Cannot delete content that has already been scheduled or delivered to learners. Unpublish it instead.'
      );
    });

    it('falls back to a generic message for an unexpected delete failure', async () => {
      const user = userEvent.setup();
      mockFetchWithDeleteResponse({ ok: false, status: 500, json: () => Promise.resolve({}) });
      renderWithProviders(<Course />, { appContext: { ...baseAppContext, courseEnabled: true } });

      const rowMenuButtons = await screen.findAllByRole('button', { name: /^More actions: Welcome Lesson/ });
      await user.click(rowMenuButtons[0]);
      await user.click(screen.getByRole('menuitem', { name: 'Delete' }));
      await screen.findByText('Are you sure you want to delete the content: Welcome Lesson?');
      const dialog = screen.getByRole('dialog');
      await user.click(within(dialog).getByRole('button', { name: 'Delete' }));

      expect(await screen.findByRole('alert')).toHaveTextContent(localeMessages.content_delete_failed);
    });
  });

  describe('disabling the course when no published content is left', () => {
    const mockContents = (contents) => {
      global.fetch.mockImplementation((url) => {
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: contents, tracks: [], transitions: [] }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
    };

    it('shows the course as disabled, without an enable link, once the last published content is unpublished', async () => {
      const user = userEvent.setup();
      mockContents([
        { id: 1, title: 'Only lesson', type: 'lesson', waiting_period: null, is_published: true, track_id: null },
      ]);
      renderWithProviders(<Course />, { appContext: { ...baseAppContext, courseEnabled: true, courseHasPublishedContent: true } });

      const [publishSwitch] = await screen.findAllByRole('switch', { name: 'Published: Only lesson' });
      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
      await user.click(publishSwitch);

      expect(await screen.findByRole('alert')).toHaveTextContent(
        'This course is disabled. Add a lesson and publish it first.'
      );
      expect(screen.queryByRole('button', { name: 'enable it' })).not.toBeInTheDocument();
    });

    it('does not count content published only inside a track', async () => {
      mockContents([
        { id: 1, title: 'Track lesson', type: 'lesson', waiting_period: null, is_published: true, track_id: 3 },
      ]);
      renderWithProviders(<Course />, { appContext: { ...baseAppContext, courseEnabled: true, courseHasPublishedContent: true } });

      expect(await screen.findByRole('alert')).toHaveTextContent('This course is disabled.');
    });
  });

  describe('keeping the loaded course structure current', () => {
    it('reloads the content once a reorder is saved, so the map sees the new order', async () => {
      const contents = [
        { id: 1, title: 'First lesson', type: 'lesson', waiting_period: null, is_published: true, track_id: null },
        { id: 2, title: 'Second lesson', type: 'lesson', waiting_period: null, is_published: true, track_id: null },
      ];
      global.fetch.mockImplementation((url) => {
        if (url.includes('/contents/reorder/')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ message: 'ok' }) });
        }
        if (url.includes('/contents')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ course_contents: contents, tracks: [], transitions: [] }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      const contentLoads = () => global.fetch.mock.calls.filter(
        ([url, options]) => url.includes('/contents') && !url.includes('/reorder/') && (options?.method ?? 'GET') === 'GET',
      ).length;

      renderWithProviders(<Course />, { appContext: { ...baseAppContext, courseEnabled: true } });
      await screen.findByText('Second lesson');
      const loadsBefore = contentLoads();

      fireEvent.mouseDown(screen.getAllByTestId('DragIndicatorIcon')[0]);
      fireEvent.mouseOver(screen.getByText('Second lesson').closest('tr'));
      fireEvent.pointerUp(window);

      await waitFor(() => expect(global.fetch.mock.calls.some(([url]) => url.includes('/contents/reorder/'))).toBe(true));
      await waitFor(() => expect(contentLoads()).toBeGreaterThan(loadsBefore));
    });
  });
});
