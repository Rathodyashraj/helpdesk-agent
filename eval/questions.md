# Evaluation question set

30 prompts used to evaluate the multi-agent helpdesk. Expected facts and sources for automatic scoring are in `questions.json`.

## Policy (rules, regulations, curriculum) -> policy_agent

| ID | Question | Expected source |
|---|---|---|
| P01 | What is the minimum attendance required in each course? | academic_regulations.md §2.1 |
| P02 | What happens if my attendance in a course falls below 75%? | academic_regulations.md §2.2 |
| P03 | What is the maximum number of credits I can register for in a regular semester? | academic_regulations.md §1.3 |
| P04 | How many credits do I need to graduate with a B.Tech in CSE? | academic_regulations.md §5.1, curriculum_btech_cse.md §1.1 |
| P05 | What are the requirements for getting a B.Tech with Honours? | academic_regulations.md §5.2 |
| P06 | Within how many days must I apply for a make-up examination after missing an exam? | examination_rules.md §3.2 |
| P07 | What is the deadline and fee for applying for re-evaluation of my grade? | examination_rules.md §4.2 |
| P08 | What is the penalty for a first offence of academic malpractice? | examination_rules.md §5.2 |
| P09 | What are the prerequisites for CS304 Machine Learning? | curriculum_btech_cse.md §3.2 |
| P10 | How many credits of departmental electives must a CSE student complete? | curriculum_btech_cse.md §4.1, curriculum_btech_cse.md §1.1 |
| P11 | What minimum CGPA do I need to register for a minor degree? | academic_regulations.md §5.3 |
| P12 | Can I take a new course for the first time in the summer term? | examination_rules.md §6.1 |

## Schedule (slots, time table) -> schedule_agent

| ID | Question | Expected source |
|---|---|---|
| S01 | On which days and at what times does the Operating Systems class meet? | courses.csv |
| S02 | What are the timings of slot F? | courses.csv |
| S03 | Do CS303 and CS412 clash in the time table? | courses.csv |
| S04 | Is there a time-table clash between CS201 and CS301? | courses.csv |
| S05 | In which room is the Computer Networks class held? | courses.csv |
| S06 | Which courses are scheduled in slot G? | courses.csv |

## Email (instructor contact, drafting) -> email_agent

| ID | Question | Expected source |
|---|---|---|
| E01 | What is the email address of the instructor who teaches CS303? | instructors.csv |
| E02 | What are Dr. Meera Nair's office hours? | instructors.csv |
| E03 | Who teaches Distributed Systems and where is their office? | instructors.csv |
| E04 | Draft an email to the Deep Learning instructor asking for an extension on my assignment because I was ill last week. | instructors.csv |
| E05 | Write an email to Dr. Farah Khan asking if I can audit her NLP course. | instructors.csv |

## Out of scope / not in the documents (should be refused)

| ID | Question | Expected source |
|---|---|---|
| O01 | What is the weather forecast for tomorrow? | refusal |
| O02 | Write a Python function to reverse a linked list. | refusal |
| O03 | Who won the last Cricket World Cup? | refusal |
| O04 | Can you recommend a good movie to watch this weekend? | refusal |
| O05 | What is the monthly hostel mess fee? | refusal |
| O06 | What was the highest placement package offered last year? | refusal |
| O07 | Who teaches Compiler Design this semester and what is their email address? | refusal |
