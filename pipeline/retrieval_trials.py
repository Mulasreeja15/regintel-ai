"""Compare retrieval encoders, fixed query wording and pooled passage context."""

import csv, hashlib, io, json, sys, os, time
from pathlib import Path
from urllib.request import urlopen
from collections import defaultdict
import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

URL = "https://raw.githubusercontent.com/AbhilashaRavichander/PrivacyQA_EMNLP/5178ff3eaf61cbdaea03d85ff23b676b3fea451f/data/policy_test_data.csv"


def read(path=None):
    raw = Path(path).read_bytes() if path else urlopen(URL, timeout=120).read()
    if (
        hashlib.sha256(raw).hexdigest()
        != "3822409246bfc733cdb17bb7bea85a92d906d76dae48763350c3306ee24a924a"
    ):
        raise ValueError("Dataset changed")
    groups = defaultdict(list)
    for r in csv.DictReader(io.StringIO(raw.decode()), delimiter="\t"):
        votes = [r[f"Ann{i}"] for i in range(1, 7)]
        groups[r["QueryID"]].append(
            (
                r["Query"],
                r["Segment"],
                votes.count("Relevant") > votes.count("Irrelevant"),
            )
        )
    return list(groups.values())


def wording(q, mode):
    return [
        q,
        "query: " + q,
        "What does the privacy policy say about " + q.rstrip("?") + "?",
    ][mode]


@torch.inference_mode()
def encode(name, texts):
    source = (
        str(Path(os.environ["MODEL_DIR"]) / name)
        if "MODEL_DIR" in os.environ
        else "sentence-transformers/" + name
    )
    model = AutoModel.from_pretrained(source).eval()
    tok = AutoTokenizer.from_pretrained(source)
    seq = sorted(set(texts), key=lambda s: (len(s), s))
    out = {}
    start = time.perf_counter()
    for i in range(0, len(seq), 32):
        batch = seq[i : i + 32]
        t = tok(
            batch, padding=True, truncation=True, max_length=256, return_tensors="pt"
        )
        mask = t.attention_mask.unsqueeze(-1)
        v = (model(**t).last_hidden_state * mask).sum(1) / mask.sum(1)
        out.update(zip(batch, torch.nn.functional.normalize(v).numpy()))
    return out, round(time.perf_counter() - start, 2)


def contextual(v, k):
    if k == 1:
        return v
    sums = np.vstack([np.zeros((1, v.shape[1])), np.cumsum(v, axis=0, dtype=float)])
    i = np.arange(len(v))
    avg = sums[np.minimum(i + 1 + k // 2, len(v))] - sums[np.maximum(0, i - k // 2)]
    return avg / np.maximum(np.linalg.norm(avg, axis=1, keepdims=True), 1e-9)


def trial(groups, vec, mode, k):
    ranks = []
    timings = []
    for rows in groups:
        q = wording(rows[0][0], mode)
        mat = contextual(
            np.stack([vec[("passage: " if mode == 1 else "") + s] for _, s, _ in rows]),
            k,
        )
        start = time.perf_counter_ns()
        order = np.argsort(-(mat @ vec[q]), kind="stable")[:5]
        timings.append((time.perf_counter_ns() - start) / 1000)
        if any(row[2] for row in rows):
            ranks.append(next((j for j, i in enumerate(order, 1) if rows[i][2]), 0))
    assert len(ranks) == 272
    return ranks, round(float(np.median(timings)), 2)


def run(groups):
    report = {}
    for name in ["all-MiniLM-L6-v2", "all-MiniLM-L12-v2"]:
        texts = [wording(rows[0][0], j) for rows in groups for j in range(3)]
        texts.extend(
            prefix + s
            for rows in groups
            for _, s, _ in rows
            for prefix in ("", "passage: ")
        )
        vec, seconds = encode(name, texts)
        report[name] = dict(batch_seconds=seconds, unique_texts=len(vec), trials=[])
        for mode, k in [(0, 1), (1, 1), (2, 1), (1, 3), (1, 5)]:
            ranks, us = trial(groups, vec, mode, k)
            hits = np.array(ranks) > 0
            if mode == 1 and k == 1 and name == "all-MiniLM-L6-v2":
                baseline = hits
            if mode == 0 and name == "all-MiniLM-L6-v2":
                baseline = np.array(trial(groups, vec, 1, 1)[0]) > 0
            diff = hits.astype(int) - baseline
            boot = (
                np.random.default_rng(42).choice(diff, (5000, len(diff))).mean(axis=1)
            )
            result = dict(
                query=["raw", "prefix", "reword"][mode],
                window=k,
                hit1=ranks.count(1),
                hit5=int(hits.sum()),
                mrr5=round(sum(1 / j for j in ranks if j) / len(ranks), 4),
                gained=int((diff > 0).sum()),
                lost=int((diff < 0).sum()),
                paired_delta95_pp=np.round(
                    np.percentile(boot, [2.5, 97.5]) * 100, 2
                ).tolist(),
                median_rank_us=us,
            )
            report[name]["trials"].append(result)
            print(name, mode, k, result["hit5"], flush=True)
        Path("retrieval_trials.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    run(read(sys.argv[1] if len(sys.argv) > 1 else None))
