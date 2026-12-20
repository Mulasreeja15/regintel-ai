# When does a longer passage help?

The search experiment measures whether one of the five returned sentences has more relevant than irrelevant votes. The PrivacyQA test file contains 400 questions. The same 272 with a majority-supported answer are scored in every row. Each search stays within the question's policy. This is exploratory reuse of a test set, with no independent confirmation on new policies.

| MiniLM layers | Question format | Context sentences | Hits in 5 | MRR@5 |
| --- | --- | ---: | ---: | ---: |
| 6 | Original | 1 | 134 | .3447 |
| 6 | Prefixes | 1 | 141 | .3547 |
| 6 | Reworded | 1 | 71 | .1313 |
| 6 | Prefixes | 3 | 143 | .3432 |
| 6 | Prefixes | 5 | 131 | .3029 |
| 12 | Original | 1 | 147 | .3734 |
| 12 | Prefixes | 1 | 142 | .3618 |
| 12 | Reworded | 1 | 98 | .2265 |
| 12 | Prefixes | 3 | 138 | .3622 |
| 12 | Prefixes | 5 | 124 | .3170 |

The 12-layer model with original questions gained 23 hits and lost 17 relative to six layers with prefixes. Its net gain was 2.21 percentage points. A paired bootstrap over 5,000 question resamples gave a 95% interval from −2.21 to +6.62 points. This ignores correlation within policies and selection across trials. Keep the smaller default and try the larger model separately.

Prefixes add “query” and “passage” to their respective inputs. Rewording wraps the question in “What does the privacy policy say about …?” without prefixes. It hurt both encoders. For context windows, neighboring sentence vectors are pooled in file order, normalized and assigned to the center sentence. Only that sentence counts as a hit. The experiment tests pooled context, not concatenated token chunks.

[Full retrieval results](retrieval_trials.json) include CPU batch encoding time for 3,638 unique texts and median ranking time over precomputed vectors. Timings came from a shared CPU with other jobs running. Local inference made no paid API calls.

## What does the second check cost?

The comparison replays 18 fictional cases from the same saved ranks. The single pass accepts every upstream draft with a citation. The LangGraph workflow rechecks the source, proposed change and support from other rankings. Both exclude the expected label from decisions.

| Review path | Drafts | Correct citations | Escalations | Altered drafts blocked |
| --- | ---: | ---: | ---: | ---: |
| Upstream decision only | 12 | 12 | 6 | 0/36 |
| With review graph | 11 | 11 | 7 | 36/36 |

The extra escalation was a correct match. The graph traded coverage for consistency checks. Each of 12 drafts was altered three times, changing one quote, action or deadline gap at a time. These injected errors measure validation rules only. No generative agent or hallucination rate was evaluated. [Replay timings](review_trials.json) exclude retrieval and the human response.

## Run from pipeline

Use Python 3.12, CPU PyTorch 2.7.1, Transformers 4.53.3, NumPy 2.2.6 and workflow-requirements.txt. The first retrieval run downloads model files and verifies the [PrivacyQA dataset](https://github.com/AbhilashaRavichander/PrivacyQA_EMNLP) by checksum. Results overwrite the corresponding JSON files.

    python retrieval_trials.py
    python review_trials.py
    python -m unittest test_trials test_workflow
    python find_evidence.py clauses.txt "When are customers notified?"

The last command takes one clause per line and returns up to five exact lines with cosine scores. It does not generate answers.
