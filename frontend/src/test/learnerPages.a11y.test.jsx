import axe from 'axe-core';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, screen, waitFor } from '@testing-library/react';
import { renderWithProviders } from './test-utils';
import { Assignment } from '../../personalised/assignment_public/Assignment.jsx';
import { Certificate } from '../../personalised/certificate/Certificate.jsx';
import { CertificateForm } from '../../personalised/certificate_form/CertificateForm.jsx';
import { CommandResult } from '../../personalised/command_result/CommandResult.jsx';
import { Decision } from '../../personalised/decision_public/Decision.jsx';
import { Quiz } from '../../personalised/quiz_public/Quiz.jsx';

vi.mock('../render.jsx');

// Checks the whole document, so that rules about landmarks and headings apply too.
// jsdom does no layout, so axe cannot measure contrast here. The page's language comes
// from the Django template and is covered by tests/test_learner_accessibility.py.
const expectNoViolations = async () => {
    const { violations } = await axe.run(document, {
        rules: { 'color-contrast': { enabled: false }, 'html-has-lang': { enabled: false } },
    });
    const summary = violations.map(({ id, help, nodes }) => `${id}: ${help}\n  ${nodes.map((n) => n.html).join('\n  ')}`);
    expect(summary).toEqual([]);
};

const respondWith = (body, ok = true) => global.fetch.mockResolvedValue({ ok, json: () => Promise.resolve(body) });
const clickSubmit = () => fireEvent.click(screen.getAllByRole('button', { name: 'Submit' }).at(-1));

const common = { token: 't', csrfToken: 'c', apiEndpoint: '/api/', direction: 'rtl', contentLanguage: 'ar' };

const quizContext = {
    ...common,
    quiz: {
        id: 1,
        title: 'Hand washing',
        is_blocking: false,
        questions: [
            { id: 10, text: 'When do you wash your hands?', answers: [{ id: 100, text: 'Before eating' }, { id: 101, text: 'Never' }] },
            { id: 11, text: 'For how long?', answers: [{ id: 200, text: '20 seconds' }, { id: 201, text: '1 second' }] },
        ],
    },
    localeMessages: {
        quiz_intro: 'Select all correct answers.',
        no_answer_warning: 'You have not selected any answers.',
        ready_to_submit: 'Ready to submit?',
        submit_quiz_note: 'Negative marking.',
        submission_error: 'Your answers could not be sent.',
        cancel: 'Cancel',
        submit: 'Submit',
        your_score: 'Your score',
        your_answer: 'Your Answer',
        correct_answer: 'Correct answer',
        try_again: 'Try Again',
        error: 'Error',
    },
};

const decisionContext = {
    ...common,
    decision: { id: 4, title: 'Pick your path', prompt: 'Where next?', options: [{ id: 11, text: 'Basics' }, { id: 12, text: 'Advanced' }] },
    localeMessages: { choose_an_answer: 'Choose one answer', submit: 'Submit', close_window_message: 'Close', error: 'Error' },
};

const assignmentContext = {
    ...common,
    fileUploadApiEndpoint: '/api/files/',
    assignment: { id: 1, title: 'Write a report', description: 'Keep it short.', requires_text_submission: true, requires_file_submission: true },
    localeMessages: { text_submission_label: 'Your Answer', file_submission_label: 'Upload Your File', submit: 'Submit', close_window_message: 'Close', error: 'Error' },
};

const certificateFormContext = {
    ...common,
    localeMessages: {
        form_title: 'Certificate of Completion', form_intro: 'Enter your name.', full_name: 'Full Name', full_name_required: 'Full Name is required',
        form_submission_success: 'Submitted!', submit: 'Submit', view_certificate: 'View Certificate',
    },
};

const linkError = (context) => ({ ...context, errorMessage: 'The link has expired.', ref: 'abc' });

