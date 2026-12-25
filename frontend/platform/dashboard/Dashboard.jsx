import 'vite/modulepreload-polyfill'
import { Fragment, useState, useEffect } from 'react'
import { Box, Typography, Grid, LinearProgress, Chip, Link, IconButton } from '@mui/material'
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import RadioButtonUncheckedIcon from '@mui/icons-material/RadioButtonUnchecked';
import MarkEmailUnreadOutlinedIcon from '@mui/icons-material/MarkEmailUnreadOutlined';
import RateReviewOutlinedIcon from '@mui/icons-material/RateReviewOutlined';
import SchoolIcon from '@mui/icons-material/School';
import MailOutlineIcon from '@mui/icons-material/MailOutlined';
import BarChartOutlinedIcon from '@mui/icons-material/BarChartOutlined';
import FavoriteIcon from '@mui/icons-material/Favorite';
import GitHubIcon from '@mui/icons-material/GitHub';
import CloseIcon from '@mui/icons-material/Close';
import OpenInNewIcon from '@mui/icons-material/OpenInNew';
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined';
import Base from '../../src/components/Base.jsx'
import render, { useAppContext } from '../../src/render.jsx';
import apiClient from '../../src/apiClient.js'
import { sanitizeComponentHtml } from '../../src/sanitizeHtml.js';
import { getCookie, setCookie } from '../../src/utils.js'
import { sanitizeEndpointUrl, sanitizeUrl } from '../../src/sanitizeUrl.js';

const DEFAULT_SECTIONS = ['needs_attention', 'setup_progress', 'overview', 'courses', 'quick_actions', 'sponsor'];
const CUSTOM_COMPONENT_PREFIX = 'custom_component:';
const GITHUB_SPONSOR_PINK = '#ea4aaa';
const SPONSOR_URL = 'https://github.com/sponsors/AvaCodeSolutions';
const GITHUB_REPO_URL = 'https://github.com/AvaCodeSolutions/django-email-learning';
const DASHBOARD_SECTIONS_DOCS_URL = 'https://django-email-learning.readthedocs.io/en/latest/installation.html#dashboard-sections';
const TASK_ICONS = {
  review: <RateReviewOutlinedIcon fontSize="small" />,
  unconfirmed: <MarkEmailUnreadOutlinedIcon fontSize="small" />,
  ready_course: <SchoolIcon fontSize="small" />,
};
const SPONSOR_DISMISSED_COOKIE = 'dashboard_sponsor_dismissed';

function SectionBox({ children, sx = {} }) {
  return (
    <Box sx={{
      p: { xs: 1.5, sm: 2.5 },
      borderRadius: { xs: 0, sm: 2 },
      backgroundColor: 'background.box',
      boxShadow: '0 1px 2px rgba(0,0,0,0.04), 0 1px 4px rgba(0,0,0,0.04)',
      ...sx,
    }}>
      {children}
    </Box>
  )
}

function CtaLink({ href, filled = false, sx = {}, children }) {
  return (
    <Link href={href} underline="none" sx={(theme) => ({
      flexShrink: 0, fontSize: '0.85rem', fontWeight: 500,
      border: `1px solid ${theme.palette.border.main}`, borderRadius: 2,
      px: 1.75, py: 0.75, whiteSpace: 'nowrap',
      ...(filled && {
        backgroundColor: 'primary.main', borderColor: 'primary.main', color: 'primary.contrastText',
        '&:hover': { backgroundColor: 'primary.dark', color: 'primary.contrastText' },
      }),
      ...sx,
    })}>
      {children}
    </Link>
  )
}

