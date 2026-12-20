# Regulatory Intelligence with Hybrid RAG & Agentic Workflows

[Try RegIntel live](https://sreeja-ml-demos.lustroustrout2049.chatgpt.site/regintel) · Search sample policies or your own text and export cited passages.

Review proposed policy changes against the original clause. The examples below replay 18 fictional requests through the review workflow.

## Screenshots

<img width="32%" alt="Review queue" src="screen0.jpg"> <img width="32%" alt="Source clause" src="screen1.jpg"> <img width="32%" alt="Rank disagreement" src="screen2.jpg"> 

Review queue · Source clause · Rank disagreement

Download [explore.html](explore.html) and open it in a browser to explore these saved results offline.

## Does a bigger encoder help?

Twelve-layer MiniLM found relevant evidence for 147 of 272 questions in its top five. The six-layer baseline with prefixes found 141. The larger model also lost 17 previously solved questions. [Compare ten retrieval experiments and the 36 altered-draft checks](pipeline/TRIALS.md).

## Who can approve a policy change?

[LangGraph workflow](pipeline/workflow.py) checks the quoted source, recalculates the deadline, then asks an independent review rule to verify rank agreement. Unsupported cases exit early. A supported draft pauses for a named reviewer who can approve, reject or request revision. The graph uses deterministic checks and an in-memory checkpoint. Decisions last for the current run and never change a policy automatically.

From pipeline, replay the stored ranking outputs without an API key or model download.

    pip install -r workflow-requirements.txt
    python workflow.py --case 1 --interactive
    python workflow.py --case 6
    python -m unittest test_workflow

For fresh retrieval, also install the existing pipeline dependencies and configure the search backend below. Then use the following command.

    python workflow.py --question "When do we notify customers about a security incident?" --days 3 --interactive

The 18 fictional cases yielded **11 drafts awaiting a decision and 7 escalations**. Case 6 shows a tradeoff. The reranker selected the expected clause, but both other rankings favored another clause. The workflow escalated it. These are replay results, separate from the PrivacyQA benchmark. Tests also simulate altered quotes, conflicting actions, missing candidates and all three human decisions.

## Can search find evidence in real policies?

The [PrivacyQA test split](https://github.com/AbhilashaRavichander/PrivacyQA_EMNLP) contains 400 questions across eight policies. For each question, search covers sentences in its own policy. A sentence qualifies when relevant votes outnumber irrelevant votes. **272 questions** have at least one qualifying sentence. The other 128 are excluded from hit rates and remain an open abstention test.

| Retrieval method | Hit at 1 | Hit within 5 | MRR at 5 |
| --- | ---: | ---: | ---: |
| BM25 | 30 | 88 | 0.1869 |
| MiniLM | 70 | 134 | 0.3447 |
| Rank fusion | 61 | 133 | 0.3093 |
| Cross-encoder reranking | 54 | 123 | 0.2926 |
| Consensus | 61 | 124 | 0.3099 |
| E5-small-v2 | 61 | 134 | 0.3222 |
| MiniLM with query and passage prefixes | 72 | 141 | 0.3547 |

Each hit counts a question with relevant evidence at the indicated depth. MRR averages the reciprocal of the first relevant rank, with zero for misses. Prefixed MiniLM found evidence for **51.8%** within five results and missed 131 questions. This exploratory comparison uses the same test split for model selection. It measures retrieval only. Deadline extraction and approval decisions have separate fictional tests below.

After installing pipeline/requirements.txt, run from the pipeline directory. The benchmark downloads and verifies the source dataset. For local policy search use one clause per line in a UTF-8 text file.

    python privacyqa.py
    python passage.py --benchmark
    python passage.py --benchmark --e5
    python passage.py --policy clauses.txt --question "When must customers be notified?"
    python -m unittest test_retrieval

[Ranking results](pipeline/privacyqa.json) · [Prefixed MiniLM](pipeline/prefixed.json) · [E5](pipeline/e5.json)

## Live browser demo

Import a small text file, inspect the five closest clauses and export line-numbered evidence as JSON. The browser uses standard MiniLM. The Python command uses prefixed MiniLM by default and accepts --e5.


Ask a new question against 12 sample policies or paste up to 24 clauses. The browser uses MiniLM cosine similarity with an English WordPiece tokenizer and a 128-token cap. The hybrid ranking and review workflow runs separately in Python. Inputs stay on the device. From the repository root, run the following with Python 3 and open http://localhost:8000. The setup script downloads hash-verified model and runtime files.

    python setup_browser.py
    python -m http.server 8000 --bind 127.0.0.1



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