describe('learner page accessibility', () => {
    beforeEach(() => {
        document.title = 'Learner page';
    });
    afterEach(() => {
        document.title = '';
    });

    it.each([
        ['quiz', <Quiz />, quizContext],
        ['decision', <Decision />, decisionContext],
        ['assignment', <Assignment />, assignmentContext],
        ['certificate form', <CertificateForm />, certificateFormContext],
        ['certificate', <Certificate />, {
            name: 'Jane Doe', issueDate: 'January 01, 2026', certificateNumber: 'A-B-1-x', organizationName: 'Acme',
            qrcodeUrl: 'https://example.com/qr.png', logoUrl: 'https://example.com/logo.png', customFields: [{ label: 'Hours', value: '3' }],
            localeMessages: { title: 'Certificate of Completion', description: 'This certifies that Jane Doe has completed the course', issue_date: 'Issued on', certificate_number: 'Number' },
        }],
        ['unsubscribe confirmation', <CommandResult />, {
            confirmationMessage: 'Unsubscribe?', confirmUrl: '/u/', confirmToken: 't',
            localeMessages: { Unsubscribe: 'Unsubscribe', confirm_checkbox_label: 'Yes', confirm_required_message: 'Please tick the box.' },
        }],
        ['enrollment result', <CommandResult />, { successMessage: 'Verified.', shareUrl: 'https://example.com/c/', shareTitle: 'C', localeMessages: {} }],
        ['quiz link error', <Quiz />, linkError({ ...quizContext, quiz: undefined })],
        ['decision link error', <Decision />, linkError(decisionContext)],
        ['assignment link error', <Assignment />, linkError(assignmentContext)],
        ['certificate link error', <Certificate />, linkError({})],
        ['command error', <CommandResult />, linkError({ localeMessages: {} })],
    ])('has no axe violations: %s', async (_name, page, appContext) => {
        renderWithProviders(page, { appContext });
        await expectNoViolations();
    });

    describe('quiz', () => {
        it('groups the answers under their question, in the language of the course', () => {
            renderWithProviders(<Quiz />, { appContext: quizContext });
            const group = screen.getByRole('group', { name: 'When do you wash your hands?' });
            expect(group).toContainElement(screen.getByRole('checkbox', { name: 'Before eating' }));
            expect(group).not.toContainElement(screen.getByRole('checkbox', { name: '20 seconds' }));
            expect(group.closest('[lang]')).toHaveAttribute('lang', 'ar');
        });

        it('names the confirmation dialog and keeps it accessible when sending fails', async () => {
            respondWith({ error: 'nope' }, false);
            renderWithProviders(<Quiz />, { appContext: quizContext });
            clickSubmit();
            expect(screen.getByRole('dialog', { name: 'Ready to submit?' })).toBeInTheDocument();
            clickSubmit();
            expect(await screen.findByText('Your answers could not be sent.')).toBeInTheDocument();
            await expectNoViolations();
        });

        it('moves focus to the result and says in words which answers were chosen', async () => {
            respondWith({
                passed: true, score: 50, message: 'Recorded.', is_invalidated: false,
                quiz_data: { title: 'Hand washing', questions: [{ text: 'When?', answers: [
                    { text: 'Before eating', is_correct: true, user_selected: false },
                    { text: 'Never', is_correct: false, user_selected: true },
                ] }] },
            });
            renderWithProviders(<Quiz />, { appContext: quizContext });
            clickSubmit();
            clickSubmit();
            await waitFor(() => expect(screen.getByRole('heading', { level: 1, name: /Recorded/ })).toHaveFocus());
            expect(screen.getByText('Never').parentElement).toHaveTextContent('Your Answer');
            expect(screen.getByText('Before eating').parentElement).not.toHaveTextContent('Your Answer');
            await expectNoViolations();
        });
    });

    it('decision: names the choices after the question and moves focus to the error, each time, and to the result', async () => {
        respondWith({ message: 'Thanks!' });
        renderWithProviders(<Decision />, { appContext: decisionContext });
        expect(screen.getByRole('radiogroup', { name: 'Pick your path Where next?' })).toBeInTheDocument();
        for (let attempt = 0; attempt < 2; attempt++) {
            screen.getByRole('button', { name: 'Submit' }).focus();
            clickSubmit();
            expect(screen.getByRole('alert')).toHaveFocus();
        }
        await expectNoViolations();

        fireEvent.click(screen.getByLabelText('Basics'));
        clickSubmit();
        await waitFor(() => expect(screen.getByRole('heading', { name: 'Thanks!' })).toHaveFocus());
        await expectNoViolations();
    });

    it('assignment: announces the uploaded file and moves focus to the error and the result', async () => {
        respondWith({ message: 'Submitted!', file_path: 'a/b.pdf', file_name: 'b.pdf' });
        const { container } = renderWithProviders(<Assignment />, { appContext: assignmentContext });
        clickSubmit();
        expect(screen.getByRole('alert')).toHaveFocus();
        await expectNoViolations();

        const file = container.querySelector('input[type="file"]');
        fireEvent.change(file, { target: { files: [new File(['x'], 'b.pdf')] } });
        await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('b.pdf'));
        fireEvent.click(screen.getByRole('button', { name: 'Remove File' }));
        expect(file).toHaveFocus();

        fireEvent.change(file, { target: { files: [new File(['x'], 'b.pdf')] } });
        await screen.findByRole('button', { name: 'Remove File' });
        fireEvent.change(screen.getByLabelText('Your Answer'), { target: { value: 'Done' } });
        clickSubmit();
        await waitFor(() => expect(screen.getByRole('heading', { name: 'Submitted!' })).toHaveFocus());
        await expectNoViolations();
    });

    it('certificate form: moves focus to the error and the result', async () => {
        respondWith({ certificate_url: '/certificates/x/' });
        renderWithProviders(<CertificateForm />, { appContext: certificateFormContext });
        const name = screen.getByLabelText(/Full Name/);
        fireEvent.change(name, { target: { value: '  ' } });
        clickSubmit();
        expect(screen.getByRole('alert')).toHaveFocus();
        fireEvent.change(name, { target: { value: 'Jane Doe' } });
        clickSubmit();
        await waitFor(() => expect(screen.getByText('Submitted!').closest('[role="alert"]')).toHaveFocus());
        await expectNoViolations();
    });
});