function SetupItem({ item, isNext = false }) {
  return (
    <Box sx={{
      display: 'flex', alignItems: 'flex-start', gap: 1.5, py: 1.75,
      borderTop: '1px solid', borderColor: 'divider',
    }}>
      {item.done
        ? <CheckCircleIcon sx={{ color: 'secondary.main', mt: '2px' }} fontSize="small" />
        : <RadioButtonUncheckedIcon sx={{ color: 'text.disabled', mt: '2px' }} fontSize="small" />}
      <Box sx={{ flex: 1, minWidth: 0 }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 600, ...(item.done && { color: 'text.secondary', textDecoration: 'line-through' }) }}>
          {item.title}
        </Typography>
        <Typography variant="body2" color="text.secondary">{item.description}</Typography>
        {item.notice && (
          <Chip
            icon={<InfoOutlinedIcon sx={{ fontSize: '1rem' }} />}
            label={
              <Box component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.35, color: '#000' }}>
                {item.notice.text}{' '}
                <Link
                  href={sanitizeUrl(item.notice.href)}
                  target="_blank"
                  rel="noopener noreferrer"
                  underline="hover"
                  sx={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: 0.35,
                    color: 'primary.main',
                    '&:hover': {
                      color: 'primary.main',
                    },
                  }}
                >
                  {item.notice.linkLabel}
                  <OpenInNewIcon fontSize="inherit" />
                </Link>
              </Box>
            }
            sx={{
              mt: 0.9,
              borderRadius: 999,
              bgcolor: 'grey.50',
              color: 'text.secondary',
              height: 'auto',
              py: 0.35,
              px: 0.25,
              '& .MuiChip-label': { whiteSpace: 'normal', px: 1, py: 0.25 },
              '& .MuiChip-icon': { color: 'text.secondary' },
            }}
          />
        )}
      </Box>
      {!item.done && item.href && (
        <CtaLink href={item.href} filled={isNext}>{item.cta}</CtaLink>
      )}
    </Box>
  )
}

function LessonPreview({ localeMessages, organizationName }) {
  return (
    <Box sx={{ backgroundColor: 'background.box', color: 'text.primary', borderRadius: 2, boxShadow: '0 10px 28px rgba(0,0,0,0.28)' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, px: 2.5, py: 2, borderBottom: '1px solid', borderColor: 'divider' }}>
        <Box sx={{
          width: 36, height: 36, flexShrink: 0, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
          backgroundColor: 'secondary.main', color: 'secondary.contrastText',
        }}>
          <MailOutlineIcon fontSize="small" />
        </Box>
        <Box sx={{ minWidth: 0 }}>
          <Typography variant="subtitle2" noWrap sx={{ fontWeight: 600 }}>{organizationName}</Typography>
          <Typography variant="body2" color="text.secondary">{localeMessages.lesson_preview_recipient}</Typography>
        </Box>
      </Box>
      <Box sx={{ px: 2.5, py: 2.5 }}>
        <Typography variant="h6" component="p">{localeMessages.lesson_preview_title}</Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>{localeMessages.lesson_preview_body}</Typography>
      </Box>
    </Box>
  )
}

