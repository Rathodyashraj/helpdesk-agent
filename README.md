# Campus Helpdesk Agent (Google ADK + Ollama + RAG)

A student helpdesk that answers questions about academic rules and regulations, the curriculum,
class slots / time table, and instructor contacts, and drafts e-mails to instructors.
Everything runs locally on a 16 GB RAM laptop:

| Component | Choice |
|---|---|
| Agent framework | Google ADK (`google-adk`) |
| LLM | 8B chat models served by Ollama — `qwen3:8b` (default) and `llama3.1:8b`, called through ADK's LiteLLM connector (`ollama_chat/<model>`) |
| Embeddings | `nomic-embed-text` via Ollama |
| Vector store | ChromaDB (persistent, local) |

The project has two versions:

1. **Base version – single agent** (`agents/single_agent`): one `LlmAgent` with the RAG tool and all other tools.
2. **Multi-agent version** (`agents/multi_agent`): a **helpdesk orchestrator** that transfers each
   question to a **policy agent** (rules, regulations, curriculum – RAG), a **schedule agent**
   (slots and time table) or an **email agent** (instructor contact + e-mail draft), and refuses
   out-of-scope questions itself.

```mermaid
flowchart LR
    U[Student] --> O[helpdesk_orchestrator]
    O -- transfer --> P[policy_agent]
    O -- transfer --> S[schedule_agent]
    O -- transfer --> E[email_agent]
    O -. out of scope .-> R[refusal]
    P --> T1[search_policy_documents] --> C[(ChromaDB + nomic-embed-text)]
    S --> T2[get_course_schedule / get_slot_timings / get_classes_on_day / check_timetable_clash] --> D1[(courses.csv, slots.csv)]
    E --> T3[get_instructor_contact / draft_email] --> D2[(instructors.csv)]
```

## Repository layout

```
campus-helpdesk-agent/
├── agents/
│   ├── single_agent/agent.py     # base version (root_agent)
│   └── multi_agent/agent.py      # orchestrator + policy / schedule / email agents (root_agent)
├── helpdesk/
│   ├── config.py                 # models, paths, top-k (overridable by env vars)
│   ├── prompts.py                # agent instructions (grounding, citation and refusal rules)
│   ├── agents.py                 # build_single_agent(), build_multi_agent()
│   ├── rag/
│   │   ├── chunker.py            # section-aware markdown chunking with citation ids
│   │   ├── store.py              # Ollama embeddings + ChromaDB index / search
│   │   └── ingest.py             # python -m helpdesk.rag.ingest
│   └── tools/
│       ├── policy_tools.py       # search_policy_documents (RAG)
│       ├── schedule_tools.py     # get_course_schedule, get_slot_timings, get_classes_on_day, check_timetable_clash
│       ├── email_tools.py        # get_instructor_contact, draft_email
│       └── data.py               # CSV loading and name matching
├── data/
│   ├── docs/                     # academic_regulations.md, examination_rules.md, curriculum_btech_cse.md
│   ├── courses.csv  slots.csv  instructors.csv
├── eval/
│   ├── questions.json            # 30 prompts with expected facts, sources and agent
│   ├── questions.md              # the same question set in readable form
│   ├── run_eval.py               # runs the questions (multiple runs, multiple models)
│   └── score.py                  # computes metrics, writes results/ and fills report/REPORT.md
├── results/                      # created by the evaluation
├── report/REPORT.md              # report with the findings
├── requirements.txt
└── .env.example
```

## Setup

**1. Install Ollama** from https://ollama.com and pull the models:

```bash
ollama pull qwen3:8b
ollama pull llama3.1:8b
ollama pull nomic-embed-text
```

Start the server with an 8K context window (the default window is too small for the agent
instructions + tool schemas + retrieved chunks):

```bash
OLLAMA_CONTEXT_LENGTH=8192 ollama serve      # Windows PowerShell: $env:OLLAMA_CONTEXT_LENGTH=8192; ollama serve
```

**2. Install the Python packages** (Python 3.10+):

```bash
python -m venv .venv
source .venv/bin/activate                    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**3. Build the vector index** (chunks `data/docs/*.md`, embeds them with `nomic-embed-text`,
stores them in `chroma_db/`):

```bash
python -m helpdesk.rag.ingest
```

## Running the helpdesk

Web UI (pick `single_agent` or `multi_agent` from the drop-down):

```bash
adk web agents
```

Terminal:

```bash
adk run agents/multi_agent
adk run agents/single_agent
```

To use Llama 3.1 instead of Qwen3, set the model before starting:

```bash
export HELPDESK_MODEL=ollama_chat/llama3.1:8b     # Windows: $env:HELPDESK_MODEL="ollama_chat/llama3.1:8b"
```

Example questions: *"What is the minimum attendance required?"*, *"Do CS303 and CS412 clash?"*,
*"Draft an email to the Deep Learning instructor asking for an extension."*

## Evaluation

The question set (`eval/questions.md`) has 30 prompts: 12 policy, 6 schedule, 5 email and
7 that must be refused (out of scope or not covered by the documents).

```bash
# 1. run every question 3 times with both models on the multi-agent system
python -m eval.run_eval --models qwen3:8b llama3.1:8b --runs 3

# 2. compute the metrics and write the tables into report/REPORT.md
python -m eval.score
```

Useful options: `--limit 5` (first 5 questions, smoke test), `--ids P01 S03`, `--system single`
(evaluate the base single agent), `--timeout 300`. An interrupted run resumes where it stopped;
delete `results/raw/` to start over.

Outputs:

- `results/raw/<system>__<model>.jsonl` – every answer with the agents involved, transfers, tool calls, retrieved citations and latency
- `results/per_response.csv` – metrics for every (model, question, run)
- `results/summary.md` – all result tables
- `report/REPORT.md` – the results section is filled in automatically

Metrics: **accuracy** (expected facts present / correct refusal), **groundedness** (the answer
cites the expected source and every citation was returned by a tool in that run), **refusals**
(correct refusals of out-of-scope questions, false refusals of in-scope ones), **routing accuracy**
(the right specialist answered) and **run-to-run changes** (questions whose correctness, routing,
citations or wording changed between runs). Definitions are in `eval/score.py` and the report.

Expect roughly 20–60 s per question on a 16 GB laptop without a GPU, so the full 2-model × 3-run
evaluation (180 questions) takes about 1.5–3 hours.

## Using your own documents

Put markdown files in `data/docs/` using `##` sections and numbered `###` subsections
(e.g. `### 2.1 Minimum attendance requirement`), edit the CSV files, and re-run
`python -m helpdesk.rag.ingest`. The bundled documents and the timetable/instructor data are
sample data for demonstration.
