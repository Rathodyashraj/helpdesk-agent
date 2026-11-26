"""RAG tool used by the policy agent (and by the single agent)."""
from helpdesk.rag.store import search


def search_policy_documents(query: str) -> dict:
    """Searches the institute's official documents: academic regulations (registration,
    credit limits, attendance, grading, CGPA, probation, degree requirements, honours,
    minor), examination rules (make-up exams, re-evaluation, malpractice, summer term)
    and the B.Tech CSE curriculum (courses, credits, prerequisites, electives, project).

    Args:
        query: The student's question or the key terms to look up, e.g. "minimum attendance".

    Returns:
        dict with 'status' and 'results'. Each result has a 'citation' (e.g.
        "[academic_regulations.md §2.1]"), the 'section' title and the section 'text'.
        Cite the 'citation' string of every result you use in your answer.
    """
    try:
        hits = search(query)
    except Exception as exc:  # e.g. Ollama not running or index not built
        return {"status": "error", "error_message": str(exc)}
    return {"status": "success", "results": hits}
