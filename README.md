# RegIntel AI

RegIntel helps reviewers see how a proposed deadline affects an internal policy. It finds the closest clause, highlights the difference in days and suggests wording when the policy needs a shorter deadline.

## Policy review example

![RegIntel dashboard with the incident notification scenario flagged for review](docs/policy-review.png)

The fictional rule requires notification within **3 days**. Policy IT-17 allows **10 days**, so RegIntel recommends shortening the deadline by **7 days**.

### Retrieval results

![BM25 scores for four clauses, with IT-17 ranked first at 4.24 and IT-22 second at 0.68](docs/retrieval.png)

[View the exported JSON review](docs/review.json) with the source clause, suggested edit, ranking and review flag.

## Try a policy review

1. Open `index.html` and select **Incident notification**.
2. Set the proposed deadline to three days. RegIntel retrieves policy IT-17 and highlights the seven-day gap.
3. Flag the case for review and export a JSON record with the clause, proposed edit and retrieval scores.

## How it works

BM25 ranks four fictional policy clauses. A calendar-day comparison checks the deadline in the top match. Python's `difflib` identifies the wording to change. Review flags stay in the current browser tab until reload.

## Development

Run `node test.cjs` to check retrieval, deadline comparisons and review flags. Run `python compare.py` to regenerate the edits in `changes.js`.

[Third-party notices](RegIntel-NOTICE.txt)
