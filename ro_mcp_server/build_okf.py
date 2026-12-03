"""Build the Student Handbook OKF pages from the official PDF."""
import re
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

import handbook

BUNDLE = Path(__file__).parent / "okf_bundle"
OUT_DIR = BUNDLE / "handbook"

# 1. Download the handbook (public link, no login)
pdf_bytes, last_modified = handbook.download_handbook()

# 2. Read the text of every page into a list
reader = PdfReader(BytesIO(pdf_bytes))
pages = []
for page in reader.pages:
    pages.append(page.extract_text() or "")
# 3. Cut the text into the numbered sections (1 to 28)
HEADING = re.compile(r"^(\d+)\. +([A-Z].*)$")     # e.g. "10. Pre-Requisites of Courses"

sections = []
next_number = 1          # the section number we expect next
stop = False

for page_number, text in enumerate(pages, start=1):
    if sections:
        sections[-1]["text"] += f"\n[PDF page {page_number}]\n"   # so the agent can cite pages

    for line in text.splitlines():
        line = line.strip()

        # Stop when the school chapters begin, e.g. "SULEMAN DAWOOD SCHOOL OF BUSINESS (SDSB)"
        if next_number > 20 and line.isupper() and "SCHOOL" in line:
            stop = True
            break

        match = HEADING.match(line)
        if match and int(match.group(1)) == next_number and not line[-1].isdigit():
            sections.append({"number": next_number, "title": match.group(2), "text": f"[PDF page {page_number}]\n"})   # page where the section starts
            next_number += 1
        elif sections:
            sections[-1]["text"] += line + "\n"

    if stop:
        break

print("Sections found:", len(sections))
# 4. Save each section as a text file for the agent to read
RAW_DIR = BUNDLE / "raw"
RAW_DIR.mkdir(exist_ok=True)

for s in sections:
    file = RAW_DIR / f"{s['number']:02d}.txt"            # 01.txt, 02.txt ... 28.txt
    file.write_text(f"{s['number']}. {s['title']}\n\n{s['text']}", encoding="utf-8")

print("Saved", len(sections), "sections to", RAW_DIR)