/** What an organization without a course sees in place of the greeting and checklists. */
function WelcomeSection({ localeMessages, greetingName, organizationName, launchItems, setupItems }) {
  const openSetupItems = setupItems.filter((item) => !item.done);
  return (
    <>
      <Grid size={{ xs: 12 }}>
        <Box sx={{
          display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 5,
          p: { xs: 3, sm: 5 }, borderRadius: { xs: 0, sm: 3 }, backgroundColor: 'primary.dark', color: '#fff',
        }}>
          <Box sx={{ flex: '1 1 340px', minWidth: 0 }}>
            <Typography variant="h4" component="h1" sx={{ fontWeight: 700, fontSize: { xs: '1.8rem', sm: '2.3rem' }, lineHeight: 1.15, textWrap: 'balance' }}>
              {greetingName ? localeMessages.welcome_new_name.replace('NAME', greetingName) : localeMessages.welcome_new}
            </Typography>
            <Typography sx={{ mt: 2, maxWidth: '46ch' }}>{localeMessages.welcome_new_description}</Typography>
            <CtaLink href={launchItems[0].href} sx={{
              display: 'inline-block', mt: 3, px: 3, py: 1.5, fontSize: '1rem', fontWeight: 600,
              backgroundColor: '#fff', borderColor: '#fff', color: '#2b3a8c',
              '&:hover': { backgroundColor: '#e9ecf9', color: '#2b3a8c' },
            }}>
              {localeMessages.welcome_new_cta}
            </CtaLink>
          </Box>
          <Box sx={{ flex: '1 1 280px', maxWidth: 380, minWidth: 0 }}>
            <LessonPreview localeMessages={localeMessages} organizationName={organizationName} />
          </Box>
        </Box>
      </Grid>
      <Grid size={{ xs: 12 }} sx={{ mt: 1 }}>
        <Typography variant="h6" component="h2">{localeMessages.welcome_new_steps_title}</Typography>
        <Box component="ol" sx={{
          listStyle: 'none', m: 0, mt: 2, p: 0, display: 'grid', gap: 3,
          gridTemplateColumns: 'repeat(auto-fit, minmax(min(210px, 100%), 1fr))',
        }}>
          {launchItems.map((item, index) => (
            <Box component="li" key={item.key} sx={{ display: 'flex', gap: 1.5 }}>
              <Box sx={{
                width: 32, height: 32, flexShrink: 0, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontWeight: 600, fontSize: '0.95rem', border: '1.5px solid',
                ...(index === 0
                  ? { backgroundColor: 'primary.main', borderColor: 'primary.main', color: 'primary.contrastText' }
                  : { borderColor: 'text.disabled', color: 'text.secondary' }),
              }}>
                {index + 1}
              </Box>
              <Box sx={{ minWidth: 0 }}>
                <Typography variant="subtitle2" component="h3" sx={{ fontWeight: 600, lineHeight: '32px' }}>{item.title}</Typography>
                <Typography variant="body2" color="text.secondary">{item.description}</Typography>
              </Box>
            </Box>
          ))}
        </Box>
      </Grid>
      {openSetupItems.length > 0 && (
        <Grid size={{ xs: 12 }}>
          <Box sx={{ display: 'flex', flexWrap: 'wrap', alignItems: 'baseline', columnGap: 3.5, rowGap: 1.5, pt: 3, borderTop: '1px solid', borderColor: 'divider' }}>
            <Typography variant="subtitle2" component="h2" sx={{ fontWeight: 600 }}>{localeMessages.welcome_new_setup_title}</Typography>
            {openSetupItems.map((item) => <Link key={item.key} href={item.href}>{item.title}</Link>)}
          </Box>
        </Grid>
      )}
    </>
  )
}

function NeedsAttentionSection({ localeMessages, tasks, taskUrl }) {
  if (tasks.length === 0) return null;
  return (
    <Grid size={{ xs: 12 }}>
      <SectionBox sx={{ py: 0.5 }}>
        <Box component="ul" sx={{ listStyle: 'none', m: 0, p: 0 }}>
          {tasks.map((task, index) => (
            <Box component="li" key={`${task.kind}-${task.courseId ?? ''}`} sx={{
              display: 'flex', flexWrap: 'wrap', alignItems: 'center', columnGap: 2, rowGap: 1.25, py: 2,
              ...(index > 0 && { borderTop: '1px solid', borderColor: 'divider' }),
            }}>
              <Box sx={{
                width: 36, height: 36, flexShrink: 0, borderRadius: 2, display: 'flex', alignItems: 'center', justifyContent: 'center',
                backgroundColor: 'background.dark', color: 'primary.main',
              }}>
                {TASK_ICONS[task.kind]}
              </Box>
              <Box sx={{ flex: '1 1 220px', minWidth: 0 }}>
                <Typography variant="subtitle1" component="h2" sx={{ fontWeight: 600, overflowWrap: 'anywhere' }}>{task.title}</Typography>
                <Typography variant="body2" color="text.secondary" sx={{ overflowWrap: 'anywhere' }}>{task.description}</Typography>
              </Box>
              <CtaLink href={taskUrl(task)} filled={index === 0}>{localeMessages[`task_${task.kind}_cta`]}</CtaLink>
            </Box>
          ))}
        </Box>
      </SectionBox>
    </Grid>
  )
}

