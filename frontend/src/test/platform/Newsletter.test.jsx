import { describe, it, expect, beforeEach, vi } from 'vitest';
import { fireEvent, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '../test-utils';
import Newsletter from '../../../platform/newsletter/Newsletter';

vi.mock('../../render.jsx');
vi.mock('vite/modulepreload-polyfill', () => ({}));
vi.mock('../../components/ContentEditor.jsx', () => ({
  default: ({ contentUpdateCallback }) => (
    <textarea aria-label="Body editor" onChange={(e) => contentUpdateCallback(e.target.value)} />
  ),
}));
vi.mock('@melloware/coloris', () => {
  const coloris = vi.fn();
  coloris.init = vi.fn();
  return { default: coloris };
});

const localeMessages = {
  scheduled: 'Scheduled',
  sent: 'Sent',
  all: 'All',
  no_sendouts: 'No sendouts yet.',
  create_sendout: 'Create Sendout',
  newsletter_subscribers: 'Subscribers',
  add_to_your_site: 'Add to your site',
  embed_customize_form_title: 'Customize your form',
  embed_preview_title: 'Preview',
  embed_button_bg_color_label: 'Button background',
  embed_button_text_color_label: 'Button text color',
  embed_code_dialog_title: 'Embed on your site',
  embed_code_dialog_description: 'Paste this snippet into your own website.',
  embed_code_loading: 'Loading embed code...',
  embed_code_error: "Couldn't load the embed code. Please try again.",
  copy_embed_script: 'Copy script',
  copy_embed_widget: 'Copy widget tag',
  embed_code_copied: 'Copied!',
  close: 'Close',
  sendout_subject: 'Subject',
  sendout_scheduled_at: 'Scheduled At',
  sendout_scheduled_at_in_past: 'Scheduled date must be in the future.',
  save: 'Save',
  skipped: 'Skipped',
  sendout_skipped_no_confirmed_subscribers: 'Skipped: no confirmed subscribers.',
  delete_sendout: 'Delete sendout',
};

const baseAppContext = {
  newsletterId: '3',
  newsletterTitle: 'Weekly Digest',
  organizationId: '1',
  isOrganizationAdmin: true,
  localeMessages,
};

describe('Newsletter', () => {
  it('offers no changes while the organization is locked', async () => {
    global.fetch.mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({
        sendouts: [{ id: 1, subject: 'July news', status: 'scheduled', scheduled_at: '2026-07-01T00:00:00Z' }],
      }),
    });
    renderWithProviders(<Newsletter />, { appContext: { ...baseAppContext, organizationLocked: true } });

    expect(await screen.findByText('July news')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Create Sendout' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Delete sendout' })).not.toBeInTheDocument();
  });

  beforeEach(() => {
    global.fetch.mockImplementation((url) => {
      if (url.includes('/sendouts')) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ sendouts: [] }) });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    });
  });

  describe('"Add to your site" embed button', () => {
    it('is hidden when embeddable enrollment is disabled', () => {
      renderWithProviders(<Newsletter />, {
        appContext: { ...baseAppContext, embeddableEnrollmentEnabled: false },
      });
      expect(screen.queryByRole('button', { name: 'Add to your site' })).not.toBeInTheDocument();
    });

    it('is shown when embeddable enrollment is enabled', () => {
      renderWithProviders(<Newsletter />, {
        appContext: { ...baseAppContext, embeddableEnrollmentEnabled: true },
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
                widget_html: '<del-newsletter-form token="tok" newsletter_id="3"></del-newsletter-form>',
              }),
          });
        }
        if (url.includes('/sendouts')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ sendouts: [] }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Newsletter />, {
        appContext: { ...baseAppContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));

      expect(
        await screen.findByText('<script src="https://example.com/embed/del-enroll-form.js"></script>')
      ).toBeInTheDocument();
      expect(
        screen.getByText(
          '<del-newsletter-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" newsletter_id="3"></del-newsletter-form>'
        )
      ).toBeInTheDocument();
    });

    it('shows an error message when the embed snippet fails to load', async () => {
      const user = userEvent.setup();
      global.fetch.mockImplementation((url) => {
        if (url.includes('/embed_snippet/')) {
          return Promise.resolve({ ok: false, status: 409, json: () => Promise.resolve({ error: 'nope' }) });
        }
        if (url.includes('/sendouts')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ sendouts: [] }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Newsletter />, {
        appContext: { ...baseAppContext, embeddableEnrollmentEnabled: true },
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
                widget_html: '<del-newsletter-form token="tok" newsletter_id="3"></del-newsletter-form>',
              }),
          });
        }
        if (url.includes('/sendouts')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ sendouts: [] }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Newsletter />, {
        appContext: { ...baseAppContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));
      await screen.findByText(
        '<del-newsletter-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" newsletter_id="3"></del-newsletter-form>'
      );
      await user.click(screen.getByRole('button', { name: 'Close' }));

      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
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
                widget_html: '<del-newsletter-form token="tok" newsletter_id="3"></del-newsletter-form>',
              }),
          });
        }
        if (url.includes('/sendouts')) {
          return Promise.resolve({ ok: true, json: () => Promise.resolve({ sendouts: [] }) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      renderWithProviders(<Newsletter />, {
        appContext: { ...baseAppContext, embeddableEnrollmentEnabled: true },
      });

      await user.click(screen.getByRole('button', { name: 'Add to your site' }));
      await screen.findByText(
        '<del-newsletter-form button_bg_color="#4A5EC0" button_text_color="#ffffff" token="tok" newsletter_id="3"></del-newsletter-form>'
      );

      const bgColorField = screen.getByLabelText('Button background');
      await user.clear(bgColorField);
      await user.type(bgColorField, '#16a34a');

      await screen.findByText(
        '<del-newsletter-form button_bg_color="#16a34a" button_text_color="#ffffff" token="tok" newsletter_id="3"></del-newsletter-form>'
      );
    });
  });

  describe('Create sendout dialog', () => {
    const openDialogAndFill = async (user, scheduledAt) => {
      renderWithProviders(<Newsletter />, { appContext: baseAppContext });
      await user.click(screen.getByRole('button', { name: /Create Sendout/ }));
      await user.type(screen.getByLabelText(/Subject/), 'Hello');
      await user.type(screen.getByLabelText('Body editor'), '<p>Body</p>');
      const input = screen.getByLabelText(/Scheduled At/);
      await user.clear(input);
      await user.type(input, scheduledAt);
    };

    it('rejects a scheduled date in the past without calling the API', async () => {
      const user = userEvent.setup();
      await openDialogAndFill(user, '2000-01-01T10:00');
      await user.click(screen.getByRole('button', { name: 'Save' }));

      expect(await screen.findByText('Scheduled date must be in the future.')).toBeInTheDocument();
      const postCalls = global.fetch.mock.calls.filter(([, opts]) => opts?.method === 'POST');
      expect(postCalls).toHaveLength(0);
    });

    it('submits a scheduled date in the future', async () => {
      const user = userEvent.setup();
      await openDialogAndFill(user, '2999-01-01T10:00');
      await user.click(screen.getByRole('button', { name: 'Save' }));

      await waitFor(() => {
        const postCalls = global.fetch.mock.calls.filter(([, opts]) => opts?.method === 'POST');
        expect(postCalls).toHaveLength(1);
      });
      expect(screen.queryByText('Scheduled date must be in the future.')).not.toBeInTheDocument();
    });
  });

  describe('Skipped sendouts', () => {
    it('shows the skip reason and offers no delete button', async () => {
      global.fetch.mockImplementation((url) => {
        if (url.includes('/sendouts')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({
              sendouts: [{
                id: 9,
                subject: 'Nobody home',
                scheduled_at: '2026-01-01T10:00:00Z',
                status: 'skipped',
                skipped_reason: 'no_confirmed_subscribers',
              }],
            }),
          });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
      const user = userEvent.setup();
      renderWithProviders(<Newsletter />, { appContext: baseAppContext });

      expect(await screen.findByText('Skipped')).toBeInTheDocument();
      expect(screen.queryByRole('button', { name: 'Delete sendout' })).not.toBeInTheDocument();

      await user.hover(screen.getByTestId('InfoOutlinedIcon'));
      expect(await screen.findByText('Skipped: no confirmed subscribers.')).toBeInTheDocument();
    });
  });

  describe('in the organization timezone', () => {
    const scheduledAt = '2099-07-01T15:00:20Z';
    let saved;

    beforeEach(() => {
      saved = [];
      global.fetch.mockImplementation((url, options) => {
        if (options?.method === 'POST' || options?.method === 'PATCH') {
          saved.push(JSON.parse(options.body));
        }
        const sendout = { id: 1, subject: 'July news', body: '<p>Hi</p>', status: 'scheduled', scheduled_at: scheduledAt };
        const body = url.endsWith('/sendouts/1/') ? sendout : { sendouts: [sendout] };
        return Promise.resolve({ ok: true, json: () => Promise.resolve(body) });
      });
    });

    const openSendout = async (user) => {
      renderWithProviders(<Newsletter />, { appContext: { ...baseAppContext, organizationTimezone: 'Asia/Tokyo' } });
      expect(await screen.findByText('7/2/2099, 12:00:20 AM GMT+9')).toBeInTheDocument();
      await user.click(screen.getByText('July news'));
      const field = await screen.findByLabelText(/Scheduled At/);
      await waitFor(() => expect(field).toHaveValue('2099-07-02T00:00'));
      return field;
    };

    it('shows, reads and names the scheduled time in it', async () => {
      const user = userEvent.setup();
      const field = await openSendout(user);
      expect(screen.getByText("In the organization's timezone, Asia/Tokyo.")).toBeInTheDocument();

      fireEvent.change(field, { target: { value: '2099-07-02T09:30' } });
      await user.click(screen.getByRole('button', { name: 'Save' }));

      await waitFor(() => expect(saved).toHaveLength(1));
      expect(saved[0].scheduled_at).toBe('2099-07-02T00:30:00.000Z');
    });

    it('sends an unchanged time back exactly as it was', async () => {
      const user = userEvent.setup();
      await openSendout(user);
      await user.click(screen.getByRole('button', { name: 'Save' }));

      await waitFor(() => expect(saved).toHaveLength(1));
      expect(saved[0].scheduled_at).toBe(scheduledAt);
    });
  });
});
