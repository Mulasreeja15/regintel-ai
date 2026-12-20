"""Run a document-scoped retrieval benchmark against the PrivacyQA test split."""

import csv, hashlib, io, json, sys
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen
import torch
import numpy as np
from evaluate import load, AutoModel, RankingAgent
from consensus import lexical, combine

URL = "https://raw.githubusercontent.com/AbhilashaRavichander/PrivacyQA_EMNLP/5178ff3eaf61cbdaea03d85ff23b676b3fea451f/data/policy_test_data.csv"
SHA = "3822409246bfc733cdb17bb7bea85a92d906d76dae48763350c3306ee24a924a"


def get_groups(source=None):
    raw = Path(source).read_bytes() if source else urlopen(URL, timeout=120).read()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Unexpected PrivacyQA data")
    groups = defaultdict(list)
    for r in csv.DictReader(io.StringIO(raw.decode()), delimiter="\t"):
        votes = [r[f"Ann{i}"] for i in range(1, 7)]
        gold = votes.count("Relevant") > votes.count("Irrelevant")
        groups[r["QueryID"]].append((r["Query"], r["Segment"], gold, r["DocID"]))
    return groups


@torch.inference_mode()
def embeddings(texts, model_name="sentence-transformers/all-MiniLM-L6-v2"):
    tok, model = load(model_name, AutoModel)
    out = {}
    seq = sorted(set(texts), key=lambda t: (len(t), t))
    for i in range(0, len(seq), 32):
        batch = seq[i : i + 32]
        t = tok(
            batch, padding=True, truncation=True, max_length=256, return_tensors="pt"
        )
        mask = t.attention_mask.unsqueeze(-1)
        v = (model(**t).last_hidden_state * mask).sum(1) / mask.sum(1)
        out.update(zip(batch, torch.nn.functional.normalize(v).numpy()))
    return out


def rank(q, docs, vectors, ranker):
    # Exact cosine search over the current policy only.
    similarity = np.stack([vectors[d] for d in docs]) @ vectors[q]
    dense = np.argsort(-similarity, kind="stable")[:10].tolist()
    bm = lexical(q, docs)[:10]
    pool = combine(dense, bm, limit=10)
    pairs = ranker.run(q, pool, docs)
    cross = [k for k, _ in pairs]
    return dict(
        bm25=bm,
        dense=dense,
        fusion=pool,
        reranked=cross,
        consensus=combine(dense, bm, cross),
    )


def evaluate(groups):
    vectors = embeddings(
        [s for rows in groups.values() for q, d, *_ in rows for s in (q, d)]
    )
    ranker = RankingAgent()
    ranks = defaultdict(list)
    unique = set()
    for i, rows in enumerate(groups.values()):
        q = rows[0][0]
        unique.add(rows[0][3])
        orders = rank(q, [r[1] for r in rows], vectors, ranker)
        relevant = {idx for idx, r in enumerate(rows) if r[2]}
        if relevant:
            for name, order in orders.items():
                ranks[name].append(
                    next((j for j, k in enumerate(order[:5], 1) if k in relevant), 0)
                )
        if i % 50 == 49:
            print("Scored", i + 1, flush=True)
    metrics = {}
    for key, rr in ranks.items():
        metrics[key] = {
            "hit1": rr.count(1),
            "hit5": sum(bool(i) for i in rr),
            "mrr5": round(sum(1 / i for i in rr if i) / len(rr), 4),
        }
    return dict(
        questions=len(groups),
        policies=len(unique),
        scorable=len(ranks["dense"]),
        no_majority_match=len(groups) - len(ranks["dense"]),
        scores=metrics,
    )


if __name__ == "__main__":
    groups = get_groups(sys.argv[1] if len(sys.argv) > 1 else None)
    summary = evaluate(groups)
    print(summary)
    Path("privacyqa.json").write_text(json.dumps(summary, indent=2))
