"""Fuse independent ranked lists without treating raw logits as probabilities."""

from math import log
from collections import Counter
import re


def lexical(query, texts):
    def tokens(text):
        return re.findall(r"[a-z0-9]+", text.lower())

    counts = [Counter(tokens(s)) for s in texts]
    n = len(texts)
    mean = sum(sum(c.values()) for c in counts) / max(n, 1) or 1
    scores = [0.0] * n
    for word in sorted(set(tokens(query))):
        df = sum(word in c for c in counts)
        idf = log(1 + (n - df + 0.5) / (df + 0.5))
        for i, c in enumerate(counts):
            f = c[word]
            scores[i] += (
                idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * sum(c.values()) / mean))
            )
    return [i for i in sorted(range(n), key=lambda i: -scores[i]) if scores[i] > 0]


def combine(*lists, limit=5):
    # Give early positions more weight for short candidate lists.
    scores = Counter()
    for order in lists:
        for rank, k in enumerate(order, 1):
            scores[k] += 1 / (5 + rank)
    return sorted(scores, key=lambda k: -scores[k])[:limit]
