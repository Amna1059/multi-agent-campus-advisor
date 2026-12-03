# Multi-Agent Campus Advisor

A multi-agent academic advisor for LUMS students. A supervisor agent talks to the student and hands focused work to specialist subagents. Course and policy questions are answered from the university's own documents, the **Course Memo** and the **Student Handbook**, served through a custom **MCP server**.

![Architecture](campus_advisor_architecture.png)

## What it can do

- **Course questions:** which courses are offered this semester, a course's description, credits, sections and prerequisites.
- **Eligibility checks:** "I've done ACCT 100 and ACCT 220 and I'm a Senior. Can I take ACCT 370?" The agent checks prerequisites, anti-requisites and academic level against the Course Memo.
- **Policy questions:** credit load, add/drop, withdrawals, repeats, probation, honours and other university rules, answered from Student Handbook pages with section and page citations.
- **Petition help:** for a make-up petition after a death in the immediate family, checks the handbook rule (who counts, one-week deadline) and drafts the petition. It never says a petition will be approved.
- **Instructor matching:** finds faculty whose research interests match the student's.
- **Live Course Memo download:** fetches the latest Course Memo from the official LUMS RO portal after the student logs in themselves.
- **Per-student memory:** remembers lasting facts (major, batch, preferences) per student ID.

## How it works

```
Student
  │
  ▼
Supervisor agent (plans with a to-do list, delegates, writes the final answer)
  ├── instructor_profile subagent ── list_faculty tool (faculty.json)
  ├── petition subagent ─────────── okf_index / okf_read (handbook rules) + letter template
  └── academic_planning subagent ─── RO MCP server (stdio)
                                        ├── Course Memo (.xlsx)
                                        ├── Student Handbook (OKF pages)
                                        └── RO portal download (Chrome + Playwright)
```

- **Supervisor** (`campus_advisor/agent.py`): built with `deepagents` on LangGraph. It plans multi-step requests, sends each subagent a self-contained assignment, and combines the results into one short answer. It never invents facts and never handles passwords.
- **Subagents:** `instructor_profile` uses a local Python tool. `academic_planning` uses the tools of the RO MCP server. `petition` uses only the two handbook tools, reads its checklist and letter layout from `workspace/rules/petition_rules.md`, and writes drafts to `workspace/drafts/`.
- **RO MCP server** (`ro_mcp_server/server.py`): started by the agent as a subprocess over stdio.

| Tool | What it does |
|---|---|
| `list_offered_courses` | Courses in this semester's Course Memo, optionally by subject |
| `get_course` | Title, credits, description, sections and prerequisites of one course |
| `check_eligibility` | Checks a student against a course's requisites |
| `course_memo_version` | When the Course Memo copy in use was saved |
| `refresh_course_memo` | Downloads the latest Course Memo from the RO portal |
| `okf_index`, `okf_read` | Student Handbook topics and pages (path-checked, read-only) |

### Student Handbook wiki (agent-maintained)

The handbook is turned into a small wiki that the agents read, instead of searching the PDF.

1. `ro_mcp_server/build_okf.py` downloads the public handbook PDF and cuts it into its 28 university sections, `okf_bundle/raw/01.txt` to `28.txt`, with PDF page markers. Plain code, no AI, so the raw text is exact.
2. `campus_advisor/wiki_agent.py` is a separate agent that reads each raw section and writes one wiki page in `okf_bundle/handbook/`, with a header (title, tags, source section and PDF pages) and the rules copied word for word. It may read `raw/` but cannot change it.
3. The advisor uses `okf_index` to pick a page and `okf_read` to open it, then cites section and page.

Run again only when the handbook changes: `python build_okf.py`, then `python wiki_agent.py`.

### Getting the Course Memo from the RO portal

The RO portal is an on-campus SharePoint site that logs in with **NTLM** (Windows login). It has no login page: the browser itself shows a username and password popup. So `ro_mcp_server/portal.py`:

1. Starts the student's installed **Chrome** with a temporary, empty profile and remote debugging on a free local port.
2. The **student logs in themselves** in Chrome's popup. The code never asks for, reads, stores or types a password.
3. Playwright connects to that Chrome over CDP, opens *Documents To Download → Course Memo and Schedules*, and downloads e.g. *Fall Semester 2026 - Course Memo*.
4. Closes Chrome, deletes the temporary profile, and keeps the new file only if it reads as a valid Course Memo.

## Project structure

```
campus_advisor/          the agent
  agent.py               supervisor + subagents (Azure OpenAI)
  agent_groq.py          same agent on Groq
  prompts.py             all prompts in one place
  tools.py               list_faculty tool
  data/faculty.json      faculty names, roles, research interests, profile links
  wiki_agent.py          writes the handbook wiki pages from the raw sections
  workspace/             agent workspace (petition rules, drafts)
ro_mcp_server/           the MCP server
  server.py              MCP tools
  memo.py                reads the Course Memo and checks requisites
  portal.py              downloads the Course Memo from the RO portal
  handbook.py            downloads the public handbook PDF, checks if it changed
  build_okf.py           cuts the handbook into 28 raw sections
  okf_bundle/            Student Handbook wiki: raw/ sections, handbook/ pages, index.md, log.md
  data/                  the Course Memo .xlsx goes here (not in the repo)
eval/                    evaluation questions and results
```

## Setup (Windows)

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

1. Copy `campus_advisor/.env.example` to `campus_advisor/.env` and add your Azure OpenAI key and endpoint (or a Groq key for `agent_groq.py`).
2. The model is set in `campus_advisor/agent.py` (`init_chat_model`, default `gpt-5-mini`). Change it to your own deployment name if needed.
3. **Course Memo:** it isn't included, because it comes from behind the LUMS login. Either put the `.xlsx` in `ro_mcp_server/data/fall_2026_course_memo.xlsx`, or ask the agent for the latest Course Memo, which runs `refresh_course_memo` (needs Google Chrome and a LUMS login).

## Run

```
cd campus_advisor
python agent.py
```


## Evaluation

25 questions (handbook rules, Course Memo, trick questions, petition cases).

| Run | Change | Score |
|---|---|---|
| 1 | first version | 11 / 21 (Q5-25, strict marking) |
| 2 | prompt fixes: answer first, read more than one page, call the petition agent | **22 / 25** |

No answer invented a rule, number or deadline.

## Tech stack

Python, LangChain, LangGraph, deepagents, Model Context Protocol (MCP), Playwright, Chrome DevTools Protocol, openpyxl, pypdf, Azure OpenAI.
