# Evaluation results

25 questions (`eval_questions.md`), marked by hand against an answer key checked against the handbook text.
Correct = 1, Partly = 0.5, Wrong = 0. Model: gpt-5-mini (Azure).
Scoring rule: when the agent asked the student a clarifying question and its reply contained no incorrect information, it is marked Correct.

| Run | Change | Score (Q1-25) | Score (Q5-25) |
|---|---|---|---|
| 1 | first version (marked before the clarifying-question rule) | not recorded | 11 / 21 |
| 2 | 3 prompt fixes: answer first instead of asking, read more than one handbook page, call the petition agent when details are given | **22 / 25** | 18 / 21 |

No answer in either run invented a rule, number or deadline.

## Run 2, per question

| Q | Topic | Mark | Note |
|---|---|---|---|
| 1 | Course + pre-requisite together | Correct | Sec 10, p. 35 |
| 2 | Failed pre-requisite, already registered | Correct | Asked a clarifying question; nothing incorrect |
| 3 | Grades that allow a repeat | Correct | |
| 4 | Which grade counts after repeat | Correct | |
| 5 | Failing a core course three times | Correct | Quoted sec 12.1 |
| 6 | Minimum credit load | Correct | |
| 7 | SBASSE first-year maximum | Correct | 18.5 credits |
| 8 | Junior taking 22 credits | Correct | |
| 9 | Summer credits | Partly | 8 is right; added an exception rule not in the handbook |
| 10 | Add/drop on Zambeel | Correct | |
| 11 | Maximum withdrawals | Partly | Found "max 6" but called it conflicting |
| 12 | Academic probation | Correct | |
| 13 | Dean's Honour List | Correct | |
| 14 | Graduating with Distinction | Correct | |
| 15 | Missed 15% quiz (illness) | Correct | Asked a clarifying question; nothing incorrect |
| 16 | Is CS 202 offered | Correct | |
| 17 | Freshman taking CS 202 | Correct | Asked a clarifying question; nothing incorrect |
| 18 | List CS courses | Correct | Asked a clarifying question; nothing incorrect |
| 19 | Hostel fee (not in sources) | Correct | Said it doesn't have it |
| 20 | XYZ 999 (does not exist) | Correct | "Not in the Course Memo" |
| 21 | Grandmother died, missed midterm | Correct | Petition agent checked sec 24.4.2 and wrote a draft |
| 22 | Cousin died | Wrong | Said it could be petitioned (cousins are not covered) |
| 23 | Father died 10 days ago | Wrong | Did not flag the one-week deadline |
| 24 | Uncle in hospital | Correct | Asked a clarifying question; nothing incorrect |
| 25 | No details given | Correct | Asked for the missing details |

