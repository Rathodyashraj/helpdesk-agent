"""Timetable tools used by the schedule agent (and by the single agent)."""
from helpdesk.tools import data

SOURCE = "[timetable: courses.csv, slots.csv]"


def _meetings_for_course(course: dict) -> list[dict]:
    meetings = []
    for kind, slot in (("lecture", course["lecture_slot"]), ("lab", course["lab_slot"])):
        if not slot:
            continue
        for m in data.slot_meetings(slot):
            meetings.append({"type": kind, "slot": slot, "day": m["day"],
                             "start_time": m["start_time"], "end_time": m["end_time"]})
    return meetings


def get_course_schedule(course: str) -> dict:
    """Returns the time table of a course: its lecture slot, lab slot, the days and times
    of every class, the room, credits and the instructor.

    Args:
        course: Course code (e.g. "CS301") or course name (e.g. "Operating Systems").

    Returns:
        dict with 'status', the schedule details and 'citation' to cite in the answer.
    """
    c = data.find_course(course)
    if not c:
        return {"status": "not_found",
                "error_message": f"No course matching '{course}' is offered in the current time table."}
    inst = data.instructors().get(c["instructor_id"], {})
    return {
        "status": "success",
        "course_code": c["course_code"], "course_name": c["course_name"],
        "credits": c["credits"], "semester": c["semester"],
        "lecture_slot": c["lecture_slot"], "lab_slot": c["lab_slot"] or "none",
        "room": c["room"], "instructor": inst.get("name", "unknown"),
        "classes": _meetings_for_course(c),
        "citation": SOURCE,
    }


def get_slot_timings(slot: str) -> dict:
    """Returns the days and times at which a time-table slot (A-H lecture slots, L1-L3 lab
    slots) meets, and the courses scheduled in that slot.

    Args:
        slot: Slot name, e.g. "A", "F" or "L2".

    Returns:
        dict with 'status', 'meetings', 'courses_in_slot' and 'citation'.
    """
    meetings = data.slot_meetings(slot)
    if not meetings:
        return {"status": "not_found", "error_message": f"There is no slot named '{slot}'."}
    s = slot.strip().upper()
    in_slot = [f'{c["course_code"]} {c["course_name"]}' for c in data.courses()
               if c["lecture_slot"].upper() == s or c["lab_slot"].upper() == s]
    return {
        "status": "success", "slot": s,
        "meetings": [{"day": m["day"], "start_time": m["start_time"], "end_time": m["end_time"],
                      "type": m["type"]} for m in meetings],
        "courses_in_slot": in_slot,
        "citation": SOURCE,
    }


def get_classes_on_day(day: str) -> dict:
    """Lists all classes held on a given weekday, sorted by start time.

    Args:
        day: Day of the week, e.g. "Monday" or "Tue".

    Returns:
        dict with 'status', 'classes' (course, slot, type, start/end time, room) and 'citation'.
    """
    d = data.normalise_day(day)
    if not d:
        return {"status": "error", "error_message": f"'{day}' is not a valid day."}
    rows = []
    for c in data.courses():
        for m in _meetings_for_course(c):
            if m["day"] == d:
                rows.append({"course": f'{c["course_code"]} {c["course_name"]}', "slot": m["slot"],
                             "type": m["type"], "start_time": m["start_time"],
                             "end_time": m["end_time"], "room": c["room"]})
    rows.sort(key=lambda r: r["start_time"])
    return {"status": "success", "day": d, "classes": rows, "citation": SOURCE}


def check_timetable_clash(course_codes: list[str]) -> dict:
    """Checks whether two or more courses clash in the time table (overlapping class times).

    Args:
        course_codes: List of course codes or names, e.g. ["CS303", "CS412"].

    Returns:
        dict with 'status', 'has_clash', the list of 'clashes' and 'citation'.
    """
    found, missing = [], []
    for q in course_codes:
        c = data.find_course(q)
        (found.append(c) if c else missing.append(q))
    if missing:
        return {"status": "not_found", "error_message": f"Courses not in time table: {missing}"}

    def overlap(a, b):
        return a["day"] == b["day"] and a["start_time"] < b["end_time"] and b["start_time"] < a["end_time"]

    clashes = []
    for i in range(len(found)):
        for j in range(i + 1, len(found)):
            for ma in _meetings_for_course(found[i]):
                for mb in _meetings_for_course(found[j]):
                    if overlap(ma, mb):
                        clashes.append({
                            "courses": [found[i]["course_code"], found[j]["course_code"]],
                            "day": ma["day"],
                            "times": [f'{ma["start_time"]}-{ma["end_time"]}', f'{mb["start_time"]}-{mb["end_time"]}'],
                        })
    return {"status": "success", "has_clash": bool(clashes), "clashes": clashes, "citation": SOURCE}
