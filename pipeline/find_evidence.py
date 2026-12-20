"""Try the unprefixed 12-layer encoder without replacing the default search."""

import argparse, json
from pathlib import Path
import numpy as np
from retrieval_trials import encode


def retrieve(text, question):
    clauses = [(i, t.strip()) for i, t in enumerate(text.splitlines(), 1) if t.strip()]
    if not clauses or not question.strip():
        raise ValueError("Empty query or document")
    vec, _ = encode("all-MiniLM-L12-v2", [question] + [t for _, t in clauses])
    scores = np.stack([vec[t] for _, t in clauses]) @ vec[question]
    return [
        dict(line=clauses[i][0], quote=clauses[i][1], score=round(float(scores[i]), 5))
        for i in np.argsort(-scores, kind="stable")[:5]
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("policy", type=Path)
    parser.add_argument("question")
    args = parser.parse_args()
    print(
        json.dumps(
            retrieve(args.policy.read_text(encoding="utf8"), args.question), indent=2
        )
    )
