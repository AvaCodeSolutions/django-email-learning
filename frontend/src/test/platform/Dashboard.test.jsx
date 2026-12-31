import { describe, it, expect, beforeEach } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { renderWithProviders } from '../test-utils';
import Dashboard from '../../../platform/dashboard/Dashboard';

vi.mock('../../render.jsx');

vi.mock('@mui/material', async () => ({
  ...(await vi.importActual('@mui/material')),
  useMediaQuery: vi.fn(() => true),
}));

const localeMessages = {
  dashboard: 'Dashboard',
  welcome_back: 'Welcome back',
  welcome_back_name: 'Welcome back, NAME',
  dashboard_subtitle: "Here's what's happening at ORGANIZATION_NAME.",
  setup_checklist_title: 'Finish setting up your organization',
  setup_progress: 'DONE of TOTAL done',
  setup_course_title: 'Create your first course',
  welcome_new_name: "Welcome, NAME. Let's send your first lesson.",
  welcome_new: "Welcome. Let's send your first lesson.",
  welcome_new_description: 'Start with a title and a short description.',
  welcome_new_cta: 'Create your first course now',
  welcome_new_steps_title: 'Four steps to your first learner',
  welcome_new_setup_title: "When you're ready",
  lesson_preview_recipient: 'to your learner, day 1',
  lesson_preview_title: 'Lesson 1: your title here',
  lesson_preview_body: 'What you write arrives as an email.',
  task_review_cta: 'Review now',
  task_unconfirmed_cta: 'See learners',
  task_ready_course_cta: 'Go to course',
  courses_title: 'Your courses',
  courses_view_all: 'All courses',
  course_enabled: 'Enabled',
  course_disabled: 'Disabled',
  course_finished: 'FINISHED of TOTAL learners finished',
  course_no_learners: 'No learners yet',
  course_next_content: 'Publish the first lesson',
  course_next_open: 'Enable the course',
  course_next_enrollment: 'Enroll the first learner',
  course_open_cta: 'Open course',
  stat_new_learners: 'COUNT new this week',
  launch_checklist_title: 'Get your first learner',
  setup_course_description: 'Start with a title and a short description.',
  setup_content_title: 'Publish your first lesson',
  setup_content_description: 'Write a lesson in your course, then switch it to published.',
  setup_content_cta: 'Add a lesson',
  setup_open_title: 'Enable your course',
  setup_open_description: 'Learners can only enroll once the course is enabled.',
  setup_open_cta: 'Go to course',
  setup_enrollment_title: 'Enroll your first learner',
  setup_enrollment_description: 'Try it with your own email address first.',
  setup_enrollment_cta: 'Go to course',
  setup_course_cta: 'Create course',
  setup_team_title: 'Invite your team',
  setup_team_description: 'Add instructors or co-admins to help manage courses and learners.',
  setup_team_cta: 'Invite people',
  setup_profile_title: 'Complete your organization profile',
  setup_profile_description: 'Add a logo and social links so learners recognize you.',
  setup_profile_cta: 'Edit profile',
  organization_profile_public_notice: 'Your organization profile page is public.',
  organization_profile_public_link_label: 'View public page',
  setup_newsletter_title: 'Set up your newsletter',
  setup_newsletter_description: 'Send progress updates and announcements to enrolled learners.',
  setup_newsletter_cta: 'Set up',
  overview_title: 'Overview',
  stat_active_courses: 'Active courses',
  stat_enrolled_learners: 'Enrolled learners',
  stat_newsletter_subscribers: 'Newsletter subscribers',
  stat_content_delivery_health: 'Content delivery health',
  content_delivery_healthy: 'Steady',
  content_delivery_warning: 'Needs attention',
  content_delivery_critical: 'Not running',
  quick_actions_title: 'Quick actions',
  action_add_course_title: 'Add a course',
  action_add_course_description: 'Start a new course from scratch or duplicate an existing one.',
  action_add_course_cta: 'Create course',
  action_write_newsletter_title: 'Write a newsletter',
  action_write_newsletter_description: 'Draft an update to send to your subscribed learners.',
  action_write_newsletter_cta: 'Open newsletter',
  action_view_analytics_title: 'View analytics',
  action_view_analytics_description: 'See enrollment and engagement trends across your courses.',
  action_view_analytics_cta: 'Open analytics',
};

