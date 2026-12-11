import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
s = src.read_text(encoding="utf-8")
for old, new in [
    ("border-bottom: 3px solid transparent;", "border-bottom: 2px solid transparent;"),
    ("padding: 8px 2px 5px;", "padding: 8px 2px 6px;"),
    ("font-weight: 700; border-bottom-color: var(--accent); }", "font-weight: 700; border-bottom-color: var(--ink); }"),
    ("color: var(--ink-2); font-size: 15px;", "color: var(--ink-2); font-size: 14px;"),
]:
    assert s.count(old) == 1, old
    s = s.replace(old, new)
out.write_text(s, encoding="utf-8", newline="\n")
print("ok")
