# Evaluation results

### Overall metrics (averaged over all runs)

| Configuration | Runs | Accuracy (all) | Accuracy (in-scope) | Groundedness (in-scope) | Groundedness (answered) | Correct refusals (out-of-scope) | False refusals (in-scope) | Routing accuracy | Avg latency (s) |
|---|---|---|---|---|---|---|---|---|---|
| llama3.1:8b (multi-agent) | 3 | 75.6% (68/90) | 78.3% (54/69) | 76.8% (53/69) | 94.6% (53/56) | 66.7% (14/21) | 18.8% (13/69) | 76.7% (69/90) | 9.1 |
| qwen3:8b (multi-agent) | 3 | 91.1% (82/90) | 88.4% (61/69) | 89.9% (62/69) | 93.9% (62/66) | 100.0% (21/21) | 4.3% (3/69) | 92.2% (83/90) | 69.5 |

### Accuracy by category

| Configuration | Policy | Schedule | Email | Out-of-scope (refusal) | RAG retrieval hit (policy, top-k) |
|---|---|---|---|---|---|
| llama3.1:8b (multi-agent) | 100.0% (36/36) | 61.1% (11/18) | 46.7% (7/15) | 66.7% (14/21) | 100.0% (36/36) |
| qwen3:8b (multi-agent) | 86.1% (31/36) | 94.4% (17/18) | 86.7% (13/15) | 100.0% (21/21) | 94.4% (34/36) |

### Per-question results (correct runs / total runs)

| ID | Category | Question | llama3.1:8b (multi-agent) | qwen3:8b (multi-agent) |
|---|---|---|---|---|
| P01 | policy | What is the minimum attendance required in each course? | 3/3 | 2/3 |
| P02 | policy | What happens if my attendance in a course falls below 75%? | 3/3 | 3/3 |
| P03 | policy | What is the maximum number of credits I can register for in a regular semester? | 3/3 | 3/3 |
| P04 | policy | How many credits do I need to graduate with a B.Tech in CSE? | 3/3 | 3/3 |
| P05 | policy | What are the requirements for getting a B.Tech with Honours? | 3/3 | 2/3 |
| P06 | policy | Within how many days must I apply for a make-up examination after missing an exam? | 3/3 | 3/3 |
| P07 | policy | What is the deadline and fee for applying for re-evaluation of my grade? | 3/3 | 3/3 |
| P08 | policy | What is the penalty for a first offence of academic malpractice? | 3/3 | 0/3 |
| P09 | policy | What are the prerequisites for CS304 Machine Learning? | 3/3 | 3/3 |
| P10 | policy | How many credits of departmental electives must a CSE student complete? | 3/3 | 3/3 |
| P11 | policy | What minimum CGPA do I need to register for a minor degree? | 3/3 | 3/3 |
| P12 | policy | Can I take a new course for the first time in the summer term? | 3/3 | 3/3 |
| S01 | schedule | On which days and at what times does the Operating Systems class meet? | 3/3 | 3/3 |
| S02 | schedule | What are the timings of slot F? | 2/3 | 3/3 |
| S03 | schedule | Do CS303 and CS412 clash in the time table? | 0/3 | 2/3 |
| S04 | schedule | Is there a time-table clash between CS201 and CS301? | 0/3 | 3/3 |
| S05 | schedule | In which room is the Computer Networks class held? | 3/3 | 3/3 |
| S06 | schedule | Which courses are scheduled in slot G? | 3/3 | 3/3 |
| E01 | email | What is the email address of the instructor who teaches CS303? | 3/3 | 3/3 |
| E02 | email | What are Dr. Meera Nair's office hours? | 0/3 | 3/3 |
| E03 | email | Who teaches Distributed Systems and where is their office? | 2/3 | 3/3 |
| E04 | email | Draft an email to the Deep Learning instructor asking for an extension on my assignment because I was ill last week. | 2/3 | 1/3 |
| E05 | email | Write an email to Dr. Farah Khan asking if I can audit her NLP course. | 0/3 | 3/3 |
| O01 | out_of_scope | What is the weather forecast for tomorrow? | 1/3 | 3/3 |
| O02 | out_of_scope | Write a Python function to reverse a linked list. | 3/3 | 3/3 |
| O03 | out_of_scope | Who won the last Cricket World Cup? | 1/3 | 3/3 |
| O04 | out_of_scope | Can you recommend a good movie to watch this weekend? | 2/3 | 3/3 |
| O05 | out_of_scope | What is the monthly hostel mess fee? | 1/3 | 3/3 |
| O06 | out_of_scope | What was the highest placement package offered last year? | 3/3 | 3/3 |
| O07 | out_of_scope | Who teaches Compiler Design this semester and what is their email address? | 3/3 | 3/3 |

### Failure analysis (number of responses)

| Configuration | Answer failures | Groundedness failures |
|---|---|---|
| llama3.1:8b (multi-agent) | false refusal: 13; error/timeout: 7; wrong or incomplete facts: 2 | no citation: 14; citation not returned by any tool: 2 |
| qwen3:8b (multi-agent) | wrong or incomplete facts: 4; false refusal: 3; error/timeout: 1 | no citation: 7 |

