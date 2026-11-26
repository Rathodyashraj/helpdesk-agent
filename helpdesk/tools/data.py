"""Loads the structured timetable / instructor data and resolves course or instructor names."""
import csv
import re
from functools import lru_cache

from helpdesk import config

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _read(path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@lru_cache(maxsize=1)
def courses() -> list[dict]:
    return _read(config.COURSES_CSV)


@lru_cache(maxsize=1)
def slots() -> list[dict]:
    return _read(config.SLOTS_CSV)


@lru_cache(maxsize=1)
def instructors() -> dict[str, dict]:
    return {row["instructor_id"]: row for row in _read(config.INSTRUCTORS_CSV)}


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).strip()


def find_course(query: str) -> dict | None:
    """Match by course code (e.g. 'CS 301', 'cs301') or by (part of) the course name."""
    q = _norm(query).replace(" ", "")
    for c in courses():
        if c["course_code"].lower() == q:
            return c
    qn = _norm(query)
    for c in courses():
        name = _norm(c["course_name"])
        if qn and (qn in name or name in qn):
            return c
    return None


def find_instructor(query: str) -> dict | None:
    qn = _norm(query).replace("dr ", "").strip()
    for inst in instructors().values():
        name = _norm(inst["name"]).replace("dr ", "").strip()
        if qn and (qn in name or name in qn or qn.split()[-1] == name.split()[-1]):
            return inst
    return None


def slot_meetings(slot: str) -> list[dict]:
    return [s for s in slots() if s["slot"].upper() == slot.strip().upper()]


def normalise_day(day: str) -> str | None:
    d = day.strip().lower()
    for full in DAYS:
        if full.lower().startswith(d[:3]):
            return full
    return None
