from pathlib import Path
import json
from review import ReviewAgent

cases = json.loads(Path("cases.json").read_text())
results = json.loads(Path("results.json").read_text())
reviewer = ReviewAgent()
decisions = []
assert len(results["rows"]) == len(cases["cases"])
for (q, days, gold), row in zip(cases["cases"], results["rows"]):
    assert (q, days, gold) == (row["question"], row["days"], row["expected"])
    decision = reviewer.decide(row, cases["policies"])
    if decision["route"] == "draft":
        assert gold == row["citation"]
        assert (
            reviewer.decide(dict(row, quote="wrong"), cases["policies"])["route"]
            == "escalate"
        )
    if gold is None:
        assert decision["route"] == "escalate"
    decisions.append(decision)
print(sum(d["route"] == "draft" for d in decisions), "drafts")
Path("decisions.json").write_text(json.dumps(decisions, indent=2))
