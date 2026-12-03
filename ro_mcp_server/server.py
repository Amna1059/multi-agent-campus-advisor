"""RO MCP server: gives agents tools over the RO documents (Course Memo + Student Handbook)."""
from mcp.server.mcpserver import MCPServer   # mcp 2.x (FastMCP was renamed)

from pathlib import Path

import memo

# We will build this file together, step by step.

mcp = MCPServer("ro-copy")

# Read the Course Memo from the local file ONCE, when the server starts.
# refresh_course_memo (below) downloads a new copy from the RO portal and reloads it.
COURSES, REQUISITES = memo.load_memo()

# The handbook as an OKF bundle (concept pages written from the Student Handbook PDF)
BUNDLE = Path(__file__).parent / "okf_bundle"


@mcp.tool()
def ping(name: str) -> str:
    """Say hello. Used only to test the server."""
    return f"Hello {name}, the RO server is working."

@mcp.tool()
def list_offered_courses(subject: str = "") -> str:
    """List the courses offered this semester, one line per course.
    Use when a student asks what courses are offered. Optional subject filter, e.g. 'CS' or 'ACCT'."""
    seen = set()
    lines = []
    for row in COURSES:
        code = f'{row["subj area"]} {row["catalog"]}'
        if subject and row["subj area"].upper() != subject.upper():
            continue                     # not the subject they asked for
        if code in seen:
            continue                     # same course, another section
        seen.add(code)
        lines.append(f'{code} | {row["course title"]} | {row["total credits"]} credits')

    if not lines:
        return f"NO COURSES FOUND for subject '{subject}'."
    return "\n".join(lines)


@mcp.tool()
def get_course(code: str) -> str:
    """Details of one course: title, credits, description, sections offered, and prerequisites.
    Use when a student asks about a specific course. code like 'ACCT 370' or 'CS 202'."""
    parts = code.upper().split()
    if len(parts) != 2:
        return f"INVALID CODE: '{code}'. Use the form 'CS 202'."
    subject, catalog = parts

    sections = [row for row in COURSES if row["subj area"] == subject and row["catalog"] == catalog]
    if not sections:
        return f"NOT FOUND: {subject} {catalog} is not offered this semester."

    first = sections[0]                               # title/credits/description repeat on every section row
    section_lines = [f'  {s["section"]} ({s["component"]}, cap {s["class cap"]})' for s in sections]

    return "\n".join([
        f'{subject} {catalog} | {first["course title"]} | {first["total credits"]} credits',
        f'Description: {first["course description"]}',
        f'Prerequisites: {memo.requisites_as_text(REQUISITES, subject, catalog)}',
        "Sections:",
        *section_lines,
    ])


@mcp.tool()
def check_eligibility(code: str, completed: list[str], level: str) -> str:
    """Check if a student meets a course's requisites (prerequisites, anti-requisites, academic level).
    Use when a student asks if they can take a course.
    code: e.g. 'ACCT 370'. completed: courses already passed, e.g. ['ACCT 100', 'ACCT 220'].
    level: Freshman, Sophomore, Junior, Senior or Graduate."""
    parts = code.upper().split()
    if len(parts) != 2:
        return f"INVALID CODE: '{code}'. Use the form 'CS 202'."
    subject = parts[0]
    catalog = parts[1]

    # Is this course offered this semester?
    offered = False
    for row in COURSES:
        if row["subj area"] == subject and row["catalog"] == catalog:
            offered = True
            break                                  # found it, stop looking
    if not offered:
        return f"NOT FOUND: {subject} {catalog} is not offered this semester."

    eligible, reasons = memo.check(REQUISITES, subject, catalog, completed, level)
    rule = memo.requisites_as_text(REQUISITES, subject, catalog)
    if eligible:
        return f"ELIGIBLE for {subject} {catalog}. Requisites: {rule}"
    return f"NOT ELIGIBLE for {subject} {catalog}. Missing: {'; '.join(reasons)}. Requisites: {rule}"


@mcp.tool()
async def refresh_course_memo(semester: str = "Fall 2026") -> str:
    """Download the latest Course Memo from the official LUMS RO portal.
    semester: e.g. 'Fall 2026' or 'Spring 2027'.
    Opens a browser window; the STUDENT logs in there themselves (never ask for their password).
    Use ONLY when the student asks for the latest/updated Course Memo. Takes up to a few minutes."""
    global COURSES, REQUISITES
    import portal        # imported here so the other tools still work if Playwright is not installed
    result = await portal.download_memo_from_portal(semester)
    if result.startswith("DOWNLOADED"):
        COURSES, REQUISITES = memo.load_memo()       # the course tools now use the new file
    return result


@mcp.tool()
def course_memo_version() -> str:
    """When the Course Memo the course tools use was last saved. Use to tell the student which version you used."""
    return f"Course Memo copy saved on {memo.memo_version()}."


# ---------------- Student Handbook (OKF bundle) ----------------

@mcp.tool()
def okf_index() -> str:
    """List the Student Handbook topics (policies, grading, degree rules) with a one-line description each.
    Call this FIRST for any question about university rules or policies, then open the right page with okf_read."""
    index_file = BUNDLE / "index.md"
    if not index_file.exists():
        return "NOT FOUND: the handbook index is missing."
    return index_file.read_text(encoding="utf-8")


@mcp.tool()
def okf_read(concept_id: str) -> str:
    """Read one Student Handbook page. concept_id is the link path from okf_index without '.md',
    e.g. 'handbook/10-pre-requisites'. Answer only from pages you have read, and cite the source shown in the page."""
    concept_id = concept_id.strip().removesuffix(".md")
    page = (BUNDLE / f"{concept_id}.md").resolve()

    # Safety: only files inside the bundle (blocks tricks like '../../server')
    if not page.is_relative_to(BUNDLE.resolve()):
        return f"NOT ALLOWED: '{concept_id}' is outside the handbook."
    if not page.exists():
        return f"NOT FOUND: no handbook page '{concept_id}'. Call okf_index to see the available pages."
    return page.read_text(encoding="utf-8")


if __name__ == "__main__":
    mcp.run()