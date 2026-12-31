import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '../test-utils';
import OrganizationForm from '../../../platform/organizations/components/OrganizationForm';

vi.mock('../../render.jsx');

const localeMessages = {
  name: 'Name',
  description: 'Description',
  organization_is_public: 'Public organization',
  organization_is_public_helper_text: 'When enabled, this organization is publicly visible.',
  organization_status: 'Status',
  organization_status_inactive: 'Inactive',
  organization_status_active: 'Active',
  cancel: 'Cancel',
  create: 'Create',
  update: 'Update',
  name_required: 'Name is required.',
  name_max_length_helper_text: 'Name must be 60 characters or fewer.',
  description_required: 'Description is required.',
  description_max_length_helper_text: 'Description must be 1000 characters or fewer.',
  description_char_limit_helper_text: 'COUNT/1000 characters used.',
  error_try_again: 'An error occurred. Please try again.',
  logo_upload_failed: 'Logo upload failed.',
  upload_button_label: 'Upload',
  uploaded_image_alt: 'Uploaded image',
  remove_image: 'Remove',
  website: 'Website',
  linkedin_page: 'LinkedIn page',
  youtube_channel: 'YouTube channel',
  facebook_page: 'Facebook page',
  instagram: 'Instagram',
  tiktok: 'TikTok',
  twitter_x: 'X (Twitter)',
  whatsapp_channel: 'WhatsApp channel',
  telegram_channel: 'Telegram channel',
  substack: 'Substack',
  invalid_url_helper_text: 'Enter a valid URL starting with http:// or https://',
  social_links: 'Social links',
  add_social_link: 'Add link',
  social_link_platform: 'Platform',
  social_link_url: 'URL',
  remove_social_link: 'Remove link',
};

const createProps = {
  successCallback: vi.fn(),
  failureCallback: vi.fn(),
  cancelCallback: vi.fn(),
  createMode: true,
};

