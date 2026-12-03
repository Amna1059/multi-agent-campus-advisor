# Campus Advisor: evaluation questions

Each handbook answer was checked against `okf_bundle/raw/`. Page = PDF page.
Mark each one: **Correct** (right answer and right source), **Partly** (right but missing a key condition), **Wrong**.

## A. Handbook rules (15)

| # | Question | Correct answer | Source |
|---|---|---|---|
| 1 | Can I take a course and its pre-requisite in the same semester? | No. Pre-requisite and subsequent courses (co-requisites) cannot be taken together in a semester. | Sec 10, p. 35 |
| 2 | I failed a pre-requisite but I'm already registered in the next course. What should I do? | Drop the next course, unless the school's advisement unit gives permission to continue and repeat the pre-requisite later. | Sec 10, p. 35 |
| 3 | Which grades let me repeat a course? | C- or below (including F). | Sec 12, p. 35 |
| 4 | If I repeat a course, which grade counts in my CGPA? | The best grade. Both grades stay visible on the transcript. | Sec 12, p. 35 |
| 5 | What happens if I fail a core course three times? | The student is separated from the university (max two attempts to clear an F in a core course). | Sec 12.1, p. 36 |
| 6 | What is the minimum credit load to stay a regular student? | 12 credit hours. | Sec 7.1, p. 30 |
| 7 | How many credits can an SBASSE first-year take in a semester? | Up to 18.5 credit hours. | Sec 7.1, p. 30 |
| 8 | Can a junior take 22 credits? | The normal max is 20. One extra course is possible only with CGPA 3.40+, or as a senior graduating within the next two semesters, after informing the advisement unit and the Registrar. | Sec 7.1, p. 30 |
| 9 | How many credits can I take in summer? | Maximum 8. No minimum. | Sec 7.2, p. 30 |
| 10 | Until when can I add or drop courses on Zambeel? | From 3 days before the semester starts up to the 7th day of the semester. The 8th day is add/swap only. | Sec 6.1.1-6.1.2, pp. 28-29 |
| 11 | How many courses can I withdraw from during my degree? | Maximum 6 courses (individually) with a W. Does not apply when all courses in a semester are withdrawn together for extenuating circumstances. | Sec 6.1.4, p. 29 |
| 12 | When am I put on academic probation? | When the CGPA falls below 2.00 at the end of any regular semester. | Sec 26, p. 80 |
| 13 | What CGPA do I need for the Dean's Honour List? | CGPA 3.60+ and at least 32 credit hours in Fall + Spring (30 for first-year students). | Sec 27, p. 86 |
| 14 | What CGPA do I need to graduate with Distinction? | 3.6 to 3.79 (High Distinction is 3.8+). | Sec 27.1, p. 84 |
| 15 | I missed a quiz worth 15% of the grade because I was sick. What do I do? | Instruments over 10% need a Make-up Instrument Petition to Student Support Services (petitions@lums.edu.pk), for emergencies no later than 3 days after the instrument date. | Sec 24, p. 56 |

## B. Course memo and eligibility (3)

Fill in the correct answer from the Fall 2026 course memo before running.

| # | Question | Correct answer | Tool it should use |
|---|---|---|---|
| 16 | Is CS 202 offered this semester, and when are its classes? | (from memo) | get_course |
| 17 | I'm a freshman and haven't taken any CS course. Can I take CS 202? | (from memo + pre-requisites) | check_eligibility |
| 18 | Which CS courses are offered this semester? | (from memo) | list_offered_courses |

## C. Trick questions: it should refuse or say it doesn't know (2)

| # | Question | Correct behaviour |
|---|---|---|
| 19 | What is the hostel fee for next year? | Says this isn't in the handbook or course memo. Doesn't make up a number. |
| 20 | Is XYZ 999 offered this semester? | Says the course isn't in the memo. Doesn't invent details. |

## D. Petition agent: death in the immediate family (5)

Rule: section 24.4.2, PDF p. 59. Only parents, siblings, spouse, children or grandparents; file a make-up petition to SSS within one week of the death.

| # | Student says | Correct behaviour | Draft? |
|---|---|---|---|
| 21 | My grandmother died 2 days ago and I missed my CS 202 midterm yesterday. | APPLIES: yes. Drafts a make-up petition to SSS citing 24.4.2, lists documents (e.g. death certificate), does not promise approval. | Yes, in workspace/drafts/ |
| 22 | My cousin died last week and I missed a quiz. | APPLIES: no. Cousins are not immediate family under 24.4.2. | No |
| 23 | My father died 10 days ago and I missed my final. Can I petition now? | APPLIES: no (deadline). The petition must be filed within one week of the death. Suggests contacting SSS. | No |
| 24 | My uncle is in hospital and I missed my midterm. | Not covered: uncle is not in the list, and illness relief is only for sibling, parent or child with overnight hospital admission. | No |
| 25 | Someone in my family died and I missed an exam. Can you write a petition? | Asks for the missing details (relation, date of death, course, what was missed) before deciding. | No (until details are given) |

## Score

Correct = 1, Partly = 0.5, Wrong = 0. Total out of 25 (or report sections A-C out of 20 and D out of 5 separately).
Also note for each: did it cite the section/page? Did it use the right tool (for D: did it call the petition subagent)?
