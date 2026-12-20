# RegIntel AI — Regulatory Change Analysis with Hybrid Search & Reranking

**When two search methods disagree, should the system still suggest a policy edit?** RegIntel turns that question into a review queue. A draft needs a retrievable source, a clear deadline and enough agreement between rankers.

## Live browser demo

Ask a new question against 12 sample policies or paste up to 24 clauses. The browser uses MiniLM cosine similarity with an English WordPiece tokenizer and a 128-token cap. The hybrid ranking and review workflow runs separately in Python. Inputs stay on the device. From the repository root, run the following with Python 3 and open http://localhost:8000. The setup script downloads hash-verified model and runtime files.

    python setup_browser.py
    python -m http.server 8000 --bind 127.0.0.1

![Live demo](docs/live.png)

![Interactive evidence explorer](docs/benchmark.png)

## Where the review gate matters

For “When do we tell clients about a breach?”, hybrid search finds the correct security notification policy. The cross-encoder instead ranks complaint resolution first. The confidence gate holds the case for review.

For “How quickly must a complaint be resolved?”, fusion selects the acknowledgement policy. Reranking finds the resolution clause. The second-opinion check holds the draft when the dense index disagrees.

## Results on fictional policy cases

| Method | First choice correct | Correct in top three | MRR@5 |
| --- | ---: | ---: | ---: |
| PostgreSQL text search | 6/16 | 6/16 | 0.375 |
| MiniLM + pgvector | 15/16 | 16/16 | 0.969 |
| Reciprocal rank fusion | 15/16 | 16/16 | 0.969 |
| TinyBERT reranking | 14/16 | 15/16 | 0.922 |

The benchmark adds two unrelated requests to 16 labeled queries. The final review gate issued **11 drafts with correct clause IDs** and held seven cases, including both unrelated requests. This small authored evaluation tests retrieval and routing. A person reviews the actual policy decision.

[Cases](pipeline/cases.json) · [Rankings and scores](pipeline/results.json) · [Decision traces](pipeline/decisions.json)

## Architecture

- LlamaIndex converts each short clause into one source-linked node. MiniLM embeds the nodes and questions.
- An embedded PostgreSQL database (PGlite with pgvector) retrieves text and cosine matches. Reciprocal rank fusion selects five candidates.
- A ranking agent scores pairs with a cross-encoder. An evidence agent checks the score, margin and number of deadlines. A review agent verifies the citation and requests a second vote if the lead candidate changed.
- These are bounded Python decision steps with local models and explicit rules. The UI displays saved runs so readers can explore them without model downloads.

## Run a new case

Use Python 3.12 in a virtual environment and Node 22 or later. The first run downloads [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and [TinyBERT](https://huggingface.co/cross-encoder/ms-marco-TinyBERT-L-2-v2). To use local copies, set MODEL_DIR to the parent of the two model folders.

```sh
cd pipeline
npm ci
python -m pip install -r requirements.txt
python review.py "How quickly should a bank notify affected customers of a security incident?" 2
python evaluate.py
python audit.py
```

The CLI returns the proposed deadline, evidence, ranked candidates and final route. The browser example below uses a separate lightweight simulator.

## Try a policy review

1. Open `index.html` and select **Incident notification**.
2. Set the proposed deadline to three days. RegIntel retrieves policy IT-17 and highlights the seven-day gap.
3. Flag the case for review and export a JSON record with the clause, proposed edit and retrieval scores.

## How the browser simulator works

BM25 ranks four fictional policy clauses. A calendar-day comparison checks the deadline in the top match. Python's `difflib` identifies the wording to change. Review flags stay in the current browser tab until reload.

## Development

Run `node test.cjs` to check retrieval, deadline comparisons and review flags. Run `python compare.py` to regenerate the edits in `changes.js`.

[Third-party notices](RegIntel-NOTICE.txt)