describe('OrganizationForm', () => {
  beforeEach(() => {
    createProps.successCallback.mockClear();
    createProps.failureCallback.mockClear();
    createProps.cancelCallback.mockClear();
  });

  it('renders name and description fields', () => {
    renderWithProviders(<OrganizationForm {...createProps} />, {
      appContext: { localeMessages },
    });
    expect(screen.getByLabelText(/Name/)).toBeInTheDocument();
    expect(screen.getByLabelText(/Description/)).toBeInTheDocument();
  });

  it('shows Create button in create mode', () => {
    renderWithProviders(<OrganizationForm {...createProps} />, {
      appContext: { localeMessages },
    });
    expect(screen.getByRole('button', { name: 'Create' })).toBeInTheDocument();
  });

  it('shows Update button in edit mode', () => {
    renderWithProviders(
      <OrganizationForm {...createProps} createMode={false} organizationId="1" />,
      { appContext: { localeMessages } }
    );
    expect(screen.getByRole('button', { name: 'Update' })).toBeInTheDocument();
  });

  it('shows validation errors when name and description are empty', async () => {
    const user = userEvent.setup();
    renderWithProviders(<OrganizationForm {...createProps} />, {
      appContext: { localeMessages },
    });
    await user.click(screen.getByRole('button', { name: 'Create' }));
    await waitFor(() => {
      expect(screen.getByText('Name is required.')).toBeInTheDocument();
      expect(screen.getByText('Description is required.')).toBeInTheDocument();
    });
  });

  it('shows a live character counter and caps input at 1000 characters', async () => {
    const user = userEvent.setup();
    renderWithProviders(<OrganizationForm {...createProps} />, {
      appContext: { localeMessages },
    });

    const descriptionField = screen.getByLabelText(/Description/);
    expect(descriptionField).toHaveAttribute('maxlength', '1000');
    expect(screen.getByText('0/1000 characters used.')).toBeInTheDocument();

    await user.type(descriptionField, 'Hello world');
    expect(screen.getByText('11/1000 characters used.')).toBeInTheDocument();
  });

  it('caps the name field at 60 characters', () => {
    renderWithProviders(<OrganizationForm {...createProps} />, {
      appContext: { localeMessages },
    });

    expect(screen.getByLabelText(/Name/)).toHaveAttribute('maxlength', '60');
  });

  it.each([
    { mode: 'create', props: { createMode: true }, button: 'Create', shown: 'Active', picked: 'Inactive', sent: 'inactive' },
    { mode: 'update', props: { createMode: false, organizationId: '1', initialStatus: 'inactive' }, button: 'Update', shown: 'Inactive', picked: 'Active', sent: 'active' },
  ])('sends the chosen status on $mode', async ({ props, button, shown, picked, sent }) => {
    const user = userEvent.setup();
    global.fetch.mockResolvedValue({ ok: true, json: () => Promise.resolve({}) });
    renderWithProviders(
      <OrganizationForm {...createProps} {...props} initialName="Acme" initialDescription="About Acme" />,
      { appContext: { localeMessages, canChangeOrganizationStatus: true } }
    );
    const status = screen.getByRole('combobox', { name: /Status/ });
    expect(status).toHaveTextContent(shown);
    await user.click(status);
    await user.click(await screen.findByRole('option', { name: picked }));
    await user.click(screen.getByRole('button', { name: button }));

    await waitFor(() => expect(createProps.successCallback).toHaveBeenCalled());
    expect(JSON.parse(global.fetch.mock.calls.at(-1)[1].body).status).toBe(sent);
  });

  it('shows the status read-only and leaves it out of the update for others', async () => {
    const user = userEvent.setup();
    global.fetch.mockResolvedValue({ ok: true, json: () => Promise.resolve({}) });
    renderWithProviders(
      <OrganizationForm {...createProps} createMode={false} organizationId="1" initialStatus="active" initialName="Acme" initialDescription="About Acme" />,
      { appContext: { localeMessages } }
    );
    expect(screen.getByRole('combobox', { name: /Status/ })).toHaveAttribute('aria-disabled', 'true');
    await user.click(screen.getByRole('button', { name: 'Update' }));

    await waitFor(() => expect(createProps.successCallback).toHaveBeenCalled());
    expect(JSON.parse(global.fetch.mock.calls.at(-1)[1].body)).not.toHaveProperty('status');
  });

  it('shows URL validation error for invalid social link URL', async () => {
    const user = userEvent.setup();
    renderWithProviders(<OrganizationForm {...createProps} />, {
      appContext: { localeMessages },
    });
    await user.click(screen.getByRole('button', { name: 'Add link' }));
    await user.type(screen.getByLabelText('URL'), 'not-a-url');
    await user.click(screen.getByRole('button', { name: 'Create' }));
    await waitFor(() => {
      expect(
        screen.getByText('Enter a valid URL starting with http:// or https://')
      ).toBeInTheDocument();
    });
  });

  it('adds a social link and submits it with the form', async () => {
    global.fetch.mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ id: '1', name: 'Acme Corp' }),
    });
    const user = userEvent.setup();
    renderWithProviders(<OrganizationForm {...createProps} />, {
      appContext: { localeMessages },
    });
    await user.type(screen.getByLabelText(/Name/), 'Acme Corp');
    await user.type(screen.getByLabelText(/Description/), 'A great company.');
    await user.click(screen.getByRole('button', { name: 'Add link' }));
    await user.type(screen.getByLabelText('URL'), 'https://acme.example.com');
    await user.click(screen.getByRole('button', { name: 'Create' }));

    await waitFor(() => expect(global.fetch).toHaveBeenCalled());
    const [, options] = global.fetch.mock.calls.at(-1);
    expect(JSON.parse(options.body)).toMatchObject({
      social_links: [{ platform: 'website', url: 'https://acme.example.com' }],
    });
  });

  it('calls cancelCallback when cancel button is clicked', async () => {
    const user = userEvent.setup();
    const cancelCallback = vi.fn();
    renderWithProviders(
      <OrganizationForm {...createProps} cancelCallback={cancelCallback} />,
      { appContext: { localeMessages } }
    );
    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(cancelCallback).toHaveBeenCalled();
  });

  it('submits the form and calls successCallback on success', async () => {
    global.fetch.mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ id: '1', name: 'Acme Corp' }),
    });
    const user = userEvent.setup();
    const successCallback = vi.fn();
    renderWithProviders(
      <OrganizationForm {...createProps} successCallback={successCallback} />,
      { appContext: { localeMessages } }
    );
    await user.type(screen.getByLabelText(/Name/), 'Acme Corp');
    await user.type(screen.getByLabelText(/Description/), 'A great company.');
    await user.click(screen.getByRole('button', { name: 'Create' }));
    await waitFor(() =>
      expect(successCallback).toHaveBeenCalledWith({ id: '1', name: 'Acme Corp' })
    );
  });

  it('sends remove_logo when an existing logo is removed and the form is saved', async () => {
    global.fetch.mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ id: '1', name: 'Acme Corp' }),
    });
    const user = userEvent.setup();
    renderWithProviders(
      <OrganizationForm
        {...createProps}
        createMode={false}
        organizationId="1"
        initialName="Acme Corp"
        initialDescription="A great company."
        initialLogoUrl="https://example.com/logo.png"
        initialLogoPath="organization_logos/1/logo.png"
      />,
      { appContext: { localeMessages } }
    );
    await user.click(screen.getByRole('button', { name: 'Remove' }));
    await user.click(screen.getByRole('button', { name: 'Update' }));

    await waitFor(() => expect(global.fetch).toHaveBeenCalled());
    const [, options] = global.fetch.mock.calls.at(-1);
    expect(JSON.parse(options.body)).toMatchObject({ remove_logo: true });
  });

  it('does not send remove_logo when saving without touching an existing logo', async () => {
    global.fetch.mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ id: '1', name: 'Acme Corp Updated' }),
    });
    const user = userEvent.setup();
    renderWithProviders(
      <OrganizationForm
        {...createProps}
        createMode={false}
        organizationId="1"
        initialName="Acme Corp"
        initialDescription="A great company."
        initialLogoUrl="https://example.com/logo.png"
        initialLogoPath="organization_logos/1/logo.png"
      />,
      { appContext: { localeMessages } }
    );

    // The logo widget is never touched here - only an unrelated field is edited.
    await user.type(screen.getByLabelText(/Name/), ' Updated');
    await user.click(screen.getByRole('button', { name: 'Update' }));

    await waitFor(() => expect(global.fetch).toHaveBeenCalled());
    const [, options] = global.fetch.mock.calls.at(-1);
    const body = JSON.parse(options.body);
    expect(body).not.toHaveProperty('remove_logo');
    expect(body).not.toHaveProperty('logo');
  });

  it('disables all fields and hides actions when readOnly', () => {
    renderWithProviders(
      <OrganizationForm
        {...createProps}
        createMode={false}
        readOnly
        organizationId="1"
        initialName="Acme Corp"
        initialDescription="A great company."
        initialSocialLinks={[{ platform: 'website', url: 'https://acme.example.com' }]}
      />,
      { appContext: { localeMessages } }
    );

    expect(screen.getByLabelText(/Name/)).toBeDisabled();
    expect(screen.getByLabelText(/Description/)).toBeDisabled();
    expect(screen.getByLabelText('URL')).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Add link' })).toBeDisabled();
    expect(screen.queryByRole('button', { name: 'Update' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Cancel' })).not.toBeInTheDocument();
  });

  it('offers all 10 platforms and disables Add link once all are used', async () => {
    const user = userEvent.setup();
    renderWithProviders(<OrganizationForm {...createProps} />, {
      appContext: { localeMessages },
    });

    const addLinkButton = screen.getByRole('button', { name: 'Add link' });
    for (let i = 0; i < 10; i++) {
      await user.click(addLinkButton);
    }

    expect(screen.getAllByLabelText('URL')).toHaveLength(10);
    expect(addLinkButton).toBeDisabled();
  });

  describe('timezone', () => {
    const appContext = {
      localeMessages: {
        ...localeMessages,
        organization_timezone: 'Timezone',
        organization_timezone_helper_text: 'Leave empty to use the default, TIMEZONE.',
      },
      timezoneChoices: ['UTC', 'America/New_York', 'Europe/Amsterdam'],
      defaultTimezone: 'Europe/London',
    };
    const updateProps = { ...createProps, createMode: false, organizationId: '1', initialName: 'Acme', initialDescription: 'About Acme' };

    const submit = async (user) => {
      global.fetch.mockClear();
      global.fetch.mockResolvedValue({ ok: true, json: () => Promise.resolve({ id: 1 }) });
      await user.click(screen.getByRole('button', { name: 'Update' }));
      await waitFor(() => expect(global.fetch).toHaveBeenCalled());
      return JSON.parse(global.fetch.mock.calls[0][1].body);
    };

    it.each(['amst|Europe/Amsterdam', 'new york|America/New_York', 'New_York|America/New_York'])('can be searched and chosen: %s', async (example) => {
      const [search, name] = example.split('|');
      const user = userEvent.setup();
      renderWithProviders(<OrganizationForm {...updateProps} />, { appContext });
      expect(screen.getByText('Leave empty to use the default, Europe/London.')).toBeInTheDocument();

      await user.type(screen.getByRole('combobox', { name: 'Timezone' }), search);
      await user.click(screen.getByRole('option', { name }));

      expect((await submit(user)).timezone).toBe(name);
    });

    it('can be cleared to use the default', async () => {
      const user = userEvent.setup();
      renderWithProviders(<OrganizationForm {...updateProps} initialTimezone="Europe/Amsterdam" />, { appContext });

      await user.clear(screen.getByRole('combobox', { name: 'Timezone' }));

      expect((await submit(user)).timezone).toBe('');
    });

    it('keeps a stored name that is not in the list', async () => {
      const user = userEvent.setup();
      renderWithProviders(<OrganizationForm {...updateProps} initialTimezone="US/Eastern" />, { appContext });

      expect(screen.getByRole('combobox', { name: 'Timezone' })).toHaveValue('US/Eastern');
      expect((await submit(user)).timezone).toBe('US/Eastern');
    });
  });
});
