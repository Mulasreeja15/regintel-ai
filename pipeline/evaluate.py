"""Local, bounded retrieval workflow. Gold labels enter scoring only."""

from pathlib import Path
import json, subprocess, os, re
import torch
from transformers import AutoModel, AutoTokenizer, AutoModelForSequenceClassification
from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter


def load(name, cls):
    root = os.getenv("MODEL_DIR")
    source = str(Path(root) / name.split("/")[-1]) if root else name
    return AutoTokenizer.from_pretrained(source), cls.from_pretrained(source).eval()


@torch.inference_mode()
def encode(texts):
    tokenizer, model = load("sentence-transformers/all-MiniLM-L6-v2", AutoModel)
    batch = tokenizer(
        texts, padding=True, truncation=True, max_length=256, return_tensors="pt"
    )
    mask = batch.attention_mask.unsqueeze(-1)
    pooled = (model(**batch).last_hidden_state * mask).sum(1) / mask.sum(1)
    return torch.nn.functional.normalize(pooled).tolist()


def retrieve(policies, questions):
    docs = [Document(text=v, id_=k) for k, v in policies.items()]
    nodes = SentenceSplitter(chunk_size=128, chunk_overlap=12).get_nodes_from_documents(
        docs
    )
    assert len(nodes) == len(docs), "Keep each clause within the node budget"
    vectors = encode([n.text for n in nodes] + questions)
    payload = dict(
        policies=[[n.ref_doc_id, n.text, v] for n, v in zip(nodes, vectors)],
        queries=list(zip(questions, vectors[len(nodes) :])),
    )
    return json.loads(
        subprocess.check_output(
            ["node", "search.mjs"], input=json.dumps(payload), text=True
        )
    )


def fuse(lists):
    points = {}
    for ids in lists:
        for rank, code in enumerate(ids, 1):
            points[code] = points.get(code, 0) + 1 / (60 + rank)
    return sorted(points, key=lambda k: -points[k])[:5]


class RankingAgent:
    def __init__(self):
        self.tok, self.net = load(
            "cross-encoder/ms-marco-TinyBERT-L-2-v2", AutoModelForSequenceClassification
        )

    @torch.inference_mode()
    def run(self, q, ids, policies):
        batch = self.tok(
            [q] * len(ids),
            [policies[k] for k in ids],
            padding=True,
            truncation=True,
            max_length=256,
            return_tensors="pt",
        )
        scores = self.net(**batch).logits.flatten().tolist()
        return sorted(zip(ids, scores), key=lambda x: -x[1])


class EvidenceAgent:
    def run(self, row, policies):
        code, score = row["ranked"][0]
        margin = score - row["ranked"][1][1]
        if score < 0 or margin < 1:
            return dict(action="Human review", reason="Weak match or competing clauses")
        quote = policies[code]
        deadlines = re.findall(r"within (\d+) days?\b", quote)
        if len(deadlines) != 1:
            return dict(action="Human review", reason="Ambiguous deadline")
        gap = int(deadlines[0]) - row["days"]
        return dict(
            action=f"Shorten by {gap} day(s)"
            if gap > 0
            else "Deadline already met by policy",
            citation=code,
            quote=quote,
            gap=gap,
        )


def run(policies, requests):
    hits = retrieve(policies, [q for q, d in requests])
    ranker = RankingAgent()
    audit = EvidenceAgent()
    for (q, d), lists in zip(requests, hits):
        ids = fuse(lists)
        ranked = ranker.run(q, ids, policies)
        row = dict(
            question=q,
            days=d,
            keyword=lists[0],
            dense=lists[1],
            hybrid=ids,
            ranked=ranked,
            reranked=[k for k, s in ranked],
        )
        row.update(audit.run(row, policies))
        yield row


def evaluate(data):
    policies = data["policies"]
    rows = list(run(policies, [(q, d) for q, d, _ in data["cases"]]))
    for row, (_, _, gold) in zip(rows, data["cases"]):
        row["expected"] = gold
        if "citation" in row:
            assert row["quote"] == policies[row["citation"]]
    known = [r for r in rows if r["expected"]]
    results = {}
    for mode in ["keyword", "dense", "hybrid", "reranked"]:
        ranks = [
            r[mode].index(r["expected"]) + 1 if r["expected"] in r[mode] else 999
            for r in known
        ]
        results[mode] = dict(
            top1=ranks.count(1),
            top3=sum(i <= 3 for i in ranks),
            mrr5=round(sum(1 / i for i in ranks if i <= 5) / len(known), 3),
        )
    answered = [r for r in rows if "citation" in r]
    results.update(
        issued=len(answered),
        correct=sum(r["citation"] == r["expected"] for r in answered),
        escalated=len(rows) - len(answered),
        unmatched_escalated=sum(
            not r["expected"] and "citation" not in r for r in rows
        ),
    )
    return dict(metrics=results, rows=rows)


if __name__ == "__main__":
    result = evaluate(json.loads(Path("cases.json").read_text()))
    print(result["metrics"])
    Path("results.json").write_text(json.dumps(result, indent=2))
