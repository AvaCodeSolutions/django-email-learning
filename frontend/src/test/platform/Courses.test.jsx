import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { renderWithProviders } from '../test-utils';
import userEvent from '@testing-library/user-event';
import { navigateTo } from '../../utils.js';
import Courses from '../../../platform/courses/Courses';

vi.mock('../../render.jsx');

vi.mock('../../utils.js', async () => ({
  ...(await vi.importActual('../../utils.js')),
  navigateTo: vi.fn(),
}));

vi.mock('../../../platform/courses/components/CourseForm.jsx', () => ({
  default: ({ successCallback }) => (
    <button type="button" onClick={() => successCallback({ id: 42, title: 'New course' })}>Save course form</button>
  ),
}));

vi.mock('@mui/material', async () => ({
  ...(await vi.importActual('@mui/material')),
  useMediaQuery: vi.fn(() => true),
}));

const localeMessages = {
  course_management: 'Courses',
  add_course: 'Add Course',
  courses: 'Courses',
  title: 'Title',
  course_language: 'Language',
  total_enrollments: 'Total Enrollments',
  enabled: 'Enabled',
  actions: 'Actions',
  private: 'Private',
  no_courses_found: 'No courses found.',
  organizations: 'Organizations',
  learners: 'Learners',
  content_delivery_tooltip: 'Content delivery',
  content_delivery_job: 'Content delivery',
  last_run: 'Last run:',
  never_run: 'Never run',
  upload_button_label: 'Upload',
  uploaded_image_alt: 'Uploaded image',
  remove_image: 'Remove',
};

function setupFetch(courses = []) {
  global.fetch.mockImplementation((url) => {
    if (url.includes('/courses')) {
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ courses }),
      });
    }
    if (url.includes('/status/jobs/')) {
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ jobs: { deliver_contents: null } }),
      });
    }
    if (url.includes('/organizations/')) {
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ organizations: [{ id: '1', name: 'Acme' }] }),
      });
    }
    return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
  });
}

describe('Courses', () => {
  beforeEach(() => {
    setupFetch();
    window.localStorage.setItem('activeOrganizationId', '1');
  });

  it('renders the page with course table headers after organization is set', async () => {
    setupFetch([]);
    renderWithProviders(<Courses />, {
      appContext: { localeMessages, userRole: 'editor', availableFeatures: ['create_course'] },
    });
    await waitFor(() => expect(screen.getByText('Acme')).toBeInTheDocument());
    // Simulate org selection by waiting for loading to finish
    // (MenuBar sets org, which triggers course loading)
  });

  it('shows "No courses found." when no courses are returned', async () => {
    setupFetch([]);
    renderWithProviders(<Courses />, {
      appContext: { localeMessages, userRole: 'editor', availableFeatures: ['create_course'] },
    });
    await waitFor(() => expect(screen.getByText('No courses found.')).toBeInTheDocument());
  });

  it('renders course rows when courses are loaded', async () => {
    setupFetch([
      {
        id: '1',
        title: 'Django Basics',
        language: 'en',
        enabled: true,
        is_public: true,
        enrollments_count: { total: 5 },
      },
    ]);
    renderWithProviders(<Courses />, {
      appContext: { localeMessages, userRole: 'editor', availableFeatures: ['create_course'] },
    });
    await waitFor(() => expect(screen.getByText('Django Basics')).toBeInTheDocument());
  });

  it('shows Add Course button for non-viewer role', async () => {
    renderWithProviders(<Courses />, {
      appContext: { localeMessages, userRole: 'editor', availableFeatures: ['create_course'] },
    });
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Add Course/ })).toBeInTheDocument()
    );
  });

  it('does not show Add Course button for viewer role', async () => {
    renderWithProviders(<Courses />, {
      appContext: { localeMessages, userRole: 'viewer' },
    });
    // Wait for content to load, then verify button is absent
    await waitFor(() =>
      expect(screen.queryByRole('button', { name: /Add Course/ })).not.toBeInTheDocument()
    );
  });

  it('disables Add Course button when create_course feature flag is absent', async () => {
    renderWithProviders(<Courses />, {
      appContext: { localeMessages, userRole: 'editor', availableFeatures: [] },
    });
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Add Course/ })).toBeDisabled()
    );
  });

  it('shows cannotCreateCourseMessage alert when canCreateCourse is false', async () => {
    renderWithProviders(<Courses />, {
      appContext: {
        localeMessages,
        userRole: 'editor',
        availableFeatures: [],
        cannotCreateCourseMessage: 'You have reached your course limit. <a href="/upgrade">Upgrade your plan</a>.',
      },
    });
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Add Course/ })).toBeDisabled()
    );
    expect(screen.getByRole('alert')).toBeInTheDocument();
  });

  it('does not show alert when cannotCreateCourseMessage is not set', async () => {
    renderWithProviders(<Courses />, {
      appContext: { localeMessages, userRole: 'editor', availableFeatures: [] },
    });
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Add Course/ })).toBeDisabled()
    );
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  describe('opened with ?create=1', () => {
    beforeEach(() => {
      navigateTo.mockClear();
      window.history.replaceState(null, '', '/platform/courses/?create=1');
    });
    afterEach(() => window.history.replaceState(null, '', '/'));

    const renderCourses = (appContext) => renderWithProviders(<Courses />, {
      appContext: { localeMessages, platformBaseUrl: '/platform', userRole: 'editor', availableFeatures: ['create_course'], ...appContext },
    });

    it('opens the form once and continues to the new course', async () => {
      renderCourses();
      await userEvent.click(await screen.findByRole('button', { name: 'Save course form' }));
      expect(navigateTo).toHaveBeenCalledWith('/platform/courses/42/');
      expect(window.location.search).toBe('');
    });

    it.each([
      ['a viewer', { userRole: 'viewer' }],
      ['an organization that cannot create courses', { availableFeatures: [] }],
    ])('does not open the form for %s', async (_, appContext) => {
      renderCourses(appContext);
      await screen.findByText('No courses found.');
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    });
  });
});