function CoursesSection({ localeMessages, courses, platformBaseUrl, canAuthor }) {
  if (courses.length === 0) return null;
  return (
    <Grid size={{ xs: 12 }}>
      <SectionBox sx={{ pb: { xs: 0.5, sm: 1 } }}>
        <Box sx={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', gap: 2, mb: 1.5 }}>
          <Typography variant="h6" component="h2">{localeMessages.courses_title}</Typography>
          <Link href={`${platformBaseUrl}/courses/`} underline="hover" sx={{ fontSize: '0.85rem', fontWeight: 500 }}>{localeMessages.courses_view_all}</Link>
        </Box>
        <Box component="ul" sx={{ listStyle: 'none', m: 0, p: 0 }}>
          {courses.map((course) => {
            const hasLearners = course.learners > 0;
            const progressLabel = hasLearners
              ? localeMessages.course_finished.replace('FINISHED', course.finished).replace('TOTAL', course.learners)
              : localeMessages.course_no_learners;
            return (
              <Box component="li" key={course.id} sx={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', columnGap: 3, rowGap: 1, py: 1.75, borderTop: '1px solid', borderColor: 'divider' }}>
                <Box sx={{ flex: '2 1 200px', minWidth: 0 }}>
                  <Typography variant="subtitle2" component="h3" sx={{ fontWeight: 600, overflowWrap: 'anywhere' }}>{course.title}</Typography>
                  <Typography variant="body2" color="text.secondary">{course.enabled ? localeMessages.course_enabled : localeMessages.course_disabled}</Typography>
                </Box>
                <Box sx={{ flex: '2 1 180px', minWidth: 0 }}>
                  {hasLearners && (
                    <LinearProgress variant="determinate" color="secondary" value={(course.finished / course.learners) * 100} aria-label={progressLabel} sx={{ height: 8, borderRadius: 4, mb: 0.75 }} />
                  )}
                  <Typography variant="body2" color="text.secondary">{progressLabel}</Typography>
                </Box>
                <Link href={`${platformBaseUrl}/courses/${course.id}/`} underline="hover" sx={{ flexBasis: 170, fontSize: '0.85rem', fontWeight: 500, textAlign: { sm: 'end' } }}>
                  {canAuthor && course.nextStep ? localeMessages[`course_next_${course.nextStep}`] : localeMessages.course_open_cta}
                </Link>
              </Box>
            );
          })}
        </Box>
      </SectionBox>
    </Grid>
  )
}

function StatCard({ label, value, detail }) {
  return (
    <SectionBox sx={{ height: '100%' }}>
      <Typography sx={{ fontSize: '1.7rem', fontWeight: 700, letterSpacing: '-0.01em', fontVariantNumeric: 'tabular-nums' }}>
        {value}
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mt: 0.25 }}>{label}</Typography>
      {detail && <Typography variant="body2" color="text.secondary">{detail}</Typography>}
    </SectionBox>
  )
}

function HealthStatCard({ label, statusLabel, health }) {
  const color = health === 'healthy' ? 'success' : health === 'warning' ? 'warning' : 'error';
  return (
    <SectionBox sx={{ height: '100%' }}>
      <Chip size="small" color={color} label={statusLabel} sx={{ fontWeight: 600 }} />
      <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>{label}</Typography>
    </SectionBox>
  )
}

function ActionCard({ icon, title, description, cta, href }) {
  return (
    <SectionBox sx={{ height: '100%', display: 'flex', flexDirection: 'column', gap: 1 }}>
      <Box sx={{
        width: 34, height: 34, borderRadius: 2, display: 'flex', alignItems: 'center', justifyContent: 'center',
        backgroundColor: 'background.dark', color: 'primary.main',
      }}>
        {icon}
      </Box>
      <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>{title}</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ flex: 1 }}>{description}</Typography>
      <Link href={href} underline="hover" sx={{ fontSize: '0.85rem', fontWeight: 500 }}>{cta} →</Link>
    </SectionBox>
  )
}

