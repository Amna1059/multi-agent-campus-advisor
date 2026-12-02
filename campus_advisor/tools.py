from langchain_core.tools import tool


import json
from pathlib import Path

from langchain_core.tools import tool

DATA_FILE = Path(__file__).parent / "data" / "faculty.json"


@tool
def list_faculty(department: str = "Computer Science") -> str:
    """List the faculty of a LUMS department with their role, research interests
    and official profile link. Use it to match a student's interests (e.g. "machine
    learning") to instructors, or to look up one instructor by name."""

    # 1. open the file and load all faculty into a list
    file = open(DATA_FILE, encoding="utf-8")
    faculty = json.load(file)
    file.close()

    # 2. go through each person and keep only the ones in this department
    result = ""
    for person in faculty:
        if person["department"].lower() == department.lower():

            # turn the list of interests into one line of text
            if len(person["research_interests"]) == 0:
                interests = "not listed on profile"
            else:
                interests = ""
                for topic in person["research_interests"]:
                    interests = interests + topic + ", "

            # add one line for this person
            result = result + person["name"] + " | " + person["role"] + " | interests: " + interests + " | " + person["source"] + "\n"

    # 3. if nobody was found, say so
    if result == "":
        return "NOT FOUND: no faculty data for department " + department
    else:
        return result

# TODO (optional): a tool that fills the petition form, e.g. fill_petition_form(fields: dict) -> str
