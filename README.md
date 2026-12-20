# RegIntel AI

Open index.html in a browser. All data and calculations stay on your device. Run the logic tests with `node test.cjs` from this directory.

Choose a fictional regulation and change the proposed deadline. BM25 retrieves the closest of four clauses. A numeric rule compares deadlines in days. Flag a scenario and export a JSON snapshot of the evidence and ranking. Flags reset on reload.

## Limitations

This small example assumes one deadline per clause and uses keyword overlap. It cannot interpret legal exceptions or determine compliance.

Related work: [RegDelta](https://github.com/TanyaChhikara/RegDelta-Regulatory-Change-Impact-Analyzer) and [PoliRAG](https://github.com/ashiksharonm/PoliRAG-Enterprise-Policy-Compliance-Intelligence-Engine).

## Adapted components

Run `python compare.py` to rebuild the deadline edits. Word comparisons use Python difflib. The three reference deadlines follow the menu order.

Adapted from https://github.com/ashiksharonm/PoliRAG-Enterprise-Policy-Compliance-Intelligence-Engine/blob/7b611178007664b4e6224a5a29be6bc70c810270/src/impact/diff.py
Word-level comparison was adapted for plain strings and deadline revisions.

See RegIntel-NOTICE.txt for the original MIT terms.
