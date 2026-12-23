# voice-to-brief

An agent skill that turns a rough spoken or typed request into one prompt you can paste into another app or agent as-is.

You say "Keep the walk, uh, change the cup, actually just the bowl underneath. Show me one frame first." over a storyboard. You get:

```
Preview one frame from the existing storyboard. Replace only the bowl beneath the cup. Preserve the cup and the walking sequence.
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

`scripts/brief_check.py` compares the brief against what was said (and the context, if any). It fails when an exact value or a "keep" item is dropped, a correction leaves no trace, a value you took back comes back, or the brief contains a specific value nobody said or showed. Standard library only, no model, no network.

    python scripts/brief_check.py --said said.txt --brief brief.txt [--context context.txt]

Exit code 0 pass, 10 failures found, 1 usage error.

Tests: `python -m unittest evals/test_brief_check.py` runs the eight reference briefs in `evals/cases.jsonl` (all must pass) and eleven broken briefs (each must fail with the named finding).

## Comparing with and without context

`references/eval.md` describes a three-way test: cleaned dictation, a brief from the transcript only, and a brief with screen context, with preferences held constant and any other tool's output scored blind as a reference.

## Install

    git clone https://github.com/skill-smith/voice-to-brief ~/.claude/skills/voice-to-brief

Python 3.8 or later for the check script.

## Status

0.1.0. The check script and its tests ran. The trigger cases in `evals/test-cases.md` were routed by hand from the descriptions, not run live. The three-way context test has not been run.

## License

MIT
