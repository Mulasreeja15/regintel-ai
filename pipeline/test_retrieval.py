import unittest
from unittest.mock import patch
import passage
from consensus import lexical


class RetrievalTests(unittest.TestCase):
    def test_model_selection(self):
        with patch.object(passage, "embeddings") as embed:
            for model in (
                "intfloat/e5-small-v2",
                "sentence-transformers/all-MiniLM-L6-v2",
            ):
                passage.index(["who"], ["staff"], model)
                embed.assert_called_with(["query: who", "passage: staff"], model)

    def test_duplicates(self):
        vectors = {
            "query: q": [1.0, 0.0],
            "passage: a": [0.0, 1.0],
            "passage: b": [1.0, 0.0],
        }
        self.assertEqual(
            passage.search("q", ["a", "b", "b"], vectors),
            [(1, 1.0), (2, 1.0), (0, 0.0)],
        )

    def test_no_terms(self):
        self.assertEqual(lexical("retention", ["customer records"]), [])

    def test_loader(self):
        with patch("privacyqa.load", side_effect=RuntimeError) as loader:
            with self.assertRaises(RuntimeError):
                passage.embeddings(["one"], "intfloat/e5-small-v2")
            self.assertEqual(loader.call_args.args[0], "intfloat/e5-small-v2")