function ChecklistCard({ localeMessages, title, items, highlightNext = false }) {
  const doneCount = items.filter((item) => item.done).length;
  const totalCount = items.length;
  if (doneCount === totalCount) return null;
  const nextItem = highlightNext ? items.find((item) => !item.done) : null;
  return (
    <Grid size={{ xs: 12 }}>
      <SectionBox>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 1.5, flexWrap: 'wrap' }}>
          <Typography variant="h6">{title}</Typography>
          <Chip
            size="small"
            label={localeMessages.setup_progress.replace('DONE', doneCount).replace('TOTAL', totalCount)}
          />
        </Box>
        <LinearProgress
          variant="determinate"
          value={(doneCount / totalCount) * 100}
          sx={{ mt: 1.5, mb: 0.5, height: 6, borderRadius: 3 }}
        />
        {items.map((item) => <SetupItem key={item.key} item={item} isNext={item === nextItem} />)}
      </SectionBox>
    </Grid>
  )
}

function OverviewSection({ localeMessages, statCards }) {
  if (statCards.length === 0) return null;
  return (
    <>
      <Grid size={{ xs: 12 }}>
        <Typography variant="overline" color="text.disabled">{localeMessages.overview_title}</Typography>
      </Grid>
      {statCards.map((stat) => (
        <Grid key={stat.key} size={{ xs: 6, sm: 6, md: 3 }}>
          {stat.isHealth
            ? <HealthStatCard label={stat.label} statusLabel={stat.statusLabel} health={stat.health} />
            : <StatCard label={stat.label} value={stat.value} detail={stat.detail} />}
        </Grid>
      ))}
    </>
  )
}

function QuickActionsSection({ localeMessages, platformBaseUrl, canAuthor, canCreateNewsletter, orgScopedUrl }) {
  const columns = 12 / (1 + Number(canAuthor) + Number(canCreateNewsletter));
  return (
    <>
      <Grid size={{ xs: 12 }}>
        <Typography variant="overline" color="text.disabled">{localeMessages.quick_actions_title}</Typography>
      </Grid>
      {canAuthor && (
        <Grid size={{ xs: 12, sm: 6, md: columns }}>
          <ActionCard
            icon={<SchoolIcon fontSize="small" />}
            title={localeMessages.action_add_course_title}
            description={localeMessages.action_add_course_description}
            cta={localeMessages.action_add_course_cta}
            href={`${platformBaseUrl}/courses/?create=1`}
          />
        </Grid>
      )}
      {canCreateNewsletter && (
        <Grid size={{ xs: 12, sm: 6, md: columns }}>
          <ActionCard
            icon={<MailOutlineIcon fontSize="small" />}
            title={localeMessages.action_write_newsletter_title}
            description={localeMessages.action_write_newsletter_description}
            cta={localeMessages.action_write_newsletter_cta}
            href={orgScopedUrl('newsletters')}
          />
        </Grid>
      )}
      <Grid size={{ xs: 12, sm: columns === 12 ? 12 : 6, md: columns }}>
        <ActionCard
          icon={<BarChartOutlinedIcon fontSize="small" />}
          title={localeMessages.action_view_analytics_title}
          description={localeMessages.action_view_analytics_description}
          cta={localeMessages.action_view_analytics_cta}
          href={`${platformBaseUrl}/analytics/`}
        />
      </Grid>
    </>
  )
}

function CustomComponentSection({ component }) {
  if (!component?.componentTag) return null;
  return (
    <Grid size={{ xs: 12 }}>
      <Box dangerouslySetInnerHTML={{ __html: sanitizeComponentHtml(component.componentTag) }} />
    </Grid>
  )
}

