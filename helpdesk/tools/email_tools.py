"""Instructor contact lookup and e-mail drafting, used by the email agent (and the single agent)."""
from helpdesk.tools import data

SOURCE = "[directory: instructors.csv, courses.csv]"


def get_instructor_contact(query: str) -> dict:
    """Finds an instructor's contact details (name, e-mail, office, office hours) and the
    courses they teach.

    Args:
        query: A course code (e.g. "CS303"), a course name (e.g. "Computer Networks")
            or the instructor's name (e.g. "Dr. Meera Nair").

    Returns:
        dict with 'status', the instructor's details and 'citation'.
    """
    course = data.find_course(query)
    inst = data.instructors().get(course["instructor_id"]) if course else data.find_instructor(query)
    if not inst:
        return {"status": "not_found",
                "error_message": f"No instructor or course matching '{query}' was found in the directory."}
    taught = [f'{c["course_code"]} {c["course_name"]}' for c in data.courses()
              if c["instructor_id"] == inst["instructor_id"]]
    return {
        "status": "success",
        "name": inst["name"], "designation": inst["designation"], "department": inst["department"],
        "email": inst["email"], "office": inst["office"], "office_hours": inst["office_hours"],
        "courses_taught": taught,
        "citation": SOURCE,
    }


def draft_email(recipient_name: str, recipient_email: str, subject: str, body: str,
                sender_name: str = "[Your Name]", sender_roll_number: str = "[Your Roll Number]") -> dict:
    """Formats a polite e-mail draft to an instructor. The e-mail is NOT sent; the draft is
    returned so the student can review and send it.

    Args:
        recipient_name: Instructor's name, e.g. "Dr. Neha Kulkarni".
        recipient_email: Instructor's e-mail address from get_instructor_contact.
        subject: Subject line of the e-mail.
        body: The main message (1-3 short paragraphs) written for the student's request.
        sender_name: Student's name, if known.
        sender_roll_number: Student's roll number, if known.

    Returns:
        dict with 'status' and the formatted 'email_draft'.
    """
    draft = (
        f"To: {recipient_email}\n"
        f"Subject: {subject}\n\n"
        f"Dear {recipient_name},\n\n"
        f"{body.strip()}\n\n"
        f"Thank you for your time.\n\n"
        f"Regards,\n{sender_name}\n{sender_roll_number}"
    )
    return {"status": "success", "email_draft": draft, "note": "Draft only - not sent."}
