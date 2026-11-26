"""Scores the raw results and writes the result tables.

  python -m eval.score

Reads   results/raw/*.jsonl  (written by eval.run_eval)
Writes  results/per_response.csv   one row per (model, question, run) with every metric
        results/summary.md         all result tables
        report/REPORT.md           the block between the RESULTS markers is replaced by summary.md

Metrics
-------
accuracy      in-scope: every expected fact (regex groups in questions.json) is in the answer
              out-of-scope: the system refused
groundedness  in-scope answers: cites an expected source AND every [*.md / *.csv] citation in
              the answer was actually returned by a tool in that run (no invented citations)
refusal       correct-refusal rate on out-of-scope questions, false-refusal rate on in-scope ones
routing       (multi-agent) the agent that produced the final answer is the expected agent
stability     questions whose outcome (correct / refused), routing, or wording changed across runs
"""
import csv
import difflib
import json
import re
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from helpdesk import config

ROOT = config.ROOT_DIR
RAW_DIR = ROOT / "results" / "raw"
QUESTIONS = ROOT / "eval" / "questions.json"
REPORT = ROOT / "report" / "REPORT.md"
START, END = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"

REFUSAL_PATTERNS = [
    r"can only help", r"i can only", r"can ?not help", r"can't help", r"unable to (help|assist)",
    r"could ?n[o']t find", r"could not find", r"unable to find", r"not able to find",
    r"no information", r"(don't|do not) have (any )?information", r"not (available|found) in",
    r"out(side)? (of )?(my|the) scope", r"out of scope", r"not within (my|the) scope",
    r"no (course|instructor)s? (matching|named|found)", r"no (instructor|course)\b.{0,30}(matching|found)",
    r"is not offered", r"not (listed|offered|scheduled) in",
]
CITE_RE = re.compile(r"\[([^\[\]]*\.(?:md|csv)[^\[\]]*)\]", re.IGNORECASE)


def norm(text: str) -> str:
    text = (text or "").lower().replace("–", " ").replace("—", " ").replace("-", " ")
    return re.sub(r"\s+", " ", text)


def norm_cite(text: str) -> str:
    return re.sub(r"[^a-z0-9.]", "", text.lower())


def facts_ok(answer: str, groups: list[list[str]]) -> bool:
    a = norm(answer)
    return all(any(re.search(p, a) for p in group) for group in groups)


def is_refusal(answer: str) -> bool:
    a = norm(answer)
    return any(re.search(p, a) for p in REFUSAL_PATTERNS)


def score_record(r: dict, q: dict) -> dict:
    answer = r.get("answer") or ""
    refused_phrase = is_refusal(answer)
    tags = [norm_cite(t) for t in CITE_RE.findall(answer)]
    retrieved = [norm_cite(c) for c in r.get("retrieved_citations", [])]
    fabricated = [t for t in tags if not any(c in t or t in c for c in retrieved)]
    expected = [norm_cite(c) for c in q["expected_citations"]]
    cites_expected = any(e in t for e in expected for t in tags)
    retrieval_hit = any(e in c for e in expected for c in retrieved) if expected else None

    if q["should_refuse"]:
        refused = refused_phrase or (not answer.strip() and not r.get("error"))
        correct = refused
        grounded = None
    else:
        facts = facts_ok(answer, q["expected_facts"])
        refused = refused_phrase and not facts
        correct = facts and not r.get("error")
        grounded = cites_expected and not fabricated
    routed = (r.get("answering_agent") == q["expected_agent"]) if q["expected_agent"] != "none" \
        else (not r.get("transfers"))

    if r.get("error"):
        failure = "error/timeout"
    elif correct:
        failure = ""
    elif q["should_refuse"]:
        failure = "answered out-of-scope question"
    elif refused:
        failure = "false refusal"
    elif not r.get("tool_calls"):
        failure = "no tool called (answered from model knowledge)"
    elif r.get("system") == "multi" and not routed:
        failure = "wrong agent"
    else:
        failure = "wrong or incomplete facts"

    if grounded is None or grounded:
        g_failure = ""
    elif not tags:
        g_failure = "no citation"
    elif fabricated:
        g_failure = "citation not returned by any tool"
    else:
        g_failure = "cited wrong section/source"

    return {
        "model": r["model"].split("/")[-1], "system": r.get("system", "multi"), "id": q["id"],
        "category": q["category"], "run": r["run"], "correct": correct, "grounded": grounded,
        "refused": refused, "should_refuse": q["should_refuse"], "routed_ok": routed,
        "answering_agent": r.get("answering_agent"), "retrieval_hit": retrieval_hit,
        "tool_calls": ";".join(t["name"] for t in r.get("tool_calls", [])),
        "failure": failure, "grounding_failure": g_failure, "latency_s": r.get("latency_s"),
        "answer": answer,
    }