function SponsorSection({ localeMessages }) {
  const [dismissed, setDismissed] = useState(() => getCookie(SPONSOR_DISMISSED_COOKIE) === '1');

  if (dismissed) return null;

  const handleDismiss = () => {
    setCookie(SPONSOR_DISMISSED_COOKIE, '1');
    setDismissed(true);
  };

  return (
    <>
      <Grid size={{ xs: 12 }}>
        <Typography variant="overline" color="text.disabled">{localeMessages.sponsor_section_title}</Typography>
      </Grid>
      <Grid size={{ xs: 12 }}>
      <SectionBox sx={{ textAlign: 'center', position: 'relative' }}>
        <IconButton
          onClick={handleDismiss}
          aria-label={localeMessages.sponsor_dismiss_label}
          size="small"
          sx={{ position: 'absolute', top: 8, right: 8, color: 'text.disabled' }}
        >
          <CloseIcon fontSize="small" />
        </IconButton>
        <FavoriteIcon sx={{ color: GITHUB_SPONSOR_PINK, fontSize: 28, mb: 1 }} />
        <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>{localeMessages.sponsor_title}</Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5, maxWidth: 480, mx: 'auto' }}>
          {localeMessages.sponsor_description}
        </Typography>
        <Box sx={{ display: 'flex', gap: 1.5, justifyContent: 'center', flexWrap: 'wrap', mt: 2 }}>
          <Link
            href={SPONSOR_URL}
            target="_blank"
            rel="noopener noreferrer"
            underline="none"
            sx={(theme) => ({
              display: 'inline-flex', alignItems: 'center', gap: 0.75,
              fontSize: '0.85rem', fontWeight: 500,
              border: `1px solid ${theme.palette.border.main}`, borderRadius: 2, px: 2, py: 1,
            })}
          >
            <FavoriteIcon sx={{ fontSize: '1rem', color: GITHUB_SPONSOR_PINK }} />
            {localeMessages.sponsor_cta}
          </Link>
          <Link
            href={GITHUB_REPO_URL}
            target="_blank"
            rel="noopener noreferrer"
            underline="none"
            sx={(theme) => ({
              display: 'inline-flex', alignItems: 'center', gap: 0.75,
              fontSize: '0.85rem', fontWeight: 500,
              border: `1px solid ${theme.palette.border.main}`, borderRadius: 2, px: 2, py: 1,
            })}
          >
            <GitHubIcon sx={{ fontSize: '1rem', color: '#000' }} />
            {localeMessages.sponsor_star_cta}
          </Link>
        </Box>
        <Typography variant="caption" color="text.disabled" sx={{ display: 'block', mt: 2 }}>
          {localeMessages.sponsor_remove_note}{' '}
          <Link href={DASHBOARD_SECTIONS_DOCS_URL} target="_blank" rel="noopener noreferrer">
            {localeMessages.sponsor_docs_link_label}
          </Link>
        </Typography>
      </SectionBox>
      </Grid>
    </>
  )
}

