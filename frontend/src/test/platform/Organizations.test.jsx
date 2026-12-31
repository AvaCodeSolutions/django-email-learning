import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '../test-utils';
import Organizations from '../../../platform/organizations/Organizations';

vi.mock('../../render.jsx');

vi.mock('@mui/material', async () => ({
  ...(await vi.importActual('@mui/material')),
  useMediaQuery: vi.fn(() => true),
}));

const localeMessages = {
  organizations: 'Organizations',
  add_organization: 'Add Organization',
  search_organizations: 'Search organizations...',
  name: 'Name',
  actions: 'Actions',
  private: 'Private',
  all_statuses: 'All statuses',
  organization_status: 'Status',
  organization_status_inactive: 'Inactive',
  organization_status_active: 'Active',
  confirm_deletion: 'Confirm Deletion',
  are_you_sure_delete_org: 'Are you sure you want to delete ORGANIZATION_NAME?',
  cancel: 'Cancel',
  delete: 'Delete',
  course_management: 'Courses',
  learners: 'Learners',
  content_delivery_tooltip: 'Content delivery',
  content_delivery_job: 'Content delivery',
  last_run: 'Last run:',
  never_run: 'Never run',
  upload_button_label: 'Upload',
  uploaded_image_alt: 'Uploaded image',
  remove_image: 'Remove',
};

function setupFetch(organizations = [], { totalPages = 1 } = {}) {
  global.fetch.mockImplementation((url) => {
    if (url.includes('/status/jobs/')) {
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ jobs: { deliver_contents: null } }),
      });
    }
    if (url.includes('/organizations/')) {
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({
          organizations,
          page: Number(new URL(url, 'http://localhost').searchParams.get('page')),
          total_pages: totalPages,
        }),
      });
    }
    return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
  });
}

const organizationRequests = () =>
  global.fetch.mock.calls
    .map(([url]) => new URL(url, 'http://localhost'))
    .filter((url) => url.pathname.endsWith('/organizations/'))
    .map((url) => Object.fromEntries(url.searchParams));

describe('Organizations', () => {
  beforeEach(() => {
    setupFetch();
  });

  it('shows Add Organization button for platform admin', async () => {
    renderWithProviders(<Organizations />, {
      appContext: { localeMessages, isPlatformAdmin: true },
    });
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Add Organization/ })).toBeInTheDocument()
    );
  });

  it('does not show Add Organization button for non-admin', async () => {
    renderWithProviders(<Organizations />, {
      appContext: { localeMessages, isPlatformAdmin: false },
    });
    await waitFor(() =>
      expect(
        screen.queryByRole('button', { name: /Add Organization/ })
      ).not.toBeInTheDocument()
    );
  });

  it('renders organization rows after fetch', async () => {
    setupFetch([{ id: '1', name: 'Acme Corp', is_public: true, public_url: 'https://acme.com' }]);
    renderWithProviders(<Organizations />, {
      appContext: { localeMessages, isPlatformAdmin: true },
    });
    await waitFor(() => expect(screen.getByText('Acme Corp')).toBeInTheDocument());
  });

  it('shows the delete confirmation dialog when delete is clicked', async () => {
    setupFetch([{ id: '1', name: 'Acme Corp', is_public: false }]);
    const user = userEvent.setup();
    renderWithProviders(<Organizations />, {
      appContext: { localeMessages, isPlatformAdmin: true },
    });
    await waitFor(() => expect(screen.getByText('Acme Corp')).toBeInTheDocument());
    // All icon buttons in the table: public, edit, delete
    const buttons = screen.getAllByRole('button');
    const deleteButton = buttons[buttons.length - 1]; // delete is last
    await user.click(deleteButton);
    await waitFor(() =>
      expect(screen.getByText('Confirm Deletion')).toBeInTheDocument()
    );
  });

  it('searches from the first page once typing pauses', async () => {
    setupFetch([{ id: '1', name: 'Acme Corp', is_public: false }], { totalPages: 3 });
    const user = userEvent.setup();
    renderWithProviders(<Organizations />, { appContext: { localeMessages } });
    await user.click(await screen.findByRole('button', { name: 'Go to page 2' }));
    await waitFor(() => expect(organizationRequests().at(-1)).toEqual({ page: '2', page_size: '20' }));
    const requestsBeforeSearch = organizationRequests().length;

    await user.type(screen.getByRole('searchbox', { name: 'Search organizations...' }), 'cme');

    await waitFor(() =>
      expect(organizationRequests().at(-1)).toEqual({ page: '1', page_size: '20', search: 'cme' })
    );
    expect(organizationRequests()).toHaveLength(requestsBeforeSearch + 1);
  });

  it('filters by status from the first page and keeps the filter while searching', async () => {
    setupFetch([{ id: '1', name: 'Acme Corp', is_public: true, status: 'active' }], { totalPages: 3 });
    const user = userEvent.setup();
    renderWithProviders(<Organizations />, { appContext: { localeMessages } });
    await user.click(await screen.findByRole('button', { name: 'Go to page 2' }));

    await user.click(screen.getByRole('combobox', { name: /Status|All statuses/ }));
    await user.click(await screen.findByRole('option', { name: 'Inactive' }));
    await waitFor(() =>
      expect(organizationRequests().at(-1)).toEqual({ page: '1', page_size: '20', status: 'inactive' })
    );

    await user.type(screen.getByRole('searchbox', { name: 'Search organizations...' }), 'cme');
    await waitFor(() =>
      expect(organizationRequests().at(-1)).toEqual({ page: '1', page_size: '20', status: 'inactive', search: 'cme' })
    );
  });

  it('marks only inactive organizations and disables their public page button', async () => {
    setupFetch([
      { id: '1', name: 'Live Org', is_public: true, status: 'active' },
      { id: '2', name: 'Paused Org', is_public: true, status: 'inactive' },
    ]);
    renderWithProviders(<Organizations />, { appContext: { localeMessages } });
    const inactiveRow = (await screen.findByText('Paused Org')).closest('tr');
    const liveRow = screen.getByText('Live Org').closest('tr');

    expect(within(inactiveRow).getByText('Inactive')).toBeInTheDocument();
    expect(within(inactiveRow).getByRole('button')).toBeDisabled();
    expect(within(liveRow).queryByText('Inactive')).not.toBeInTheDocument();
    expect(within(liveRow).getByRole('button')).toBeEnabled();
  });

  it.each([
    ['only platform admins', { isOrganizationAdmin: true }, 1],
    ['platform admins', { isOrganizationAdmin: true, canChangeOrganizationStatus: true }, 2],
  ])('lets %s edit an inactive organization', async (_, roles, buttonCount) => {
    setupFetch([{ id: '2', name: 'Paused Org', is_public: true, status: 'inactive' }]);
    renderWithProviders(<Organizations />, { appContext: { localeMessages, ...roles } });
    const row = (await screen.findByText('Paused Org')).closest('tr');
    expect(within(row).getAllByRole('button')).toHaveLength(buttonCount);
  });

  it('hides pagination when there is a single page', async () => {
    setupFetch([{ id: '1', name: 'Acme Corp', is_public: false }]);
    renderWithProviders(<Organizations />, { appContext: { localeMessages } });
    await screen.findByText('Acme Corp');
    expect(screen.queryByRole('navigation', { name: /pagination/i })).not.toBeInTheDocument();
  });
});
