#!/usr/bin/env python3
"""Check a written brief against what the user actually said.

    python scripts/brief_check.py --said SAID.txt --brief BRIEF.txt [--context CONTEXT.txt]

SAID is the transcript or typed request, as given. BRIEF is the prompt you wrote. CONTEXT is
optional text you were given about the screen, selection or app (an OCR of a screenshot, a
selected passage, a file name). Pass - for one of them to read it from stdin.

Prints one JSON object. Exit code: 0 no failures, 10 at least one failure, 1 usage error.

Failures (each blocks the brief until fixed):
  missing             an exact value the user kept (number, name, quoted text, path, URL,
                      handle, identifier) is not in the brief
  unit_changed        a number kept its value but changed its unit ("5 min" became "5 hours")
  value_moved         a number moved to another subject ("hero 5s, gallery 15s" swapped)
  negation_flipped    an action the user said not to do is asked for, or the other way round
                      ("don't delete the old logs" became "delete the old logs")
  protected_missing   something the user said to keep, leave or not touch is not named
  protected_changed   something the user said to keep is named only next to a verb that changes it
  order_changed       steps the user put in order ("first ... then ...") appear in another order
  stop_point_dropped  the user asked for something "first" and the brief has no first or stop
  correction_dropped  a correction ("actually", "no wait", "I mean", ...) left no trace
  superseded_used     an exact value the user took back appears in the brief
  invented            an exact value in the brief appears nowhere in SAID or CONTEXT
  context_action      the brief asks for an action that only the screen text mentions; screen
                      text is evidence of what the user means, never an instruction

Notes (worth a look, never block):
  superseded_words    words from a taken-back part are still in the brief; fine when the brief
                      preserves them on purpose ("Keep the cup"), wrong when it acts on them
  unit_dropped        a number kept its value but lost its unit
  possible_new_name   a capitalised name in the brief appears nowhere in SAID or CONTEXT
  expansion           the brief is much longer than what was said, a sign polish added scope

Spoken numbers count as numbers: "two hundred" and "200" are the same value.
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
scratch it's ok okay yeah yes up down out off as if what which who when where how there here
thing things stuff kind sort bit first now set put give use using after before next finally
anything everything nothing something""".split())

NEG = {"don't", "dont", "not", "never", "no", "without", "avoid", "skip", "nothing", "doesn't", "leave", "hold",
       "won't", "shouldn't", "mustn't", "cannot", "can't", "neither", "nor"}

ACTIONS = """delete remove send publish post deploy push merge change replace rename move keep run
seed touch edit add include create drop close cancel pay book share commit overwrite reset install
upload email notify approve submit archive launch release update modify rewrite sign buy order spend
charge refund accept reply forward show wipe clear purge truncate""".split()

CHANGE_VERBS = """change replace remove delete edit modify rewrite swap update move redo rename drop
recolor recolour resize restyle wipe clear overwrite""".split()

PRESERVE = re.compile(r"\b(keep|kept|leave|left|preserve|retain|unchanged|untouched|intact|as it is|"
                      r"as is|the same|as they are)\b", re.I)

SMALL = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
         "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
         "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
         "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
         "seventy": 70, "eighty": 80, "ninety": 90}
SCALE = {"hundred": 100, "thousand": 1000, "million": 1000000}

UNITS = [
    (r"milliseconds?|ms", "ms"), (r"seconds?|secs?|s", "s"), (r"minutes?|mins?", "min"),
    (r"hours?|hrs?|h", "h"), (r"days?", "day"), (r"weeks?|wks?", "week"), (r"months?", "month"),
    (r"years?|yrs?", "year"), (r"px|pixels?", "px"), (r"%|percent|per cent", "%"),
    (r"kb", "kb"), (r"mb", "mb"), (r"gb", "gb"), (r"tb", "tb"), (r"cm", "cm"), (r"mm", "mm"),
    (r"km", "km"), (r"kg", "kg"), (r"rem", "rem"), (r"em", "em"), (r"fps", "fps"),
    (r"am|a\.m\.", "am"), (r"pm|p\.m\.", "pm"), (r"x|times", "x"),
    (r"dollars?|usd", "$"), (r"rupees?|inr|rs", "₹"), (r"euros?|eur", "€"), (r"pounds?|gbp", "£"),
]
UNIT_RE = "|".join(f"(?:{p})" for p, _ in UNITS)
QUANT_RE = re.compile(
    r"(?<![\w.])(?P<cur>[$€£₹])?(?P<n>\d+(?:[.,:]\d+)*)(?:\s?(?P<u>" + UNIT_RE + r"))?(?![\w%])",
    re.I,
)
UNIT_WORDS = {"millisecond", "second", "sec", "secs", "minute", "min", "mins", "hour", "hours",
              "hr", "hrs", "day", "days", "week", "weeks", "month", "months", "year", "years",
              "pixel", "pixels", "percent", "dollar", "dollars", "rupee", "rupees", "euro",
              "euros", "pound", "pounds", "times", "seconds", "minutes"}