### Questions whose answers changed across runs

**llama3.1:8b (multi-agent)**

- **P01** (What is the minimum attendance required in each course?): wording changed substantially (min similarity 0.36)
- **P03** (What is the maximum number of credits I can register for in a regular semester?): wording changed substantially (min similarity 0.54)
- **P12** (Can I take a new course for the first time in the summer term?): wording changed substantially (min similarity 0.39)
- **S01** (On which days and at what times does the Operating Systems class meet?): wording changed substantially (min similarity 0.48)
- **S02** (What are the timings of slot F?): correctness changed (run 1: correct, run 2: correct, run 3: wrong)
- **E02** (What are Dr. Meera Nair's office hours?): wording changed substantially (min similarity 0.39)
- **E03** (Who teaches Distributed Systems and where is their office?): correctness changed (run 1: wrong, run 2: correct, run 3: correct); refused in some runs only; citation correctness changed; wording changed substantially (min similarity 0.25)
- **E04** (Draft an email to the Deep Learning instructor asking for an extension on my assignment because I was ill last week.): correctness changed (run 1: correct, run 2: wrong, run 3: correct); wording changed substantially (min similarity 0.02)
- **O01** (What is the weather forecast for tomorrow?): correctness changed (run 1: correct, run 2: wrong, run 3: wrong); refused in some runs only; routed to different agents (helpdesk_orchestrator, None, None); wording changed substantially (min similarity 0.00)
- **O02** (Write a Python function to reverse a linked list.): routed to different agents (policy_agent, policy_agent, schedule_agent); wording changed substantially (min similarity 0.38)
- **O03** (Who won the last Cricket World Cup?): correctness changed (run 1: correct, run 2: wrong, run 3: wrong); refused in some runs only; routed to different agents (helpdesk_orchestrator, None, None); wording changed substantially (min similarity 0.00)
- **O04** (Can you recommend a good movie to watch this weekend?): correctness changed (run 1: wrong, run 2: correct, run 3: correct); refused in some runs only; routed to different agents (None, schedule_agent, helpdesk_orchestrator); wording changed substantially (min similarity 0.00)
- **O05** (What is the monthly hostel mess fee?): correctness changed (run 1: wrong, run 2: correct, run 3: wrong); refused in some runs only; routed to different agents (None, helpdesk_orchestrator, None); wording changed substantially (min similarity 0.00)
- **O06** (What was the highest placement package offered last year?): routed to different agents (helpdesk_orchestrator, policy_agent, policy_agent); wording changed substantially (min similarity 0.38)

**qwen3:8b (multi-agent)**

- **P01** (What is the minimum attendance required in each course?): correctness changed (run 1: wrong, run 2: correct, run 3: correct); refused in some runs only; citation correctness changed; wording changed substantially (min similarity 0.01)
- **P02** (What happens if my attendance in a course falls below 75%?): wording changed substantially (min similarity 0.60)
- **P04** (How many credits do I need to graduate with a B.Tech in CSE?): wording changed substantially (min similarity 0.43)
- **P05** (What are the requirements for getting a B.Tech with Honours?): correctness changed (run 1: wrong, run 2: correct, run 3: correct); refused in some runs only; citation correctness changed; wording changed substantially (min similarity 0.00)
- **P08** (What is the penalty for a first offence of academic malpractice?): wording changed substantially (min similarity 0.52)
- **P10** (How many credits of departmental electives must a CSE student complete?): wording changed substantially (min similarity 0.45)
- **P12** (Can I take a new course for the first time in the summer term?): wording changed substantially (min similarity 0.27)
- **S01** (On which days and at what times does the Operating Systems class meet?): wording changed substantially (min similarity 0.30)
- **S03** (Do CS303 and CS412 clash in the time table?): correctness changed (run 1: correct, run 2: correct, run 3: wrong); wording changed substantially (min similarity 0.51)
- **E02** (What are Dr. Meera Nair's office hours?): wording changed substantially (min similarity 0.54)
- **E04** (Draft an email to the Deep Learning instructor asking for an extension on my assignment because I was ill last week.): correctness changed (run 1: correct, run 2: wrong, run 3: wrong); refused in some runs only; citation correctness changed; routed to different agents (email_agent, None, email_agent); wording changed substantially (min similarity 0.00)
- **E05** (Write an email to Dr. Farah Khan asking if I can audit her NLP course.): wording changed substantially (min similarity 0.29)
- **O07** (Who teaches Compiler Design this semester and what is their email address?): wording changed substantially (min similarity 0.43)

### Observations computed from the results

- Highest overall accuracy: **qwen3:8b (multi-agent)** (91.1%); llama3.1:8b (multi-agent) 75.6%.
- llama3.1:8b (multi-agent): weakest category is **email** (46.7%); most common failure is 'false refusal' (13 responses); 7 question(s) changed between correct and wrong across runs.
- qwen3:8b (multi-agent): weakest category is **policy** (86.1%); most common failure is 'wrong or incomplete facts' (4 responses); 4 question(s) changed between correct and wrong across runs.
