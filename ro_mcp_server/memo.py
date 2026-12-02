"""Course Memo: read it from the local file, check prerequisites.
The file is refreshed from the real RO portal by portal.py (after the student logs in).
Plain Python, no MCP here, so we can test it on its own."""
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

MEMO_FILE = Path(__file__).parent / "data" / "fall_2026_course_memo.xlsx"


def read_sheet(workbook, sheet_name):
    """Return the sheet as a list of dicts: [{"subj area": "ACCT", "catalog": "370", ...}, ...]"""
    ws = workbook[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    header = [" ".join(str(h).split()).lower() for h in rows[0]]   # "Subj Area " -> "subj area"
    result = []
    for row in rows[1:]:
        values = []
        for cell in row:
            if cell is None:
                text = ""
            else:
                text = str(cell).strip()
                if text.endswith(".0"):      # Excel may store 100 as 100.0
                    text = text[:-2]
            values.append(text)
        if any(values):                      # skip completely empty rows
            result.append(dict(zip(header, values)))
    return result


def load_memo(path=MEMO_FILE):
    """Read both sheets of the memo file. Returns (course_rows, requisite_rows)."""
    if not Path(path).exists():
        raise RuntimeError(f"Course Memo not found at {path}. Put a copy there or run refresh_course_memo.")
    workbook = load_workbook(path, read_only=True)
    courses = read_sheet(workbook, "Courses")
    requisites = read_sheet(workbook, "Requisites")
    workbook.close()
    return courses, requisites


def memo_version(path=MEMO_FILE):
    """When the local memo file was last saved, e.g. '01 Dec 2026, 16:23'."""
    return datetime.fromtimestamp(Path(path).stat().st_mtime).strftime("%d %b %Y, %H:%M")


def get_course_requisites(requisites, subject, catalog):
    """Return the Requisites-sheet rows of one course, sorted by Sequence."""
    rows = []
    for row in requisites:
        if row["subj area"] == subject and row["catalog"] == catalog:
            rows.append(row)
    rows.sort(key=lambda r: int(r["sequence"] or 0))
    return rows

def describe(row):
    """What one requisite row asks for, in words."""
    kind = row["requisite type"]
    course = f'{row["req subject area"]} {row["req catalog"]}'
    if kind == "Condition":
        return f'Level = {row["condition data"]}'
    if kind == "Anti-Requisite":
        return f"NOT taken {course}"
    return course                                  # Pre-Requisite


def requisites_as_text(requisites, subject, catalog):
    """A course's requisite rows as one readable line."""
    words = []
    for row in get_course_requisites(requisites, subject, catalog):
        if row["requisite type"] in ("N/A", "Equivalent"):
            continue                               # nothing to meet
        if row["bracket start"] == "{":
            words.append("(")
        words.append(describe(row))
        if row["bracket end"] == "}":
            words.append(")")
        if row["cnctr"]:
            words.append(row["cnctr"])

    if words and words[-1] in ("AND", "OR"):
        words.pop()                                # nothing comes after the last connector
    if not words:
        return "None"
    return " ".join(words)


def row_is_met(row, completed, level):
    """Does the student meet this ONE row? Returns True or False."""
    kind = row["requisite type"]
    course = f'{row["req subject area"]} {row["req catalog"]}'
    if kind == "Condition":
        return row["condition data"].lower() == level.lower()
    if kind == "Anti-Requisite":
        return course not in completed
    return course in completed                     # Pre-Requisite


def make_groups(rows):
    """Split a course's rows into groups.
    Rows inside { } form one group; a row outside brackets is a group on its own.
    ACCT 370 -> [ [ACCT 100, ACCT 130],  [ACCT 220, ACCT 221],  [Senior] ]"""
    groups = []
    inside = False
    for row in rows:
        if row["requisite type"] in ("N/A", "Equivalent"):
            continue                          # not a requirement
        if row["bracket start"] == "{" or not inside:
            groups.append([])                 # start a new group
        groups[-1].append(row)
        if row["bracket start"] == "{":
            inside = True
        if row["bracket end"] == "}":
            inside = False
    return groups


def check(requisites, subject, catalog, completed, level):
    """Is the student eligible for this course?
    completed: e.g. ["ACCT 100", "ACCT 130"]   level: e.g. "Senior"
    Returns (eligible, reasons). reasons = the groups the student does not meet."""
    cleaned = []
    for course in completed:
        cleaned.append(course.upper().strip())    # " acct 100" -> "ACCT 100"
    completed = cleaned

    rows = get_course_requisites(requisites, subject, catalog)
    reasons = []

    for group in make_groups(rows):
        # 1. Does this box use OR? (look at every row except the last one)
        uses_or = False
        for row in group[:-1]:
            if row["cnctr"] == "OR":
                uses_or = True

        # 2. Which rows of this box does the student meet / miss?
        met_count = 0
        missing = []
        for row in group:
            if row_is_met(row, completed, level):
                met_count = met_count + 1
            else:
                missing.append(describe(row))

        # 3. Is the box ticked?
        if uses_or:
            box_ok = met_count >= 1               # OR box: one is enough
        else:
            box_ok = len(missing) == 0            # AND box: nothing may be missing

        # 4. If not, remember what is missing
        if not box_ok:
            if uses_or:
                reasons.append(" or ".join(missing))
            else:
                reasons.append(", ".join(missing))

    # The groups are joined by AND, so every group must pass.
    eligible = len(reasons) == 0
    return eligible, reasons
