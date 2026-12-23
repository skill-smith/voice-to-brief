#!/usr/bin/env python3
"""Check a written brief against what the user actually said.

    python scripts/brief_check.py --said SAID.txt --brief BRIEF.txt [--context CONTEXT.txt]

SAID is the transcript or typed request, as given. BRIEF is the prompt you wrote. CONTEXT is
optional text you were given about the screen, selection or app (an OCR of a screenshot, a
selected passage, a file name). Pass - for one of them to read it from stdin.

Prints one JSON object. Exit code: 0 no failures, 10 at least one failure, 1 usage error.

Failures (each blocks the brief until fixed):
  missing            an exact value the user kept (number, quoted text, path, URL, handle,
                     identifier) is not in the brief
  protected_missing  something the user said to keep, leave or not touch is not named in the brief
  correction_dropped a correction ("actually", "no wait", "I mean", ...) left no trace in the brief
  superseded_used    an exact value the user took back appears in the brief
  invented           an exact value in the brief appears nowhere in SAID or CONTEXT

Notes (worth a look, never block):
  superseded_words   words from a taken-back part are still in the brief; fine when the brief
                     preserves them on purpose ("Preserve the cup"), wrong when it acts on them
  expansion          the brief is much longer than what was said, a sign polish added scope

Deterministic, standard library only, no model and no network.
"""
import argparse
import json
import re
import sys

FILLERS = {"uh", "um", "erm", "er", "hmm", "uhm", "ah"}

STOP = set("""a an the and or but so to of in on at for with from by into onto over under
this that these those it its it's is are was were be been being do does did done have has had
i me my we our you your he she they them their his her just only also then than very really
please can could would should will shall may might must let lets let's make made get got go
some any all one more most less like actually wait no not don't dont mean rather instead sorry
scratch make it's ok okay yeah yes up down out off as if what which who when where how there here
thing things stuff kind sort bit first now""".split())

SPELLED = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
    "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12",
    "thirteen": "13", "fourteen": "14", "fifteen": "15", "sixteen": "16", "seventeen": "17",
    "eighteen": "18", "nineteen": "19", "twenty": "20", "thirty": "30", "forty": "40",
    "fifty": "50", "hundred": "100",
}

# A correction marker and how it is read. "lead" markers open the replacing clause
# ("..., actually the bowl"); the clause before them is the taken-back part.
MARKERS = [
    r"no wait", r"wait no", r"wait,? actually", r"scratch that", r"strike that",
    r"i mean", r"i meant", r"make that", r"actually", r"sorry", r"rather", r"or rather",
    r"no,", r"not that", r"instead",
]
MARKER_RE = re.compile(r"\b(" + "|".join(MARKERS) + r")\b", re.I)

PROTECT_RE = re.compile(
    r"\b(keep|leave|preserve|don't (?:touch|change|move|edit|remove)|do not (?:touch|change|move|edit|remove)"
    r"|without (?:touching|changing)|but not)\b\s+([^,.;:!?]+)",
    re.I,
)

EXACT_PATTERNS = [
    ("url", re.compile(r"https?://[^\s)>\]\"']+")),
    ("quoted", re.compile(r"[\"“]([^\"”]{1,80})[\"”]")),
    ("path", re.compile(r"(?<![\w/])(?:[\w.-]+/)+[\w.-]+|\b[\w-]+\.(?:py|js|ts|tsx|jsx|md|json|yml|yaml|html|css|txt|csv|png|jpg|mp4|gif|sh|go|rs|java|cs)\b")),
    ("handle", re.compile(r"(?<!\w)[@#][\w.-]+")),
    ("ident", re.compile(r"\b(?=[A-Za-z_]*[_\d])[A-Za-z_][\w]*[_\d][\w]*\b|\b[a-z]+[A-Z][A-Za-z]+\b")),
    ("number", re.compile(r"(?<![\w.])[$€£₹]?\d+(?:[.,:]\d+)*(?:%|px|ms|s|k|m|x|am|pm)?(?![\w])", re.I)),
]