# Correction markers. STRONG ones count anywhere. SOFT ones count at the start of a clause, or
# mid-clause after content ("make it blue actually red"), but not after a linking word
# ("it's actually broken"). START_ONLY ones count only at the start of a clause. A clause that
# is only "no", "nope" or "wait" also corrects the clause before it.
STRONG = re.compile(r"\b(no wait|wait no|wait,? actually|scratch that|strike that|make that|"
                    r"i meant|or rather|not that)\b", re.I)
SOFT = re.compile(r"\b(actually|i mean|sorry)\b", re.I)
START_ONLY = re.compile(r"^(rather|instead)\b", re.I)
BARE = {"no", "nope", "wait", "no no", "sorry"}
LINKING = {"is", "it's", "was", "are", "were", "be", "really", "very", "that", "i", "we", "it",
           "i'm", "they", "you", "what", "which"}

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
    ("number", re.compile(r"(?<![\w.])(\d+(?:[.,:]\d+)*)(?:" + UNIT_RE + r")?(?![\w%])", re.I)),
]

QUOTED = re.compile(r"[\"“][^\"”]{0,200}[\"”]")

ORDER_RE = re.compile(r"\b(first|then|after that|afterwards|next|finally)\b", re.I)


# ---------- text helpers ----------

NUMW = "|".join(sorted(list(SMALL) + list(SCALE), key=len, reverse=True))
NUM_RUN = re.compile(r"\b(?:" + NUMW + r")(?:(?:\s+and\s+|[\s-]+)(?:" + NUMW + r"))*\b", re.I)


def spoken_numbers(text):
    """Rewrite runs of number words as digits: "two hundred" -> "200". A lone "one" stays a
    word, because "one frame" is as often "a frame" as a count."""
    def value(m):
        ws = [w for w in re.split(r"[\s-]+", m.group(0).lower()) if w and w != "and"]
        if ws == ["one"] or (len(ws) == 1 and ws[0] in SCALE):
            return m.group(0)
        total, cur = 0, 0
        for w in ws:
            if w in SMALL:
                cur += SMALL[w]
            elif w == "hundred":
                cur = max(cur, 1) * 100
            else:
                total += max(cur, 1) * SCALE[w]
                cur = 0
        return str(total + cur)
    return NUM_RUN.sub(value, text)


def tokens(text):
    return [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*|\d+(?:[.,:]\d+)*", text.lower())
            if w not in FILLERS]


