import { describe, it, expect } from 'vitest';
import { screen, within } from '@testing-library/react';
import { renderWithProviders } from '../test-utils';
import CompletionFunnel from '../../../platform/analytics/components/CompletionFunnel.jsx';

const localeMessages = {
    main_path: 'Main path',
    funnel_before_branch: 'All learners, up to the first branch',
    funnel_learners: 'Learners',
    funnel_other_routes: 'Other routes',
};

const item = (id, title, learners, courseId = 1) => ({
    course_content_id: id, course_id: courseId, course_title: `Course ${courseId}`, title, priority: 1, type: 'lesson', learners_reached: learners,
});

const branchingCourse = {
    course_id: 1,
    course_title: 'Course 1',
    before_branch: [item(1, 'Intro', 5)],
    routes: [
        { track_ids: [], track_names: [], learners: 3, data: [item(1, 'Intro', 3), item(2, 'Extra', 2)] },
        { track_ids: [7, 8], track_names: ['Remedial', 'Deep'], learners: 1, data: [item(1, 'Intro', 1), item(3, 'Remedial 1', 1)] },
    ],
    other_routes: 0,
    other_routes_learners: 0,
};

const show = (props) => renderWithProviders(
    <CompletionFunnel color="blue" localeMessages={localeMessages} branchingCourses={[]} {...props} />,
);
const rowsIn = (element) => within(element).getAllByTestId('funnel-row').map((row) => row.textContent);

describe('CompletionFunnel', () => {
    it('shows a course without branches as one funnel', () => {
        show({ data: [item(1, 'Intro', 5), item(2, 'Extra', 2)] });

        expect(rowsIn(document.body)).toEqual(['Intro5', 'Extra2']);
        expect(screen.queryByRole('group')).not.toBeInTheDocument();
        expect(screen.queryByText('Course 1')).not.toBeInTheDocument();
    });

    it('shows a funnel for each route of a branching course', () => {
        show({ data: [item(1, 'Intro', 5), item(2, 'Extra', 2), item(3, 'Remedial 1', 1)], branchingCourses: [branchingCourse] });

        expect(rowsIn(screen.getByRole('group', { name: 'All learners, up to the first branch' }))).toEqual(['Intro5']);
        const main = screen.getByRole('group', { name: 'Main path' });
        expect(rowsIn(main)).toEqual(['Intro3', 'Extra2']);
        expect(within(main).getByText('Learners: 3')).toBeInTheDocument();
        expect(rowsIn(screen.getByRole('group', { name: 'Main path → Remedial → Deep' }))).toEqual(['Intro1', 'Remedial 11']);
        expect(screen.queryByText(/Other routes/)).not.toBeInTheDocument();
    });

    it('sums up the routes that are not shown', () => {
        show({ data: [item(1, 'Intro', 5)], branchingCourses: [{ ...branchingCourse, other_routes: 2, other_routes_learners: 4 }] });

        expect(screen.getByText('Other routes (2) · Learners: 4')).toBeInTheDocument();
    });

    it('names each course when there are several', () => {
        show({ data: [item(1, 'Intro', 5), item(9, 'Welcome', 2, 2)], branchingCourses: [branchingCourse] });

        expect(screen.getByText('Course 1')).toBeInTheDocument();
        expect(screen.getByText('Course 2')).toBeInTheDocument();
        expect(screen.getAllByRole('group')).toHaveLength(3);
    });
});
