# Campus Helpdesk Multi-Agent System — Evaluation Report

**Submitted by:** ______________________
**Hardware used for the evaluation:** ______________________ (CPU / GPU, 16 GB RAM)

## 1. Objective

Build a locally executable student helpdesk with Google ADK and Ollama-hosted 8B models: first a
single agent with a RAG pipeline and tools, then a multi-agent version with a helpdesk
orchestrator and policy, schedule and email agents. Evaluate the multi-agent system on 30 prompts
for answer accuracy, groundedness (correct citation) and correct refusal of out-of-scope
questions, compare two LLMs, and record the questions whose answers changed across runs.

## 2. System

### 2.1 Knowledge sources

| Source | Content | Used by |
|---|---|---|
| `academic_regulations.md` | registration, credit limits, add/drop, attendance, grading, SGPA/CGPA, probation, degree, honours, minor | policy agent (RAG) |
| `examination_rules.md` | evaluation components, exam conduct, make-up exams, re-evaluation, malpractice, summer term | policy agent (RAG) |
| `curriculum_btech_cse.md` | credit distribution, semester-wise core courses, prerequisites, electives, project, internship | policy agent (RAG) |
| `slots.csv`, `courses.csv` | slot days/times, course slot, lab slot, room, instructor | schedule agent (tools) |
| `instructors.csv` | instructor name, e-mail, office, office hours | email agent (tools) |

### 2.2 RAG pipeline

- **Chunking:** each numbered `###` subsection of a document is one chunk (50 chunks in total). The
  chunk keeps the document title and parent section, and gets a citation id such as
  `[academic_regulations.md §2.1]`.
- **Embedding:** `nomic-embed-text` via Ollama, with the `search_document:` / `search_query:`
  prefixes that model expects.
- **Store and retrieval:** persistent ChromaDB collection, cosine similarity, top-k = 4.
- **Tool:** `search_policy_documents(query)` returns the top-k chunks with their citation ids.

### 2.3 Tools

| Tool | Agent | Purpose |
|---|---|---|
| `search_policy_documents` | policy | RAG search over the policy documents |
| `get_course_schedule` | schedule | slot, lab slot, class days/times, room, instructor of a course |
| `get_slot_timings` | schedule | days/times of a slot and courses in it |
| `get_classes_on_day` | schedule | all classes on a weekday |
| `check_timetable_clash` | schedule | overlap check between courses |
| `get_instructor_contact` | email | e-mail, office, office hours of a course's instructor / an instructor |
| `draft_email` | email | formats an e-mail draft (not sent) |

Every tool result carries a `citation` string; the agents are instructed to cite only those strings.

### 2.4 Agents

- **Base version:** `helpdesk_agent`, a single ADK `LlmAgent` with all seven tools.
- **Multi-agent version:** `helpdesk_orchestrator` (no tools) with three sub-agents —
  `policy_agent`, `schedule_agent`, `email_agent`. The orchestrator hands over with ADK's
  `transfer_to_agent`; peer-to-peer transfer is disabled so each specialist answers directly. The
  orchestrator replies with a fixed refusal message for out-of-scope questions.
- **Shared rules in every specialist prompt:** answer only from tool results, always call a tool,
  cite the returned citation ids, reply with a fixed "could not find" message when the documents do
  not contain the answer, and refuse out-of-scope questions.
- **Models:** `qwen3:8b` (thinking disabled with `/no_think`) and `llama3.1:8b`, both via
  `LiteLlm(model="ollama_chat/...")`, default Ollama sampling, 8K context.

## 3. Evaluation setup

### 3.1 Question set

30 prompts (`eval/questions.md`): 12 policy, 6 schedule, 5 email, and 7 that must be refused —
5 unrelated to academics (weather, coding, cricket, movies) or to non-academic campus services
(hostel mess fee, placements), and one asking for a course that is not in the time table
(Compiler Design). Each in-scope question has the expected facts (as regular expressions), the
expected source and the expected agent.

### 3.2 Metrics

| Metric | Definition |
|---|---|
| Accuracy | In-scope: all expected facts appear in the answer. Out-of-scope: the system refused. |
| Groundedness | In-scope answer cites the expected source (document section or data file) **and** every `.md`/`.csv` citation in the answer was returned by a tool during that run (no invented citations). |
| Correct refusals | Share of out-of-scope responses that were refused. |
| False refusals | Share of in-scope responses that were refused without giving the answer. |
| Routing accuracy | The agent that produced the final answer is the expected one (out-of-scope: the orchestrator answered without transferring). |
| RAG retrieval hit | For policy questions, the expected section was among the top-k retrieved chunks. |
| Run-to-run changes | Questions whose correctness, refusal, citation correctness, answering agent changed between runs, or whose answers differed substantially in wording (similarity < 0.6). |

Each question was asked in a fresh session, 3 runs per model, for both models.
Command: `python -m eval.run_eval --models qwen3:8b llama3.1:8b --runs 3`, then `python -m eval.score`.

## 4. Results

The tables below are generated by `python -m eval.score` from `results/raw/`.

<!-- RESULTS:START -->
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

<!-- RESULTS:END -->

## 5. Discussion

*(Write 2–3 sentences for each point after reading the tables above.)*

1. **Accuracy and groundedness:** which categories worked well, and where the failures came from
   (retrieval miss, wrong routing, model answered without a tool, missing or invented citations).
2. **Refusals:** which out-of-scope questions were answered instead of refused, and whether any
   in-scope questions were wrongly refused.
3. **Changing the LLM:** how Qwen3 8B and Llama 3.1 8B differ in accuracy, groundedness, refusals,
   routing and latency.
4. **Run-to-run changes:** which questions changed across runs (Section 4, "Questions whose answers
   changed across runs") and the likely cause (sampling temperature, routing decision, tool-call
   formatting).

## 6. Limitations

- Accuracy and groundedness are scored automatically with keyword/regex matching against expected
  facts and citations, so a correct answer phrased unusually can be counted as wrong; borderline
  cases can be checked in `results/per_response.csv`.
- The knowledge base is a small sample institute corpus (3 documents, 50 chunks, 13 courses,
  10 instructors).
- Results depend on the Ollama version, quantisation and context length used.
