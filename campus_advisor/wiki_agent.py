import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()                                   # API key and endpoint from .env

from langchain.chat_models import init_chat_model
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from deepagents.middleware.filesystem import FilesystemPermission

model = init_chat_model(
    "openai:gpt-5-mini",
    base_url=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
)

WIKI = Path(__file__).parent.parent / "ro_mcp_server" / "okf_bundle"

backend = FilesystemBackend(root_dir=WIKI, virtual_mode=True)

permissions = [
    FilesystemPermission(operations=["write"], paths=["/raw/**"], mode="deny"),
]

WIKI_PROMPT = f"""You maintain a wiki about the LUMS Student Handbook.

Source files:
- /raw/01.txt to /raw/28.txt hold the handbook text, one section per file.
- Lines like [PDF page 25] show which PDF page the text below them is on.
- You may read /raw/ but never change it.

Your job: when asked about a raw file, write ONE wiki page for it in /handbook/.
File name: section number + short title, e.g. /handbook/10-pre-requisites.md

Every page starts with this header:
---
type: Policy
title: <section title>
description: <one sentence on what the section covers>
tags: [<3 to 6 short tags>]
status: draft
sources:
  - id: lums-handbook-2025-26
    title: LUMS Undergraduate Student Handbook 2025-26, section <N> <section title>, PDF pages <X-Y>
generated:
  at: {date.today()}
  by: wiki_agent.py
---
# <section title>

Then write the page body in Markdown:
- Short headings and bullet points so a student can find a rule fast.
- Copy rules, numbers, grades, deadlines and limits WORD FOR WORD.
- Never add anything that is not in the raw file. No guessing, no outside knowledge.
- If something is unclear in the raw text, write "(unclear in handbook)" instead of guessing.
- Join lines that the PDF broke in the middle of a sentence or word.

Page numbers: take them ONLY from the [PDF page N] lines in the raw file. Never guess them.

After writing the page:
1. Update /index.md with one line for the page:
   * [Title](handbook/file-name.md) - description
   If a line for the same topic is already there, replace that line with yours.
   Otherwise add your line under the heading that fits best (e.g. "## Policies", "## Grading").
   Never remove lines about other topics.
2. Add a new entry at the top of /log.md, right under "# Log":
   ## {date.today()}
   * **Created** handbook/file-name from section N, PDF pages X-Y.
"""

agent = create_deep_agent(
    model=model,
    system_prompt=WIKI_PROMPT,
    backend=backend,
    permissions=permissions,
)

for number in range(1, 29):
    raw_file = f"/raw/{number:02d}.txt"                 # /raw/01.txt ... /raw/28.txt

    # skip sections that already have a page
    if list((WIKI / "handbook").glob(f"{number:02d}-*.md")):
        print("Already done:", raw_file)
        continue

    print("Writing page for", raw_file)
    try:
        agent.invoke({
            "messages": [{"role": "user", "content": f"Write the wiki page for {raw_file}"}]
        })
    except Exception as error:
        print("  Failed:", error)                      # run the script again later to retry it
print("Done")

result = agent.invoke({
    "messages": [{"role": "user", "content": "Write the wiki page for /raw/10.txt"}]
})
print(result["messages"][-1].content)