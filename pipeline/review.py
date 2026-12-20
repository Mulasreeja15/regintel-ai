"""Audit the top recommendation independently before releasing it."""

import json
from pathlib import Path


class ReviewAgent:
    def decide(self, row, policies):
        trace = [
            "Retrieve six candidates per index",
            "Fuse ranks",
            "Rerank five clauses",
        ]
        if "citation" not in row:
            trace.append("Ask reviewer to resolve uncertainty")
            return dict(route="escalate", reason=row["reason"], trace=trace)
        code = row["citation"]
        trace.append("Verify quoted text against source ID")
        if row["quote"] != policies.get(code):
            return dict(route="escalate", reason="Citation mismatch", trace=trace)
        if row["hybrid"][0] != code:
            trace.append("Request second opinion from dense index")
            if row["dense"][0] != code:
                return dict(
                    route="escalate",
                    reason="No second vote for this clause",
                    trace=trace,
                )
        trace.append("Prepare evidence for reviewer")
        return dict(route="draft", reason=row["action"], trace=trace)


def inspect(question, days):
    from evaluate import run

    if not question.strip() or days < 1:
        raise ValueError("Supply a question and positive day count")
    policies = json.loads(Path("cases.json").read_text())["policies"]
    row = next(run(policies, [(question, days)]))
    return dict(result=row, decision=ReviewAgent().decide(row, policies))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("days", type=int)
    args = parser.parse_args()
    print(json.dumps(inspect(args.question, args.days), indent=2))
