from helpdesk.tools.email_tools import draft_email, get_instructor_contact
from helpdesk.tools.policy_tools import search_policy_documents
from helpdesk.tools.schedule_tools import (check_timetable_clash, get_classes_on_day,
                                           get_course_schedule, get_slot_timings)

POLICY_TOOLS = [search_policy_documents]
SCHEDULE_TOOLS = [get_course_schedule, get_slot_timings, get_classes_on_day, check_timetable_clash]
EMAIL_TOOLS = [get_instructor_contact, draft_email]
ALL_TOOLS = POLICY_TOOLS + SCHEDULE_TOOLS + EMAIL_TOOLS
