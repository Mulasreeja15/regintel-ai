"""Replay ranked evidence or run live retrieval with a human checkpoint."""

import json, re, argparse
from typing import TypedDict
from pathlib import Path
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command
from review import ReviewAgent


class Case(TypedDict, total=False):
    row: dict
    policies: dict
    reason: str
    status: str
    draft: str
    trace: list
    reviewer: str


def evidence(state):
    row = state["row"]
    code = row.get("citation")
    valid = bool(
        code and row.get("quote") and state["policies"].get(code) == row["quote"]
    )
    return dict(
        status="verified" if valid else "escalated",
        reason="Source matched"
        if valid
        else row.get("reason", "Missing or altered source"),
        trace=["evidence"],
    )


def analyze(state):
    r = state["row"]
    limits = re.findall(r"within (\d+) days?\b", r["quote"])
    days = r.get("days")
    trace = state["trace"] + ["deadline"]
    if len(limits) != 1 or type(days) != int or days < 1:
        return dict(status="escalated", reason="Ambiguous deadline", trace=trace)
    gap = int(limits[0]) - days
    action = f"Shorten by {gap} day(s)" if gap > 0 else "Deadline already met by policy"
    if gap != r.get("gap") or action != r.get("action"):
        return dict(
            status="escalated", reason="Inconsistent proposed action", trace=trace
        )
    return dict(
        status="checked",
        draft=f"{r['citation']} | {r['quote']} | Requested limit {days} days | {action}",
        trace=trace,
    )


def critique(state):
    row = state["row"]
    trace = state["trace"] + ["critic"]
    if (
        not all(row.get(k) for k in ["dense", "hybrid", "reranked"])
        or row["reranked"][0] != row["citation"]
    ):
        return dict(
            status="escalated", reason="Missing rank support", draft="", trace=trace
        )
    verdict = ReviewAgent().decide(row, state["policies"])
    ok = verdict["route"] == "draft"
    return dict(
        status="pending" if ok else "escalated",
        reason=verdict["reason"],
        draft=state["draft"] if ok else "",
        trace=trace,
    )


def human(state):
    reply = interrupt(dict(question=state["row"]["question"], evidence=state["draft"]))
    if (
        reply.get("choice") not in ("approve", "reject", "revise")
        or not reply.get("name", "").strip()
    ):
        raise ValueError("Reviewer and valid decision required")
    return dict(
        status={
            "approve": "approved",
            "reject": "rejected",
            "revise": "revision_requested",
        }[reply["choice"]],
        reviewer=reply["name"],
        trace=state["trace"] + ["human"],
    )


def graph():
    g = StateGraph(Case)
    for fn in (evidence, analyze, critique, human):
        g.add_node(fn)
    g.add_edge(START, "evidence")
    for current, next_node in [
        ("evidence", "analyze"),
        ("analyze", "critique"),
        ("critique", "human"),
    ]:
        g.add_conditional_edges(
            current, lambda s: s["status"] == "escalated", {True: END, False: next_node}
        )
    g.add_edge("human", END)
    return g.compile(checkpointer=InMemorySaver())


def execute(row, policies, decide=None):
    app = graph()
    config = {"configurable": {"thread_id": "case"}}
    clean = {k: v for k, v in row.items() if k != "expected"}
    result = app.invoke(dict(row=clean, policies=policies), config)
    if result.get("__interrupt__") and decide:
        result = app.invoke(
            Command(resume=decide(result["__interrupt__"][0].value)), config
        )
    return {
        k: v for k, v in result.items() if k not in ("row", "policies", "__interrupt__")
    }


def ask(prompt):
    print(json.dumps(prompt, indent=2))
    return dict(
        name=input("Reviewer name > "), choice=input("approve / reject / revise > ")
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", type=int, choices=range(1, 19), default=1)
    parser.add_argument("--question")
    parser.add_argument("--days", type=int)
    parser.add_argument("--interactive", action="store_true")
    args = parser.parse_args()
    policies = json.loads(Path("cases.json").read_text())["policies"]
    if args.question:
        from review import inspect

        if not args.days:
            parser.error("Provide --days")
        row = inspect(args.question, args.days)["result"]
    else:
        row = json.loads(Path("results.json").read_text())["rows"][args.case - 1]
    print(
        json.dumps(execute(row, policies, ask if args.interactive else None), indent=2)
    )
