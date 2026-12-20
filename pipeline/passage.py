"""Local retrieval over a user-supplied UTF-8 policy, with verbatim citations."""

from privacyqa import embeddings, get_groups
import argparse
import numpy as np
import json
from pathlib import Path


def index(queries, passages, model="sentence-transformers/all-MiniLM-L6-v2"):
    texts = ["query: " + q for q in queries] + ["passage: " + p for p in passages]
    return embeddings(texts, model)


def search(q, passages, vectors):
    scores = (
        np.stack([vectors["passage: " + p] for p in passages]) @ vectors["query: " + q]
    )
    return [(int(i), float(scores[i])) for i in np.argsort(-scores, kind="stable")[:5]]


def benchmark(groups, model):
    queries = [rows[0][0] for rows in groups.values()]
    texts = [s for rows in groups.values() for _, s, *_ in rows]
    vectors = index(queries, texts, model)
    outcomes = []
    for rows in groups.values():
        found = search(rows[0][0], [r[1] for r in rows], vectors)
        if any(r[2] for r in rows):
            outcomes.append(
                next((j for j, (i, _) in enumerate(found, 1) if rows[i][2]), 0)
            )
    result = dict(
        questions=len(groups),
        scorable=len(outcomes),
        hit1=outcomes.count(1),
        hit5=sum(bool(k) for k in outcomes),
        mrr5=round(sum(1 / k for k in outcomes if k) / len(outcomes), 4),
    )
    print(result)
    Path("e5.json" if model.startswith("intfloat") else "prefixed.json").write_text(
        json.dumps(result, indent=2)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--dataset")
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--question")
    parser.add_argument("--e5", action="store_true")
    args = parser.parse_args()
    model = (
        "intfloat/e5-small-v2" if args.e5 else "sentence-transformers/all-MiniLM-L6-v2"
    )
    if args.benchmark:
        benchmark(get_groups(args.dataset), model)
    else:
        if not args.policy or not args.question:
            parser.error("Provide --policy and --question")
        clauses = {
            i: t.strip()
            for i, t in enumerate(
                args.policy.read_text(encoding="utf8").splitlines(), 1
            )
            if t.strip()
        }
        if not clauses:
            parser.error("Policy contains no clauses")
        passage = list(clauses.values())
        hits = search(args.question, passage, index([args.question], passage, model))
        print(
            json.dumps(
                [
                    dict(line=list(clauses)[i], quote=passage[i], similarity=score)
                    for i, score in hits
                ],
                indent=2,
            )
        )
