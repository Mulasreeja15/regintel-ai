"""Rebuild changes.js. Adapted from PoliRAG, see RegIntel-NOTICE.txt."""
import re, difflib, json
def _tokens(text: str) -> list[str]:
    return re.findall(r"\S+", text)



def word_changes(a: str, b: str, limit: int = 12) -> list[tuple[str, str]]:
    """Replaced / inserted / deleted word spans, e.g. ``("30 calendar days", "45 calendar days")``."""
    ta, tb = _tokens(a), _tokens(b)
    out: list[tuple[str, str]] = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if op != "equal":
            ctx_a = " ".join(ta[max(i1 - 1, 0) : i2 + 1])
            ctx_b = " ".join(tb[max(j1 - 1, 0) : j2 + 1])
            out.append((ctx_a if i2 > i1 else "", ctx_b if j2 > j1 else ""))
    return out[:limit]



def span(n):
    return f"within {n} day" + ("" if n==1 else "s")
assert word_changes(span(10),span(10))==[]
assert word_changes(span(10),span(3))==[('within 10 days','within 3 days')]
with open('changes.js','w') as out:
    out.write('const revisions='+json.dumps([[word_changes(span(old),span(new)) for new in range(1,31)] for old in (10,7,3)])+';')
