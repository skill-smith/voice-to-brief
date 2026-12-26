# voice-to-brief

An agent skill that turns a rough spoken or typed request into one prompt you can paste into another app or agent as-is.

You say "Keep the walk, uh, change the cup, actually just the bowl underneath. Show me one frame first." over a storyboard. You get:

```
Change only the bowl beneath the cup in the existing storyboard. Keep the cup and the walking sequence. Show one frame first, then stop.
```

with one line under it: `Applied: "change the cup" became "only the bowl beneath the cup"`.

## What it does

1. Reads the request in order and applies each correction ("actually", "no wait", "I mean", "scratch that") only to the part it changes.
2. Lists what must survive: exact names, numbers, file names, paths, handles, quoted text, anything you said to keep or not touch, the order of steps and any stop point.
3. Resolves "this" and "that" from the screenshot, selection or app context you give it, and names the thing in the prompt.
4. Asks one question only when a missing detail would change the result.
5. Writes the prompt for the destination, then checks it with `scripts/brief_check.py`.
6. Hands you the prompt with short notes on what it changed or resolved, and stops. It never runs the prompt.

## The check script

`scripts/brief_check.py` compares the brief against what was said (and the context, if any). It fails when:

- an exact value or a name is dropped ("Priya" became "the team")
- a number changes its unit ("5 min" became "5 hours") or moves to another subject (hero 5s and gallery 15s swapped)
- a "don't" becomes a "do", or the reverse ("don't delete the old logs" became "delete the old logs")
- something you said to keep is dropped, or is named only next to a verb that changes it ("keep the walk" became "replace the walk")
- steps you put in order ("first ... then ...") come out in another order, or a "first" is dropped
- a correction leaves no trace, or a value you took back comes back
- the brief contains a specific value nobody said or showed, or an action that only the screen text asked for

It compares wording, not meaning. A lost "only", "or" or "if", a permission meant for later, or two people swapped gets past it, so a pass proves little.

Spoken numbers count as numbers, so "two hundred" rewritten as "200" passes, and so do times and prices ("nine forty five" as 9:45). "Rather large" and "sorry for the audio" are not read as corrections. Standard library only, no model, no network.

    python scripts/brief_check.py --said said.txt --brief brief.txt [--context context.txt]

Exit code 0 pass, 10 failures found, 1 usage error.

Tests: `python -m unittest evals/test_brief_check.py` runs the 29 reference briefs in `evals/cases.jsonl` (all must pass) and 34 broken briefs (each must fail with the named finding).

## Grading by a second AI

`evals/rubric.md` tells a grader what counts as a changed request. `evals/suite.jsonl` holds 17 requests to run the skill on, and `evals/known-bad/` holds 26 wrong prompts, each with a right one, that a grader has to sort correctly before its verdicts count. The steps are in [skill-eval-suite](https://github.com/arm-pz/skill-eval-suite) under "Improve a skill from its failures".

What the first run found is in [CHANGELOG.md](CHANGELOG.md).

## Comparing with and without context

`references/eval.md` describes a three-way test: cleaned dictation, a brief from the transcript only, and a brief with screen context, with preferences held constant and any other tool's output scored blind as a reference.

## Install

    git clone https://github.com/skill-smith/voice-to-brief ~/.claude/skills/voice-to-brief

Python 3.8 or later for the check script.

## Status

0.3.0. The check script and its tests ran, and 30 requests were run three times and graded blind. The trigger cases in `evals/test-cases.md` were routed by hand from the descriptions, not run live. The three-way context test has not been run.

## License

MIT
