import { Box, Typography } from '@mui/material'

function FunnelGroup({ items, color }) {
    const max = Math.max(...items.map(r => r.learners_reached), 1)
    return (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.75 }}>
            {items.map(row => (
                <Box key={row.course_content_id} data-testid="funnel-row" sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <Typography
                        variant="body2"
                        noWrap
                        sx={{ width: { xs: 180, md: 300 }, flexShrink: 0, fontSize: '0.8rem', lineHeight: 1.3 }}
                        title={row.title}
                    >
                        {row.title}
                    </Typography>
                    <Box sx={{ flex: 1, bgcolor: 'action.hover', borderRadius: 1, overflow: 'hidden', height: 18 }}>
                        <Box sx={{
                            height: '100%',
                            width: `${(row.learners_reached / max) * 100}%`,
                            bgcolor: color,
                            borderRadius: 1,
                            minWidth: row.learners_reached > 0 ? 4 : 0,
                        }} />
                    </Box>
                    <Typography variant="body2" sx={{ minWidth: 32, textAlign: 'right', fontSize: '0.8rem', fontWeight: 600, color: 'text.secondary' }}>
                        {row.learners_reached}
                    </Typography>
                </Box>
            ))}
        </Box>
    )
}

function LabelledFunnel({ label, learners, items, color }) {
    return (
        <Box role="group" aria-label={label}>
            <Typography variant="body2" sx={{ mb: 1, fontSize: '0.8rem', fontWeight: 600 }}>
                {label}
                {learners && (
                    <Box component="span" sx={{ ml: 1, fontWeight: 400, color: 'text.secondary' }}>{learners}</Box>
                )}
            </Typography>
            <FunnelGroup items={items} color={color} />
        </Box>
    )
}

function RouteFunnels({ course, localeMessages, color }) {
    const learnerCount = count => `${localeMessages.funnel_learners}: ${count}`
    return (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5 }}>
            {course.before_branch.length > 0 && (
                <LabelledFunnel label={localeMessages.funnel_before_branch} items={course.before_branch} color={color} />
            )}
            {course.routes.map(route => (
                <LabelledFunnel
                    key={route.track_ids.join('-')}
                    label={[localeMessages.main_path, ...route.track_names].join(' → ')}
                    learners={learnerCount(route.learners)}
                    items={route.data}
                    color={color}
                />
            ))}
            {course.other_routes > 0 && (
                <Typography variant="body2" color="text.secondary">
                    {localeMessages.funnel_other_routes} ({course.other_routes}) · {learnerCount(course.other_routes_learners)}
                </Typography>
            )}
        </Box>
    )
}

/** One funnel per course, or one per route learners took where the course branches. */
export default function CompletionFunnel({ data, branchingCourses, localeMessages, color }) {
    const branching = new Map(branchingCourses.map(course => [course.course_id, course]))
    const courses = new Map()
    data.forEach(item => {
        if (!courses.has(item.course_id)) courses.set(item.course_id, { title: item.course_title, items: [] })
        courses.get(item.course_id).items.push(item)
    })

    return (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            {[...courses].map(([courseId, { title, items }]) => (
                <Box key={courseId}>
                    {courses.size > 1 && (
                        <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 600 }}>
                            {title}
                        </Typography>
                    )}
                    {branching.has(courseId)
                        ? <RouteFunnels course={branching.get(courseId)} localeMessages={localeMessages} color={color} />
                        : <FunnelGroup items={items} color={color} />}
                </Box>
            ))}
        </Box>
    )
}