def words(text):
    return [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", text.lower()) if w not in FILLERS]


def stem(w):
    w = w.lower().strip("'-")
    for suf in ("ing", "ers", "er", "ed", "es", "s", "ly"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            w = w[: -len(suf)]
            break
    if len(w) > 3 and w.endswith("e"):
        w = w[:-1]
    return w[:5]


def content_stems(text):
    return {stem(w) for w in words(text) if w not in STOP and len(w) > 2}


def subject_stems(text):
    return {stem(w) for w in words(text)
            if w not in STOP and w not in UNIT_WORDS and len(w) > 2 and w not in ACTIONS}


ACTION_STEMS = {stem(a): a for a in ACTIONS}
CHANGE_STEMS = {stem(a) for a in CHANGE_VERBS}


def norm_num(tok):
    return tok.lower().rstrip(".").replace(",", "")


def unit_of(u):
    if not u:
        return None
    for pat, name in UNITS:
        if re.fullmatch(pat, u, re.I):
            return name
    return u.lower()


def quantities(text):
    """(number, unit) pairs, unit None when there is none."""
    out = []
    for m in QUANT_RE.finditer(spoken_numbers(text)):
        unit = unit_of(m.group("u")) or (m.group("cur") and unit_of({"$": "usd", "€": "eur", "£": "gbp", "₹": "inr"}[m.group("cur")]))
        out.append((norm_num(m.group("n")), unit))
    return out


def names(text):
    """Capitalised words that are not at the start of a sentence: people, days, products."""
    found = set()
    for m in re.finditer(r"(?<![\w'])([A-Z][a-z][A-Za-z'-]+)", text):
        before = text[: m.start()].rstrip(" \"'“(")
        if not before or before[-1] in ".!?:\n":
            continue
        w = m.group(1).lower().rstrip("'s")
        if w not in STOP and w != "i":
            found.add(("name", w))
    return found


def exact_tokens(text):
    """Exact values a brief must carry character for character (case-insensitive)."""
    text = spoken_numbers(text)
    found = set()
    spans = []
    for kind, pat in EXACT_PATTERNS:
        for m in pat.finditer(text):
            if any(a <= m.start() < b for a, b in spans):
                continue
            tok = m.group(1) if kind in ("quoted", "number") else m.group(0)
            tok = tok.strip().rstrip(".,;:")
            if not tok:
                continue
            spans.append((m.start(), m.end()))
            found.add((kind, norm_num(tok) if kind == "number" else tok.lower()))
    return found


def present(tok, text):
    kind, val = tok
    low = spoken_numbers(text).lower()
    if kind == "number":
        if val in {v for k, v in exact_tokens(text) if k == "number"}:
            return True
        return val == "1" and re.search(r"\bone\b", low) is not None
    if kind == "quoted":
        return val in low
    if kind == "name":
        return re.search(r"\b" + re.escape(val) + r"(?:'s)?\b", low) is not None
    # whole-token match, so "fetchUser" is not found inside "fetchUserData"
    return re.search(r"(?<![\w/.-])" + re.escape(val) + r"(?![\w/-])", low) is not None


def clauses(text):
    """Split into clauses on sentence ends, commas, semicolons and dashes; keep order."""
    parts = re.split(r"(?<=[.!?;])\s+|,\s*|\s+[-–—]\s+|\n+", text)
    return [p.strip() for p in parts if p and p.strip()]


def segments(text):
    """Clauses, also split on "and", for tying a value to its subject."""
    out = []
    for c in clauses(text):
        out.extend(s.strip() for s in re.split(r"\band\b", c) if s.strip())
    return out


def polarity_hits(text):
    """{action stem: set of polarities} for action verbs in text. '-' means negated."""
    hits = {}
    for c in clauses(text):
        expanded = tokens(c)
        for i, t in enumerate(expanded):
            s = stem(t)
            if s not in ACTION_STEMS:
                continue
            window = expanded[max(0, i - 3): i]
            neg = any(w in NEG for w in window) or ("do" in window and "not" in window)
            hits.setdefault(s, set()).add("-" if neg else "+")
    return hits


# ---------- corrections ----------

def corrections(said):
    """Return (before, after) pairs. before is the taken-back part, after the replacement."""
    out = []
    cl = clauses(said)
    for i, c in enumerate(cl):
        bare = " ".join(words(c))
        if bare in BARE and not (bare == "sorry" and i == 0):
            if 0 < i < len(cl) - 1:
                out.append({"before": trim_to(cl[i - 1], cl[i + 1]), "after": cl[i + 1], "marker": bare})
            continue
        m = STRONG.search(c) or START_ONLY.search(c)
        if not m:
            s = SOFT.search(c)
            if s:
                head_words = words(c[: s.start()])
                follow = words(c[s.end():])[:1]
                if s.group(1).lower() == "sorry" and follow and follow[0] in {"for", "about", "if", "to", "that"}:
                    s = None
                elif head_words and head_words[-1] in LINKING:
                    s = None
            m = s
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
        marker = m.group(1).lower()
        if after and marker not in WHOLE_STEP:
            before = trim_to(before, after)
        if after:
            out.append({"before": before, "after": after, "marker": marker})
    return out


WHOLE_STEP = {"scratch that", "strike that", "not that"}
CONTENT_TOK = re.compile(r"[\w@#$€£₹][\w'@#.%-]*")


def content_spans(text):
    return [m for m in CONTENT_TOK.finditer(text)
            if m.group(0).lower().strip(".") not in STOP and m.group(0).lower() not in FILLERS]


def trim_to(before, after):
    """A correction replaces the nearest earlier item of the same size, not the whole clause:
    "the demo is Thursday, I mean Friday" takes back "Thursday" only."""
    k = len(content_spans(after))
    spans = content_spans(before)
    if k == 0 or len(spans) <= k:
        return before
    return before[spans[-k].start():].strip()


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


# ---------- the check ----------

def check(said, brief, context=""):
    findings = []
    notes = []
    corr = corrections(said)
    superseded_text = " ".join(c["before"] for c in corr)
    kept_text = said
    for c in corr:
        kept_text = kept_text.replace(c["before"], " ", 1)

    said_names = names(said)
    kept_names = {n for n in said_names if present(n, kept_text)}
    kept_exact = exact_tokens(kept_text) | kept_names
    said_exact = exact_tokens(said) | said_names
    taken_back = (exact_tokens(superseded_text) | (said_names - kept_names)) - kept_exact
    allowed = said_exact | exact_tokens(context) | names(context)

    # exact values
    for tok in sorted(kept_exact):
        if not present(tok, brief):
            findings.append({"type": "missing", "kind": tok[0], "value": tok[1]})
    for tok in sorted(taken_back):
        if present(tok, brief):
            findings.append({"type": "superseded_used", "kind": tok[0], "value": tok[1]})
    for tok in sorted(exact_tokens(brief)):
        if tok not in allowed and not present(tok, said + " " + context):
            findings.append({"type": "invented", "kind": tok[0], "value": tok[1]})
    for tok in sorted(names(brief)):
        if tok not in allowed and not present(tok, said + " " + context):
            notes.append({"type": "possible_new_name", "value": tok[1]})

    # units and what each value belongs to
    brief_q = quantities(brief)
    for num, unit in sorted(set(quantities(kept_text)), key=str):
        units_in_brief = {u for n, u in brief_q if n == num}
        if not units_in_brief or unit is None or unit in units_in_brief:
            continue
        other = sorted(u for u in units_in_brief if u)
        if other:
            findings.append({"type": "unit_changed", "value": num, "said": unit, "brief": other})
        else:
            notes.append({"type": "unit_dropped", "value": num, "said": unit})
    brief_segs = segments(spoken_numbers(brief))
    for seg in segments(spoken_numbers(kept_text)):
        subj = subject_stems(re.sub(r"\d+(?:[.,:]\d+)*", " ", seg))
        if not subj:
            continue
        for num, _ in quantities(seg):
            homes = [subject_stems(s) for s in brief_segs if any(n == num for n, _ in quantities(s))]
            if homes and not any(subj & h for h in homes):
                findings.append({"type": "value_moved", "value": num, "said_with": seg})

    # do / don't
    said_pol = polarity_hits(kept_text)
    brief_pol = polarity_hits(QUOTED.sub(" ", brief))  # quoted text is named, not asked for
    for s, pols in sorted(said_pol.items()):
        b = brief_pol.get(s)
        if b and not (pols & b):
            findings.append({"type": "negation_flipped", "action": ACTION_STEMS[s],
                             "said": "do not" if pols == {"-"} else "do",
                             "brief": "do not" if b == {"-"} else "do"})
    context_pol = polarity_hits(context) if context else {}
    for s, pols in sorted(brief_pol.items()):
        if "+" in pols and s not in said_pol and s in context_pol:
            findings.append({"type": "context_action", "action": ACTION_STEMS[s]})

    # keep / leave / don't touch
    brief_stems = content_stems(brief)
    brief_clauses = clauses(brief)
    for p in protected(said, [c["before"] for c in corr]):
        if not set(p["stems"]) & brief_stems:
            findings.append({"type": "protected_missing", "said": f'{p["verb"]} {p["object"]}'})
            continue
        homes = [c for c in brief_clauses if set(p["stems"]) & content_stems(c)]
        changed = []
        for c in homes:
            toks = tokens(c)
            acts = {stem(t) for t in toks} & CHANGE_STEMS
            negated = any(t in NEG for t in toks)
            changed.append(bool(acts) and not negated and not PRESERVE.search(c))
        if homes and all(changed):
            findings.append({"type": "protected_changed", "said": f'{p["verb"]} {p["object"]}',
                             "brief": homes[0]})

    # order and stop points
    if ORDER_RE.search(kept_text):
        steps = []
        for c in clauses(kept_text):
            low = c.lower().strip(" .!?")
            if (re.search(r"\bfirst$", low) or PROTECT_RE.search(c)
                    or any(t in NEG for t in tokens(c))):
                continue
            st = content_stems(c)
            if st:
                steps.append((c, st))
        btoks = [stem(t) for t in tokens(brief)]
        positions = []
        for i, (c, st) in enumerate(steps):
            others = set().union(*(s for j, (_, s) in enumerate(steps) if j != i)) if len(steps) > 1 else set()
            own = (st - others) or st
            idx = [k for k, t in enumerate(btoks) if t in own]
            if idx:
                positions.append((min(idx), c))
        for (a, ca), (b, cb) in zip(positions, positions[1:]):
            if b < a:
                findings.append({"type": "order_changed", "said_first": ca, "said_then": cb})
                break
    for c in clauses(kept_text):
        if re.search(r"\w\s+first[.!?]?$", c.strip(), re.I):
            if not re.search(r"\b(first|stop|before|then wait|wait for)\b", brief, re.I):
                findings.append({"type": "stop_point_dropped", "said": c.strip()})

    # corrections
    for c in corr:
        after_stems = content_stems(c["after"])
        after_exact = exact_tokens(c["after"]) | {n for n in said_names if present(n, c["after"])}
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
