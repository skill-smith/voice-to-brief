# Testing briefs: does context help, and does polish change the request?

Open this to compare ways of turning the same request into a prompt, for example to test whether screen context improves the wording, or to compare against another tool's output.

## Conditions

Run each request through the same three conditions:

| Condition | What the writer sees | What it tests |
| --- | --- | --- |
| A. Cleaned dictation | the transcript, with fillers removed and nothing restructured | the baseline: the user's own words |
| B. Transcript-only brief | the transcript, then this skill | what the skill adds without seeing the screen |
| C. Brief with context | the transcript plus the screenshot, selection or app state, then this skill | what context adds |

If another tool produced its own prompt for the same request (for example a desktop assistant that typed one into an app), add it as a blind reference: score it with the same sheet, without the scorer knowing which is which.

**Hold everything else constant.** Use the same standing preferences or custom instructions in every condition, the same destination and the same model. Changing one of them between conditions measures that change, not the context.

## Cases

Use real requests where you can, recorded or typed, with corrections in them. Ten to twenty is enough to see a pattern. Include at least:

- a correction that narrows a target ("the cup, actually just the bowl")
- a correction to a value (a number, a day, a recipient)
- a "this" that only the context can resolve
- a "keep" or "don't touch"
- an ordered request with a stop point
- one typed request

`evals/cases.jsonl` holds 15 such cases with reference briefs. Each line has `id`, `input` (spoken or typed), `destination`, `said`, `context` and `brief`.

## Score sheet, per brief

| Measure | How to score | Automated? |
| --- | --- | --- |
| Missed constraints | count of exact values, names and "keep" items from what was said that the brief drops or changes | `brief_check.py`: `missing`, `protected_missing`, `protected_changed`, `unit_changed`, `value_moved`, `negation_flipped`, `order_changed`, `stop_point_dropped` |
| Invented details | count of specifics in the brief that were never said or shown | `brief_check.py`: `invented`, `context_action` (exact values and actions only; invented adjectives and requirements need a reader) |
| Corrections handled | handled / total | `brief_check.py`: `correction_dropped`, `superseded_used` |
| Edits before use | 0 none, 1 wording only, 2 a meaning change | a reader |
| Quiet change | yes/no: the brief reads well but asks for something different | a reader; flag every yes with one line on what changed |

Run the script first, then have a reader (a person or a judge model with this sheet) score the last two. The reader should see what was said and the brief, not the condition label.

## Reading the result

- C beats B only where the context resolved a reference or caught a scope the transcript left open. If C wins on cases with no reference to resolve, check that preferences really were constant.
- Any quiet change counts against a condition more than several wording edits, because the user is less likely to catch it.
- Report counts per condition and list every quiet change with the case id.
