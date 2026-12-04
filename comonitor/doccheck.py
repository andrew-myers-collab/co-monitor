"""Document checks DOC001 to DOC005 (rule 12). Desktop only."""

import os
import re

CLAIMS = (
    "ul listed", "is listed", "is certified", "certified to", "complies with", "compliant",
    "meets ul", "meets nfpa", "meets en", "approved", "guaranteed", "fail-safe",
)
MAINS = ("120 v", "230 v", "240 v", "vac", "mains wiring", "breaker panel", "neutral wire", "backfeed")
MAINS_RE = re.compile("|".join(r"\b%s\b" % re.escape(m) for m in MAINS), re.I)
HEADINGS = {
    "build.md": ("Parts", "Wiring", "Enclosure", "Firmware load"),
    "placement.md": ("Where to put it", "Generator distance", "What not to do"),
    "test-procedure.md": ("Self-test", "Zero calibration", "Sound level check", "Gas test", "Records"),
}
WARNING_START = "> **WARNING:**"


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


def _files(root):
    """Return {relative path: lines} for README.md and docs/*.md that exist."""
    out = {}
    readme = os.path.join(root, "README.md")
    if os.path.isfile(readme):
        out["README.md"] = _read(readme)
    ddir = os.path.join(root, "docs")
    if os.path.isdir(ddir):
        for name in sorted(os.listdir(ddir)):
            if name.endswith(".md"):
                out["docs/" + name] = _read(os.path.join(ddir, name))
    return out


def _not_warning(lines):
    """Yield (number, line) for lines outside a WARNING block."""
    inside = False
    for n, line in enumerate(lines, 1):
        s = line.strip()
        if s.startswith(WARNING_START) or s.startswith("WARNING:") or s.startswith("**WARNING:**"):
            inside = s.startswith(">")
            continue
        if inside and s.startswith(">"):
            continue
        inside = False
        yield n, line


def _starts_do_not(line):
    return line.strip().lstrip("-*>0123456789. ").startswith("Do not")


def check(root="."):
    """Return a list of (id, ok, message)."""
    files = _files(root)
    res = []
    readme = files.get("README.md", [])
    ok = bool(readme) and readme[0].startswith(WARNING_START)
    res.append(("DOC001", ok, "README first line starts with %s" % WARNING_START if ok
                else "README.md missing or first line does not start with %s" % WARNING_START))

    miss = []
    for name, heads in HEADINGS.items():
        lines = files.get("docs/" + name)
        if lines is None:
            miss.append("docs/%s missing" % name)
            continue
        have = [l.lstrip("#").strip().lower() for l in lines if l.startswith("#")]
        for h in heads:
            if not any(x.startswith(h.lower()) for x in have):
                miss.append("docs/%s: heading %r missing" % (name, h))
    res.append(("DOC002", not miss, "; ".join(miss) or "build, placement, test-procedure headings present"))

    hits = []
    for rel, lines in files.items():
        for n, line in _not_warning(lines):
            low = line.lower()
            for c in CLAIMS:
                if c in low:
                    hits.append("%s:%d claim %r" % (rel, n, c))
    res.append(("DOC003", not hits, "; ".join(hits) or "no claim phrases"))

    hits = []
    for rel, lines in files.items():
        for n, line in enumerate(lines, 1):
            m = MAINS_RE.search(line)
            if m and not _starts_do_not(line):
                hits.append("%s:%d mains term %r" % (rel, n, m.group(0)))
    res.append(("DOC004", not hits, "; ".join(hits) or "no mains terms outside 'Do not' lines"))

    text = "\n".join(files.get("docs/placement.md", []))
    ok = "at least 20 feet" in text and "CPSC" in text
    res.append(("DOC005", ok, "placement.md gives 'at least 20 feet' and names CPSC" if ok
                else "placement.md must contain 'at least 20 feet' and name its source (CPSC)"))
    return res