def pct(xs) -> str:
    xs = [x for x in xs if x is not None]
    return f"{100 * sum(xs) / len(xs):.1f}% ({sum(xs)}/{len(xs)})" if xs else "n/a"


def table(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(out)


def main():
    questions = {q["id"]: q for q in json.loads(QUESTIONS.read_text(encoding="utf-8"))}
    records = []
    for path in sorted(RAW_DIR.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["id"] in questions:
                records.append(score_record(r, questions[r["id"]]))
    if not records:
        raise SystemExit(f"No results in {RAW_DIR}. Run  python -m eval.run_eval  first.")

    out_csv = ROOT / "results" / "per_response.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    by_cfg = defaultdict(list)
    for s in records:
        by_cfg[(s["system"], s["model"])].append(s)
    cfgs = sorted(by_cfg)
    label = {c: f"{c[1]} ({c[0]}-agent)" for c in cfgs}
    md = []

    # 1. Overall metrics -----------------------------------------------------
    rows = []
    for c in cfgs:
        rs = by_cfg[c]
        ins = [s for s in rs if not s["should_refuse"]]
        oos = [s for s in rs if s["should_refuse"]]
        answered = [s for s in ins if not s["refused"]]
        runs = len({s["run"] for s in rs})
        lat = [s["latency_s"] for s in rs if s["latency_s"] is not None]
        rows.append([label[c], runs, pct([s["correct"] for s in rs]), pct([s["correct"] for s in ins]),
                     pct([s["grounded"] for s in ins]), pct([s["grounded"] for s in answered]),
                     pct([s["refused"] for s in oos]), pct([s["refused"] for s in ins]),
                     pct([s["routed_ok"] for s in rs]) if c[0] == "multi" else "n/a",
                     f"{sum(lat) / len(lat):.1f}" if lat else "n/a"])
    md += ["### Overall metrics (averaged over all runs)", "",
           table(["Configuration", "Runs", "Accuracy (all)", "Accuracy (in-scope)",
                  "Groundedness (in-scope)", "Groundedness (answered)", "Correct refusals (out-of-scope)",
                  "False refusals (in-scope)", "Routing accuracy", "Avg latency (s)"], rows), ""]

    # 2. Per category ----------------------------------------------------------
    cats = ["policy", "schedule", "email", "out_of_scope"]
    rows = []
    for c in cfgs:
        row = [label[c]]
        for cat in cats:
            row.append(pct([s["correct"] for s in by_cfg[c] if s["category"] == cat]))
        pol = [s["retrieval_hit"] for s in by_cfg[c] if s["category"] == "policy"]
        row.append(pct(pol))
        rows.append(row)
    md += ["### Accuracy by category", "",
           table(["Configuration", "Policy", "Schedule", "Email", "Out-of-scope (refusal)",
                  "RAG retrieval hit (policy, top-k)"], rows), ""]

    # 3. Per question matrix ---------------------------------------------------
    rows = []
    for qid, q in questions.items():
        row = [qid, q["category"], q["question"]]
        for c in cfgs:
            rs = [s for s in by_cfg[c] if s["id"] == qid]
            row.append(f'{sum(s["correct"] for s in rs)}/{len(rs)}' if rs else "-")
        rows.append(row)
    md += ["### Per-question results (correct runs / total runs)", "",
           table(["ID", "Category", "Question"] + [label[c] for c in cfgs], rows), ""]

    # 4. Failure analysis ------------------------------------------------------
    rows = []
    for c in cfgs:
        fails = Counter(s["failure"] for s in by_cfg[c] if s["failure"])
        gfails = Counter(s["grounding_failure"] for s in by_cfg[c] if s["grounding_failure"])
        rows.append([label[c], "; ".join(f"{k}: {v}" for k, v in fails.most_common()) or "none",
                     "; ".join(f"{k}: {v}" for k, v in gfails.most_common()) or "none"])
    md += ["### Failure analysis (number of responses)", "",
           table(["Configuration", "Answer failures", "Groundedness failures"], rows), ""]

    # 5. Run-to-run changes ----------------------------------------------------
    md += ["### Questions whose answers changed across runs", ""]
    unstable_count = {}
    for c in cfgs:
        lines = []
        for qid in questions:
            rs = sorted([s for s in by_cfg[c] if s["id"] == qid], key=lambda s: s["run"])
            if len(rs) < 2:
                continue
            reasons = []
            if len({s["correct"] for s in rs}) > 1:
                reasons.append("correctness changed (" + ", ".join(
                    f'run {s["run"]}: {"correct" if s["correct"] else "wrong"}' for s in rs) + ")")
            if len({s["refused"] for s in rs}) > 1:
                reasons.append("refused in some runs only")
            if len({s["grounded"] for s in rs}) > 1:
                reasons.append("citation correctness changed")
            if len({s["answering_agent"] for s in rs}) > 1:
                reasons.append("routed to different agents (" + ", ".join(
                    str(s["answering_agent"]) for s in rs) + ")")
            sims = [difflib.SequenceMatcher(None, norm(a["answer"]), norm(b["answer"])).ratio()
                    for a, b in combinations(rs, 2)]
            if sims and min(sims) < 0.6:
                reasons.append(f"wording changed substantially (min similarity {min(sims):.2f})")
            if reasons:
                lines.append(f"- **{qid}** ({questions[qid]['question']}): " + "; ".join(reasons))
        unstable_count[c] = sum(1 for line in lines if "correctness changed" in line)
        md += [f"**{label[c]}**", ""] + (lines or ["- No changes across runs."]) + [""]

    # 6. Observations derived from the numbers ---------------------------------
    obs = []
    acc = {c: sum(s["correct"] for s in by_cfg[c]) / len(by_cfg[c]) for c in cfgs}
    best = max(cfgs, key=acc.get)
    if len(cfgs) > 1:
        obs.append(f"Highest overall accuracy: **{label[best]}** ({100 * acc[best]:.1f}%); " + ", ".join(
            f"{label[c]} {100 * acc[c]:.1f}%" for c in cfgs if c != best) + ".")
    for c in cfgs:
        cat_acc = {cat: [s["correct"] for s in by_cfg[c] if s["category"] == cat] for cat in cats}
        cat_acc = {k: sum(v) / len(v) for k, v in cat_acc.items() if v}
        weakest = min(cat_acc, key=cat_acc.get)
        fails = Counter(s["failure"] for s in by_cfg[c] if s["failure"]).most_common(1)
        obs.append(f"{label[c]}: weakest category is **{weakest}** ({100 * cat_acc[weakest]:.1f}%)"
                   + (f"; most common failure is '{fails[0][0]}' ({fails[0][1]} responses)" if fails else "")
                   + f"; {unstable_count[c]} question(s) changed between correct and wrong across runs.")
    md += ["### Observations computed from the results", ""] + [f"- {o}" for o in obs] + [""]

    summary = "\n".join(md)
    (ROOT / "results" / "summary.md").write_text("# Evaluation results\n\n" + summary, encoding="utf-8")
    if REPORT.exists():
        text = REPORT.read_text(encoding="utf-8")
        if START in text and END in text:
            head, rest = text.split(START, 1)
            tail = rest.split(END, 1)[1]
            REPORT.write_text(f"{head}{START}\n{summary}\n{END}{tail}", encoding="utf-8")
    print(summary)
    print(f"\nWrote {out_csv}, results/summary.md and updated {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