const admin = { userRole: 'admin', isOrganizationAdmin: true };
const launched = { hasCourse: true, hasPublishedContent: true, hasOpenCourse: true, hasEnrollment: true };

function setupFetch(jobHealth = 'healthy') {
  global.fetch.mockImplementation((url) => {
    if (url.includes('/status/jobs/')) {
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ jobs: { deliver_contents: { job_health_status: jobHealth } } }),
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

describe('Dashboard', () => {
  beforeEach(() => {
    setupFetch();
  });

  it('greets the user by name when a display name is available', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: { localeMessages, greetingName: 'Priya', availableFeatures: [] },
    });
    await waitFor(() => expect(screen.getByText('Welcome back, Priya')).toBeInTheDocument());
  });

  it('falls back to a generic greeting when no display name is available', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: { localeMessages, greetingName: null, availableFeatures: [] },
    });
    await waitFor(() => expect(screen.getByText('Welcome back')).toBeInTheDocument());
  });

  it('shows the setup checklist with incomplete items and hides the newsletter step when the feature is off', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: [],
        dashboardSetup: { hasCourse: true, nextCourseId: 7, hasTeam: false, profileComplete: false, newsletterConfigured: false },
      },
    });
    await waitFor(() => expect(screen.getByText('0 of 2 done')).toBeInTheDocument());
    expect(screen.getByText('Create your first course')).toBeInTheDocument();
    expect(screen.queryByText('Set up your newsletter')).not.toBeInTheDocument();
  });

  it('includes the newsletter step in the checklist when the org can create a newsletter', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: ['newsletters', 'create_newsletter'],
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: true, newsletterConfigured: false },
      },
    });
    await waitFor(() => expect(screen.getByText('2 of 3 done')).toBeInTheDocument());
    expect(screen.getByText('Set up your newsletter')).toBeInTheDocument();
  });

  it('hides the newsletter step and quick action when newsletters are viewable but the org cannot create one', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: ['newsletters'],
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: true, newsletterConfigured: false },
        dashboardStats: { activeCourses: 1, enrolledLearners: 1, newsletterSubscribers: 4 },
      },
    });
    await waitFor(() => expect(screen.getByText('Add a course')).toBeInTheDocument());
    expect(screen.queryByText('Set up your newsletter')).not.toBeInTheDocument();
    expect(screen.queryByText('Write a newsletter')).not.toBeInTheDocument();
    // Viewing existing subscriber counts is a separate concern from being able to create a newsletter.
    expect(screen.getByText('Newsletter subscribers')).toBeInTheDocument();
  });

  it('shows a public profile notice with a link when the organization is public', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: [],
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: false, newsletterConfigured: false },
        organizationIsPublic: true,
        organizationPublicUrl: 'https://example.com/public/organization/1/',
      },
    });
    await waitFor(() => expect(screen.getByText('Your organization profile page is public.')).toBeInTheDocument());
    const link = screen.getByRole('link', { name: /view public page/i });
    expect(link).toHaveAttribute('href', 'https://example.com/public/organization/1/');
  });

  it('hides the checklist entirely once every applicable step is done', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: ['newsletters', 'create_newsletter'],
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: true, newsletterConfigured: true },
        dashboardStats: { activeCourses: 1, enrolledLearners: 1, newsletterSubscribers: 1 },
      },
    });
    await waitFor(() => expect(screen.getByText('Add a course')).toBeInTheDocument());
    expect(screen.queryByText('Finish setting up your organization')).not.toBeInTheDocument();
  });

  it('hides the overview section entirely when there are no active courses or subscribers', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: ['newsletters'],
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: true, newsletterConfigured: true },
        dashboardStats: { activeCourses: 0, enrolledLearners: 0, newsletterSubscribers: 0 },
      },
    });
    await waitFor(() => expect(screen.getByText('Add a course')).toBeInTheDocument());
    expect(screen.queryByText('Overview')).not.toBeInTheDocument();
    expect(screen.queryByText('Active courses')).not.toBeInTheDocument();
  });

  it('shows course and learner stats once there are active courses, including content delivery health', async () => {
    setupFetch('warning');
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: [],
        isPlatformAdmin: true,
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: true, newsletterConfigured: false },
        dashboardStats: { activeCourses: 3, enrolledLearners: 11, newsletterSubscribers: 0 },
      },
    });
    await waitFor(() => expect(screen.getByText('3')).toBeInTheDocument());
    expect(screen.getByText('11')).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText('Needs attention')).toBeInTheDocument());
    expect(screen.queryByText('Newsletter subscribers')).not.toBeInTheDocument();
  });

  it('does not request or show content delivery health for non-platform-admins', async () => {
    setupFetch('warning');
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: [],
        isPlatformAdmin: false,
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: true, newsletterConfigured: false },
        dashboardStats: { activeCourses: 3, enrolledLearners: 11, newsletterSubscribers: 0 },
      },
    });
    await waitFor(() => expect(screen.getByText('3')).toBeInTheDocument());
    expect(screen.queryByText('Needs attention')).not.toBeInTheDocument();
    expect(screen.queryByText('Content delivery')).not.toBeInTheDocument();
    expect(global.fetch.mock.calls.some(([url]) => String(url).includes('/status/jobs/'))).toBe(false);
  });

  it('hides the newsletter subscriber stat and quick action when the feature is disabled', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: [],
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: true, newsletterConfigured: false },
        dashboardStats: { activeCourses: 2, enrolledLearners: 5, newsletterSubscribers: 9 },
      },
    });
    await waitFor(() => expect(screen.getByText('Add a course')).toBeInTheDocument());
    expect(screen.queryByText('Write a newsletter')).not.toBeInTheDocument();
    expect(screen.queryByText('Newsletter subscribers')).not.toBeInTheDocument();
  });

  it('shows the newsletter subscriber stat and quick action when the org can create a newsletter', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: ['newsletters', 'create_newsletter'],
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: true, newsletterConfigured: true },
        dashboardStats: { activeCourses: 2, enrolledLearners: 5, newsletterSubscribers: 9 },
      },
    });
    await waitFor(() => expect(screen.getByText('Write a newsletter')).toBeInTheDocument());
    expect(screen.getByText('Newsletter subscribers')).toBeInTheDocument();
    expect(screen.getByText('9')).toBeInTheDocument();
  });

  it('omits a section entirely when dashboardSections leaves it out', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: [],
        dashboardSections: ['overview', 'quick_actions'],
        dashboardSetup: { hasCourse: false, hasTeam: false, profileComplete: false, newsletterConfigured: false },
        dashboardStats: { activeCourses: 3, enrolledLearners: 8, newsletterSubscribers: 0 },
      },
    });
    // Setup checklist would normally show (nothing is done yet), but it's not in dashboardSections.
    await waitFor(() => expect(screen.getByText('Active courses')).toBeInTheDocument());
    expect(screen.queryByText('Finish setting up your organization')).not.toBeInTheDocument();
  });

  it('renders sections in the order given by dashboardSections', async () => {
    const { container } = renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: [],
        dashboardSections: ['quick_actions', 'overview'],
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: true, newsletterConfigured: false },
        dashboardStats: { activeCourses: 1, enrolledLearners: 2, newsletterSubscribers: 0 },
      },
    });
    await waitFor(() => expect(screen.getByText('Active courses')).toBeInTheDocument());
    const html = container.innerHTML;
    expect(html.indexOf('Quick actions')).toBeLessThan(html.indexOf('Overview'));
  });

  it('renders a named custom component at its configured position', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: [],
        dashboardSections: ['setup_progress', 'custom_component:promo', 'quick_actions'],
        dashboardCustomComponents: {
          promo: { componentTag: '<div data-testid="promo-banner">Upgrade your plan</div>' },
        },
        dashboardSetup: { hasCourse: false, hasTeam: false, profileComplete: false, newsletterConfigured: false },
      },
    });
    await waitFor(() => expect(screen.getByTestId('promo-banner')).toBeInTheDocument());
    expect(screen.getByText('Upgrade your plan')).toBeInTheDocument();
  });

  it('renders multiple named custom components independently', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: [],
        dashboardSections: ['custom_component:top', 'quick_actions', 'custom_component:bottom'],
        dashboardCustomComponents: {
          top: { componentTag: '<div data-testid="top-banner">Top banner</div>' },
          bottom: { componentTag: '<div data-testid="bottom-banner">Bottom banner</div>' },
        },
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: true, newsletterConfigured: false },
      },
    });
    await waitFor(() => expect(screen.getByTestId('top-banner')).toBeInTheDocument());
    expect(screen.getByTestId('bottom-banner')).toBeInTheDocument();
  });

  it('renders nothing for a custom component slot with no matching configuration', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages,
        ...admin,
        availableFeatures: [],
        dashboardSections: ['custom_component:unknown', 'quick_actions'],
        dashboardCustomComponents: {},
        dashboardSetup: { ...launched, hasTeam: true, profileComplete: true, newsletterConfigured: false },
      },
    });
    await waitFor(() => expect(screen.getByText('Add a course')).toBeInTheDocument());
  });

  describe('steps to the first learner', () => {
    const renderSteps = (dashboardSetup, role = admin) => renderWithProviders(<Dashboard />, {
      appContext: { localeMessages, availableFeatures: [], platformBaseUrl: '/platform', dashboardSetup, ...role },
    });

    it.each([
      ['Add a lesson', { hasCourse: true, nextCourseId: 7 }, '/platform/courses/7/'],
      ['Go to course', { hasCourse: true, hasPublishedContent: true, nextCourseId: 7 }, '/platform/courses/7/'],
      ['Go to course', { ...launched, hasEnrollment: false, nextCourseId: 7 }, '/platform/courses/7/'],
    ])('offers "%s" as the only button of the unfinished steps', async (cta, setup, href) => {
      renderSteps(setup);
      expect(await screen.findByText('Get your first learner')).toBeInTheDocument();
      const buttons = ['Create course', 'Add a lesson', 'Go to course'].flatMap((name) => screen.queryAllByRole('link', { name }));
      expect(buttons).toHaveLength(1);
      expect(buttons[0]).toHaveTextContent(cta);
      expect(buttons[0]).toHaveAttribute('href', href);
    });

    it('does not count an empty course as ready for learners', async () => {
      renderSteps({ hasCourse: true, nextCourseId: 7 });
      expect(await screen.findByText('1 of 4 done')).toBeInTheDocument();
    });

    it('disappears once there is a learner', async () => {
      renderSteps(launched);
      expect(await screen.findByText('Finish setting up your organization')).toBeInTheDocument();
      expect(screen.queryByText('Get your first learner')).not.toBeInTheDocument();
    });

    it('leaves organization setup out for roles that cannot open the organization page', async () => {
      renderWithProviders(<Dashboard />, {
        appContext: {
          localeMessages,
          userRole: 'editor',
          isOrganizationAdmin: false,
          availableFeatures: ['newsletters', 'create_newsletter'],
          dashboardSetup: { hasCourse: true, nextCourseId: 7 },
        },
      });
      expect(await screen.findByText('Get your first learner')).toBeInTheDocument();
      expect(screen.queryByText('Finish setting up your organization')).not.toBeInTheDocument();
      expect(screen.queryByText('Write a newsletter')).not.toBeInTheDocument();
    });

    it('offers a viewer only what they can do', async () => {
      renderSteps({ hasCourse: false }, { userRole: 'viewer', isOrganizationAdmin: false });
      expect(await screen.findByText('View analytics')).toBeInTheDocument();
      expect(screen.queryByText('Get your first learner')).not.toBeInTheDocument();
      expect(screen.queryByText('Finish setting up your organization')).not.toBeInTheDocument();
      expect(screen.queryByText('Add a course')).not.toBeInTheDocument();
    });
  });

  describe('without a course', () => {
    const renderWelcome = (overrides) => renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages, availableFeatures: [], platformBaseUrl: '/platform', greetingName: 'Sam', activeOrganizationName: 'Fresh Org',
        dashboardSetup: { hasCourse: false }, ...admin, ...overrides,
      },
    });

    it('welcomes with one action, in place of the greeting, checklists and quick actions', async () => {
      renderWelcome();
      expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent("Welcome, Sam. Let's send your first lesson.");
      expect(screen.getByRole('link', { name: 'Create your first course now' })).toHaveAttribute('href', '/platform/courses/?create=1');
      expect(screen.getByRole('link', { name: 'Invite your team' })).toBeInTheDocument();
      expect(screen.queryByText('Quick actions')).not.toBeInTheDocument();
      expect(screen.queryByText('Finish setting up your organization')).not.toBeInTheDocument();
    });

    it('leaves out organization setup for an editor', async () => {
      renderWelcome({ userRole: 'editor', isOrganizationAdmin: false });
      expect(await screen.findByText('Four steps to your first learner')).toBeInTheDocument();
      expect(screen.queryByText("When you're ready")).not.toBeInTheDocument();
    });

    it('keeps the greeting and quick actions when setup_progress is not configured', async () => {
      renderWelcome({ dashboardSections: ['quick_actions'] });
      expect(await screen.findByText('Welcome back, Sam')).toBeInTheDocument();
      expect(screen.getByText('Add a course')).toBeInTheDocument();
    });
  });

  it('lists what needs attention, each linking to where it is handled', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages, availableFeatures: [], platformBaseUrl: '/platform', dashboardSetup: launched, ...admin,
        dashboardTasksHeading: '3 things need you',
        dashboardTasks: [
          { kind: 'review', courseId: 4, title: '2 assignments', description: 'Basics' },
          { kind: 'unconfirmed', title: '5 learners', description: 'No lessons yet' },
          { kind: 'ready_course', courseId: 9, title: 'Advanced is ready', description: 'Not enabled' },
        ],
      },
    });
    expect(await screen.findByText('3 things need you')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Review now' })).toHaveAttribute('href', '/platform/courses/4/?tab=submitted_assignments');
    expect(screen.getByRole('link', { name: 'See learners' })).toHaveAttribute('href', '/platform/learners/?status=unverified');
    expect(screen.getByRole('link', { name: 'Go to course' })).toHaveAttribute('href', '/platform/courses/9/');
  });

  it('shows learner progress for running courses and links the rest to their next step', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages, availableFeatures: [], platformBaseUrl: '/platform', dashboardSetup: launched, ...admin,
        dashboardCourses: [
          { id: 1, title: 'Basics', enabled: true, learners: 12, finished: 3, nextStep: null },
          { id: 2, title: 'Meetings', enabled: false, learners: 0, finished: 0, nextStep: 'open' },
        ],
      },
    });
    expect(await screen.findByText('3 of 12 learners finished')).toBeInTheDocument();
    expect(screen.getByText('No learners yet')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open course' })).toHaveAttribute('href', '/platform/courses/1/');
    expect(screen.getByRole('link', { name: 'Enable the course' })).toHaveAttribute('href', '/platform/courses/2/');
  });

  it('does not ask a viewer to take the next step of a course', async () => {
    renderWithProviders(<Dashboard />, {
      appContext: {
        localeMessages, availableFeatures: [], platformBaseUrl: '/platform', dashboardSetup: launched, userRole: 'viewer',
        dashboardCourses: [{ id: 2, title: 'Meetings', enabled: false, learners: 0, finished: 0, nextStep: 'open' }],
      },
    });
    expect(await screen.findByRole('link', { name: 'Open course' })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Enable the course' })).not.toBeInTheDocument();
  });
});
