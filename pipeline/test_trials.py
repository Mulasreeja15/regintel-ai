import json, unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from find_evidence import retrieve
from retrieval_trials import contextual


class TrialChecks(unittest.TestCase):
    def test_windows(self):
        v = np.eye(5)
        x = contextual(v, 3)
        np.testing.assert_allclose(x[0], [2**-0.5, 2**-0.5, 0, 0, 0])
        np.testing.assert_allclose(x[-1], [0, 0, 0, 2**-0.5, 2**-0.5])

    def test_lines(self):
        with patch(
            "find_evidence.encode",
            return_value=({"a": np.array([1, 0]), "b": np.array([0, 1])}, 0),
        ):
            self.assertEqual(retrieve("a\n\nb", "b")[0]["line"], 3)

    def test_counts(self):
        for model in json.loads(Path("retrieval_trials.json").read_text()).values():
            for t in model["trials"]:
                self.assertEqual(t["hit5"], 141 + t["gained"] - t["lost"])
                self.assertLessEqual(t["hit1"], t["hit5"])
