# RegIntel AI

RegIntel helps reviewers see how a proposed deadline affects an internal policy. It finds the closest clause, highlights the difference in days and suggests wording when the policy needs a shorter deadline.

## Try a policy review

1. Open `index.html` and select **Incident notification**.
2. Set the proposed deadline to three days. RegIntel retrieves policy IT-17 and highlights the seven-day gap.
3. Flag the case for review and export a JSON record with the clause, proposed edit and retrieval scores.

## How it works

BM25 ranks four fictional policy clauses. A calendar-day comparison checks the deadline in the top match. Python's `difflib` identifies the wording to change. Review flags stay in the current browser tab until reload.

## Development

Run `node test.cjs` to check retrieval, deadline comparisons and review flags. Run `python compare.py` to regenerate the edits in `changes.js`.

[Third-party notices](RegIntel-NOTICE.txt)
