import enum


class DashboardSection(enum.StrEnum):
    SETUP_PROGRESS = "setup_progress"
    NEEDS_ATTENTION = "needs_attention"
    OVERVIEW = "overview"
    COURSES = "courses"
    QUICK_ACTIONS = "quick_actions"
    SPONSOR = "sponsor"
    CUSTOM_COMPONENT = "custom_component"
