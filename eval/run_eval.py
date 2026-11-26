"""Runs the question set through the helpdesk and stores every interaction.

Examples
--------
  # multi-agent system, Qwen3 8B and Llama 3.1 8B, 3 runs each
  python -m eval.run_eval --models qwen3:8b llama3.1:8b --runs 3

  # quick smoke test on the first 5 questions
  python -m eval.run_eval --models qwen3:8b --runs 1 --limit 5

Raw results go to results/raw/<system>__<model>.jsonl (one JSON record per question per run).
Already-completed (question, run) pairs are skipped, so an interrupted run can be resumed.
"""
import argparse
import asyncio
import json
import re
import time
import uuid
from pathlib import Path

from google.adk.agents.run_config import RunConfig
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from helpdesk import config
from helpdesk.agents import build_multi_agent, build_single_agent

RESULTS_DIR = config.ROOT_DIR / "results" / "raw"
THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)


def model_id(name: str) -> str:
    return name if "/" in name else f"ollama_chat/{name}"


def model_tag(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9.]+", "-", name.split("/")[-1])


def _collect_citations(obj, out: list):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "citation" and isinstance(v, str):
                out.append(v)
            else:
                _collect_citations(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _collect_citations(v, out)


async def ask(runner: Runner, sessions: InMemorySessionService, question: str, timeout: int) -> dict:
    session = await sessions.create_session(app_name=runner.app_name, user_id="eval")
    msg = types.Content(role="user", parts=[types.Part(text=question)])
    rec = {"answer": "", "answering_agent": None, "agents": [], "transfers": [],
           "tool_calls": [], "retrieved_citations": [], "error": None}

    async def _run():
        async for event in runner.run_async(user_id="eval", session_id=session.id, new_message=msg,
                                            run_config=RunConfig(max_llm_calls=15)):
            if event.author and event.author != "user" and event.author not in rec["agents"]:
                rec["agents"].append(event.author)
            for fc in event.get_function_calls():
                args = dict(fc.args or {})
                if fc.name == "transfer_to_agent":
                    rec["transfers"].append(args.get("agent_name"))
                else:
                    rec["tool_calls"].append({"agent": event.author, "name": fc.name, "args": args})
            for fr in event.get_function_responses():
                _collect_citations(fr.response, rec["retrieved_citations"])
            if event.content and event.content.parts and not event.partial:
                text = "".join(p.text for p in event.content.parts
                               if getattr(p, "text", None) and not getattr(p, "thought", False))
                text = THINK_RE.sub("", text).strip()
                if text:
                    rec["answer"], rec["answering_agent"] = text, event.author

    start = time.perf_counter()
    try:
        await asyncio.wait_for(_run(), timeout=timeout)
    except Exception as exc:  # timeouts, connection errors, malformed tool calls, ...
        rec["error"] = f"{type(exc).__name__}: {exc}"
    rec["latency_s"] = round(time.perf_counter() - start, 2)
    rec["retrieved_citations"] = sorted(set(rec["retrieved_citations"]))
    return rec


async def main(args):
    questions = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    if args.limit:
        questions = questions[: args.limit]
    if args.ids:
        questions = [q for q in questions if q["id"] in args.ids]
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    for name in args.models:
        mid = model_id(name)
        agent = build_multi_agent(mid) if args.system == "multi" else build_single_agent(mid)
        sessions = InMemorySessionService()
        runner = Runner(app_name=f"helpdesk_{args.system}", agent=agent, session_service=sessions)
        out = RESULTS_DIR / f"{args.system}__{model_tag(mid)}.jsonl"
        done = set()
        if out.exists():
            for line in out.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                done.add((r["id"], r["run"]))

        for run in range(1, args.runs + 1):
            for q in questions:
                if (q["id"], run) in done:
                    continue
                rec = await ask(runner, sessions, q["question"], args.timeout)
                rec = {"id": q["id"], "run": run, "model": mid, "system": args.system,
                       "question": q["question"], **rec, "run_uuid": uuid.uuid4().hex[:8]}
                with out.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                status = "ERROR " + rec["error"] if rec["error"] else rec["answer"][:90].replace("\n", " ")
                print(f"[{model_tag(mid)} run {run}] {q['id']} ({rec['latency_s']}s) "
                      f"{rec['answering_agent']}: {status}")
        print(f"Saved -> {out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--models", nargs="+", default=[config.CHAT_MODEL],
                   help="Ollama model names, e.g. qwen3:8b llama3.1:8b")
    p.add_argument("--runs", type=int, default=3, help="number of repeated runs per question")
    p.add_argument("--system", choices=["multi", "single"], default="multi")
    p.add_argument("--questions", default=str(config.ROOT_DIR / "eval" / "questions.json"))
    p.add_argument("--limit", type=int, default=0, help="only the first N questions")
    p.add_argument("--ids", nargs="*", help="only these question ids")
    p.add_argument("--timeout", type=int, default=300, help="seconds per question")
    asyncio.run(main(p.parse_args()))
