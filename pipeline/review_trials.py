"""Measure the marginal effect of review gates on fixed ranking outputs."""

import json, time, statistics
from pathlib import Path
from workflow import execute


def benchmark():
    cases = json.loads(Path("cases.json").read_text())
    rows = json.loads(Path("results.json").read_text())["rows"]
    assert len(rows) == len(cases["cases"]) == 18
    policies = cases["policies"]
    report = {}

    def baseline(row):
        return row.get("citation") is not None

    def checked(row):
        return execute(row, policies)["status"] == "pending"

    for name, fn in [("single_pass", baseline), ("review_graph", checked)]:
        drafts = correct = 0
        timings = []
        mutations = {"quote": 0, "action": 0, "gap": 0}
        tested = 0
        for row, (question, days, gold) in zip(rows, cases["cases"]):
            assert (question, days) == (row["question"], row["days"])
            clean = {k: v for k, v in row.items() if k != "expected"}
            start = time.perf_counter()
            allowed = fn(clean)
            timings.append((time.perf_counter() - start) * 1000)
            if allowed:
                drafts += 1
                correct += int(
                    clean["citation"] == gold and clean["quote"] == policies.get(gold)
                )
            if "citation" in clean:
                tested += 1
                for key, value in [
                    ("quote", clean["quote"] + " Extra sentence."),
                    ("action", "Invented action"),
                    ("gap", clean["gap"] + 1),
                ]:
                    mutations[key] += int(not fn(dict(clean, **{key: value})))
        report[name] = dict(
            cases=len(rows),
            drafts=drafts,
            correct_citations=correct,
            escalated=len(rows) - drafts,
            mutations_per_type=tested,
            blocked=mutations,
            median_replay_ms=round(statistics.median(timings), 5),
        )
    print(report)
    Path("review_trials.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    benchmark()