def words(text):
    return [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", text.lower()) if w not in FILLERS]


def stem(w):
    w = w.lower().strip("'-")
    for suf in ("ing", "ers", "er", "ed", "es", "s", "ly"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            w = w[: -len(suf)]
            break
    return w[:5]


def content_stems(text):
    return {stem(w) for w in words(text) if w not in STOP and len(w) > 2}


def norm_num(tok):
    return tok.lower().rstrip(".").replace(",", "")


def exact_tokens(text):
    """Exact values a brief must carry character for character (case-insensitive)."""
    found = set()
    spans = []
    for kind, pat in EXACT_PATTERNS:
        for m in pat.finditer(text):
            if any(a <= m.start() < b for a, b in spans):
                continue
            tok = m.group(1) if kind == "quoted" else m.group(0)
            tok = tok.strip().rstrip(".,;:")
            if not tok:
                continue
            spans.append((m.start(), m.end()))
            found.add((kind, norm_num(tok) if kind == "number" else tok.lower()))
    for w in re.findall(r"[A-Za-z]+", text.lower()):
        if w in SPELLED and w != "one":  # "one frame" vs "a frame": too common to require
            found.add(("number", SPELLED[w]))
    return found


def present(tok, text):
    kind, val = tok
    low = text.lower()
    if kind == "number":
        nums = {v for k, v in exact_tokens(text) if k == "number"}
        if val in nums:
            return True
        spelled = [w for w, d in SPELLED.items() if d == val]
        return any(re.search(r"\b" + w + r"\b", low) for w in spelled)
    if kind == "quoted":
        return val in low
    # whole-token match, so "fetchUser" is not found inside "fetchUserData"
    return re.search(r"(?<![\w/.-])" + re.escape(val) + r"(?![\w/-])", low) is not None


def clauses(text):
    """Split into clauses on sentence ends, commas, semicolons and dashes; keep order."""
    parts = re.split(r"(?<=[.!?;])\s+|,\s*|\s+[-–—]\s+", text)
    return [p.strip() for p in parts if p and p.strip()]


def corrections(said):
    """Return (before, after) pairs. before is the taken-back part, after the replacement."""
    out = []
    cl = clauses(said)
    for i, c in enumerate(cl):
        m = MARKER_RE.search(c)
        if not m:
            continue
        head = c[: m.start()].strip()
        tail = c[m.end():].strip(" ,")
        if words(head) and not set(words(head)) <= STOP:
            before, after = head, tail          # "make it blue actually red"
        elif i > 0:
            before, after = cl[i - 1], tail     # "change the cup, actually just the bowl"
        else:
            continue
        if not after and i + 1 < len(cl):
            after = cl[i + 1]                   # "scratch that. Use 6"
        if after:
            out.append({"before": before, "after": after, "marker": m.group(1).lower()})
    return out


def protected(said, taken_back_clauses):
    items = []
    for m in PROTECT_RE.finditer(said):
        if any(m.group(0).strip() in b for b in taken_back_clauses):
            continue  # the user took this "keep" back
        obj = re.split(r"\b(?:and then|then|but|and)\b", m.group(2), maxsplit=1)[0].strip()
        stems = content_stems(obj)
        if stems:
            items.append({"verb": m.group(1).lower(), "object": obj, "stems": sorted(stems)})
    return items


def check(said, brief, context=""):
    findings = []
    notes = []
    corr = corrections(said)
    superseded_text = " ".join(c["before"] for c in corr)
    kept_text = said
    for c in corr:
        kept_text = kept_text.replace(c["before"], " ", 1)

    said_exact = exact_tokens(said)
    kept_exact = exact_tokens(kept_text)
    taken_back = exact_tokens(superseded_text) - kept_exact
    allowed = said_exact | exact_tokens(context)

    for tok in sorted(kept_exact):
        if not present(tok, brief):
            findings.append({"type": "missing", "kind": tok[0], "value": tok[1]})
    for tok in sorted(taken_back):
        if present(tok, brief):
            findings.append({"type": "superseded_used", "kind": tok[0], "value": tok[1]})
    for tok in sorted(exact_tokens(brief)):
        if tok not in allowed and not present(tok, said + " " + context):
            findings.append({"type": "invented", "kind": tok[0], "value": tok[1]})

    brief_stems = content_stems(brief)
    for p in protected(said, [c["before"] for c in corr]):
        if not set(p["stems"]) & brief_stems:
            findings.append({"type": "protected_missing", "said": f'{p["verb"]} {p["object"]}'})

    for c in corr:
        after_stems = content_stems(c["after"])
        after_exact = exact_tokens(c["after"])
        hit = (after_stems & brief_stems) or any(present(t, brief) for t in after_exact)
        if (after_stems or after_exact) and not hit:
            findings.append({"type": "correction_dropped", "before": c["before"], "after": c["after"]})
        left = sorted((content_stems(c["before"]) - content_stems(c["after"])) & brief_stems)
        if left:
            notes.append({"type": "superseded_words", "before": c["before"], "still_in_brief": left})

    n_said, n_brief = len(words(said)), len(words(brief))
    if n_said and n_brief > max(60, 3 * n_said):
        notes.append({"type": "expansion", "said_words": n_said, "brief_words": n_brief})

    return {
        "verdict": "fail" if findings else "pass",
        "failures": findings,
        "notes": notes,
        "corrections_seen": corr,
    }


def read(path):
    if path is None:
        return ""
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as f:
        return f.read()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--said", required=True, help="transcript or typed request, or -")
    ap.add_argument("--brief", required=True, help="the prompt you wrote, or -")
    ap.add_argument("--context", help="optional screen, selection or app text")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 1
    if [a.said, a.brief, a.context].count("-") > 1:
        print(json.dumps({"error": "only one of --said, --brief, --context can be -"}))
        return 1
    try:
        said, brief, ctx = read(a.said), read(a.brief), read(a.context)
    except OSError as e:
        print(json.dumps({"error": str(e)}))
        return 1
    if not said.strip() or not brief.strip():
        print(json.dumps({"error": "--said and --brief must not be empty"}))
        return 1
    result = check(said, brief, ctx)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 10 if result["failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