function Dashboard() {
  const {
    localeMessages, apiBaseUrl: rawApiBaseUrl, platformBaseUrl: rawPlatformBaseUrl, greetingName, activeOrganizationName,
    dashboardSetup = {}, dashboardStats = {}, dashboardTasks = [], dashboardTasksHeading, dashboardCourses = [], availableFeatures = [],
    dashboardSections, dashboardCustomComponents = {}, isPlatformAdmin, isOrganizationAdmin: hasAdminRole, organizationLocked, userRole, organizationIsPublic, organizationPublicUrl,
  } = useAppContext();
  const apiBaseUrl = sanitizeEndpointUrl(rawApiBaseUrl);
  const platformBaseUrl = sanitizeUrl(rawPlatformBaseUrl);
  const [organizationId, setOrganizationId] = useState(null);
  const [jobHealth, setJobHealth] = useState(null);

  // Everything the dashboard offers an admin changes the organization.
  const isOrganizationAdmin = Boolean(hasAdminRole) && !organizationLocked;
  const newslettersEnabled = availableFeatures.includes('newsletters');
  const canAuthor = Boolean(userRole) && userRole !== 'viewer';
  // Newsletters are created on the organization page, which only its admins can open.
  const canCreateNewsletter = isOrganizationAdmin && newslettersEnabled && availableFeatures.includes('create_newsletter');

  useEffect(() => {
    // Job status is platform-admin only, so the delivery health card below is
    // too - skip the request entirely for everyone else.
    if (!isPlatformAdmin) {
      return;
    }
    apiClient.get(`${apiBaseUrl}/status/jobs/`)
      .then(data => setJobHealth(data.jobs?.deliver_contents?.job_health_status || null))
      .catch(() => {});
  }, [apiBaseUrl, isPlatformAdmin]);

  const orgScopedUrl = (tab) => organizationId
    ? `${platformBaseUrl}/organizations/${organizationId}/?tab=${tab}`
    : `${platformBaseUrl}/organizations/`;

  const publicProfileNotice = organizationIsPublic && organizationPublicUrl ? {
    text: localeMessages.organization_profile_public_notice,
    href: organizationPublicUrl,
    linkLabel: localeMessages.organization_profile_public_link_label,
  } : null;

  const nextCourseUrl = `${platformBaseUrl}/courses/${dashboardSetup.nextCourseId}/`;
  const launchSteps = [
    { key: 'course', done: Boolean(dashboardSetup.hasCourse), href: `${platformBaseUrl}/courses/?create=1` },
    { key: 'content', done: Boolean(dashboardSetup.hasPublishedContent), href: nextCourseUrl },
    { key: 'open', done: Boolean(dashboardSetup.hasOpenCourse), href: nextCourseUrl },
    { key: 'enrollment', done: Boolean(dashboardSetup.hasEnrollment), href: nextCourseUrl },
  ];
  const nextLaunchStep = launchSteps.find((step) => !step.done);
  // Each step builds on the one before it, so only the next one has a button.
  const launchItems = launchSteps.map((step) => ({
    ...step,
    title: localeMessages[`setup_${step.key}_title`],
    description: localeMessages[`setup_${step.key}_description`],
    cta: localeMessages[`setup_${step.key}_cta`],
    href: step === nextLaunchStep ? step.href : null,
  }));

  const setupItems = [
    {
      key: 'team',
      done: Boolean(dashboardSetup.hasTeam),
      title: localeMessages.setup_team_title,
      description: localeMessages.setup_team_description,
      cta: localeMessages.setup_team_cta,
      href: orgScopedUrl('members'),
    },
    {
      key: 'profile',
      done: Boolean(dashboardSetup.profileComplete),
      title: localeMessages.setup_profile_title,
      description: localeMessages.setup_profile_description,
      cta: localeMessages.setup_profile_cta,
      href: orgScopedUrl('general_info'),
      notice: publicProfileNotice,
    },
    ...(canCreateNewsletter ? [{
      key: 'newsletter',
      done: Boolean(dashboardSetup.newsletterConfigured),
      title: localeMessages.setup_newsletter_title,
      description: localeMessages.setup_newsletter_description,
      cta: localeMessages.setup_newsletter_cta,
      href: orgScopedUrl('newsletters'),
    }] : []),
  ];

  const hasActiveCourses = Number(dashboardStats.activeCourses) > 0;
  const hasNewsletterSubscribers = newslettersEnabled && Number(dashboardStats.newsletterSubscribers) > 0;

  const statCards = [
    hasActiveCourses && { key: 'courses', label: localeMessages.stat_active_courses, value: dashboardStats.activeCourses },
    hasActiveCourses && {
      key: 'learners', label: localeMessages.stat_enrolled_learners, value: dashboardStats.enrolledLearners,
      detail: dashboardStats.newLearnersThisWeek > 0 && localeMessages.stat_new_learners.replace('COUNT', dashboardStats.newLearnersThisWeek),
    },
    hasNewsletterSubscribers && { key: 'subscribers', label: localeMessages.stat_newsletter_subscribers, value: dashboardStats.newsletterSubscribers },
    hasActiveCourses && jobHealth && {
      key: 'health',
      label: localeMessages.stat_content_delivery_health,
      statusLabel: localeMessages[`content_delivery_${jobHealth}`] || jobHealth,
      health: jobHealth,
      isHealth: true,
    },
  ].filter(Boolean);

  const greetingText = greetingName
    ? localeMessages.welcome_back_name.replace('NAME', greetingName)
    : localeMessages.welcome_back;

  const sections = dashboardSections?.length ? dashboardSections : DEFAULT_SECTIONS;

  const showWelcome = canAuthor && !dashboardSetup.hasCourse && sections.includes('setup_progress');

  const taskUrl = ({ kind, courseId }) => ({
    review: `${platformBaseUrl}/courses/${courseId}/?tab=submitted_assignments`,
    unconfirmed: `${platformBaseUrl}/learners/?status=unverified`,
    ready_course: `${platformBaseUrl}/courses/${courseId}/`,
  })[kind];

  const renderSection = (sectionKey) => {
    if (sectionKey.startsWith(CUSTOM_COMPONENT_PREFIX)) {
      const name = sectionKey.slice(CUSTOM_COMPONENT_PREFIX.length);
      return <CustomComponentSection key={sectionKey} component={dashboardCustomComponents[name]} />;
    }
    switch (sectionKey) {
      case 'setup_progress':
        return showWelcome ? (
          <WelcomeSection
            key={sectionKey}
            localeMessages={localeMessages}
            greetingName={greetingName}
            organizationName={activeOrganizationName}
            launchItems={launchItems}
            setupItems={isOrganizationAdmin ? setupItems : []}
          />
        ) : (
          <Fragment key={sectionKey}>
            {canAuthor && (
              <ChecklistCard
                localeMessages={localeMessages}
                title={localeMessages.launch_checklist_title}
                items={launchItems}
                highlightNext
              />
            )}
            {isOrganizationAdmin && (
              <ChecklistCard
                localeMessages={localeMessages}
                title={localeMessages.setup_checklist_title}
                items={setupItems}
              />
            )}
          </Fragment>
        );
      case 'needs_attention':
        return <NeedsAttentionSection key={sectionKey} localeMessages={localeMessages} tasks={dashboardTasks} taskUrl={taskUrl} />;
      case 'courses':
        return <CoursesSection key={sectionKey} localeMessages={localeMessages} courses={dashboardCourses} platformBaseUrl={platformBaseUrl} canAuthor={canAuthor} />;
      case 'overview':
        return <OverviewSection key={sectionKey} localeMessages={localeMessages} statCards={statCards} />;
      case 'quick_actions':
        // The welcome section already offers the one action that makes sense without a course.
        return showWelcome ? null : (
          <QuickActionsSection
            key={sectionKey}
            localeMessages={localeMessages}
            platformBaseUrl={platformBaseUrl}
            canAuthor={canAuthor}
            canCreateNewsletter={canCreateNewsletter}
            orgScopedUrl={orgScopedUrl}
          />
        );
      case 'sponsor':
        return <SponsorSection key={sectionKey} localeMessages={localeMessages} />;
      default:
        return null;
    }
  };

  return (
    <Base breadCrumbList={[]} organizationIdRefreshCallback={setOrganizationId}>
      <Grid size={{ xs: 12 }} sx={{ py: 2, pl: { xs: 1.5, sm: 2 }, pr: { xs: 1.5 } }}>
        <Grid container spacing={3}>

          {!showWelcome && (
            <Grid size={{ xs: 12 }}>
              <Typography variant="h4" component="h1" sx={{ fontWeight: 600 }}>{greetingText}</Typography>
              {dashboardTasks.length > 0 ? (
                <Typography variant="body1" color="text.secondary">{dashboardTasksHeading}</Typography>
              ) : activeOrganizationName && (
                <Typography variant="body1" color="text.secondary">
                  {localeMessages.dashboard_subtitle.replace('ORGANIZATION_NAME', activeOrganizationName)}
                </Typography>
              )}
            </Grid>
          )}

          {sections.map(renderSection)}

        </Grid>
      </Grid>
    </Base>
  )
}

export default Dashboard;

render({children: <Dashboard />});
