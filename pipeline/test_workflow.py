import json, unittest
from pathlib import Path
from workflow import execute

rows = json.loads(Path("results.json").read_text())["rows"]
policies = json.loads(Path("cases.json").read_text())["policies"]


class Cases(unittest.TestCase):
    def test_replay(self):
        output = [execute(r, policies) for r in rows]
        self.assertEqual(sum(r["status"] == "pending" for r in output), 11)
        for row, result in zip(rows, output):
            if result["status"] == "pending":
                self.assertEqual(row["citation"], row["expected"])
            else:
                self.assertEqual(result["status"], "escalated")

    def test_corruption(self):
        for change in [
            dict(quote="altered"),
            dict(gap=19),
            dict(days=-1),
            dict(dense=[]),
            dict(hybrid=["other"], dense=["other"]),
        ]:
            self.assertEqual(
                execute(dict(rows[0], **change), policies, lambda _: self.fail())[
                    "status"
                ],
                "escalated",
            )

    def test_human(self):
        for choice, status in [
            ("approve", "approved"),
            ("reject", "rejected"),
            ("revise", "revision_requested"),
        ]:
            self.assertEqual(
                execute(rows[0], policies, lambda _: dict(name="test", choice=choice))[
                    "status"
                ],
                status,
            )
