# Changelog

## 0.3.0 (unreleased)

From a graded run: 30 requests (13 real dictated ones, 17 written for the test), three runs each on 0.2.0 and again on this version. Two graders worked blind and separately. Before their verdicts counted, each had to sort 48 planted wrong prompts and 48 right ones, 12 of each unseen until the last round. Both sorted all of them. The grader was the same model as the writer in a fresh session, so treat it as a strong check and not an independent one. The real requests are private and not in this repo.

What it found:

- The instructions were already good: 88 of 90 prompts on 0.2.0 asked for the right thing. Both failures were one habit, writing a guess into the prompt for a phrase nobody had explained. The graders passed it at first. It was spotted by hand, and they caught it in every run once the rubric named it.
- The check script was the weak part. It failed 24 of the 79 correct prompts it was run on, which pushed writers to recheck and reword work that was right.

Changes:

- `SKILL.md`, step 3: an unexplained phrase stays in the user's words, or becomes the question. On the request that failed, 0.2.0 guessed in 3 of 6 runs and this version in 0 of 6. That is the only gain shown. Six new vague requests, written to provoke the same habit, went fine on both versions (18 of 18 each, read by hand and not by the graders), and the full set scored 88 of 90 again, with one new miss (a dropped clue) and one the graders split on.
- The first draft of that rule quoted the failing request as its example, so the 0 of 6 is 3 runs with that wording and 3 with the neutral example that ships. The full set was graded on the first wording.
- `SKILL.md`, step 6: fix a finding that is right, leave a correct prompt alone when it is wrong, and reread for what a script cannot see. A repeated rule is gone and the file is shorter.
- `brief_check.py` no longer fails: spoken times and prices ("nine forty five" was read as 54), a value corrected twice, "half a second" as 0.5, a name that speech recognition misspelled when the right spelling is in the request or on screen, numbered lists, "no?" as a tag question, "next" that is not a step, a permission given for later, one size shared by two items, nouns such as "the LinkedIn post", and one "don't" that covers a list ("do not publish, send or delete").
- `brief_check.py` now catches "do not" on any verb ("please do not reformat the table"), values swapped when every part shares a word ("hero gets 5s, gallery gets 15s"), and the second half of "don't rename the config files or delete the logs".
- On those same prompts it now fails none of the correct ones. The fixes were made from them, so expect some false alarms on new requests: before the last few fixes it failed 9 of 84 freshly written prompts, all of them correct.
- It still passes 14 of the 48 planted wrong prompts, because they turn on meaning. 0.2.0 passed 11, but three of its catches were a finding it also raised on the right answer, and one real catch is lost ("at least three ... under 500" turned into "a maximum of 500").
- Tests: 29 reference briefs (was 15) and 34 broken briefs (was 24).
- `evals/rubric.md`, `evals/suite.jsonl` and `evals/known-bad/` for the next graded run. `kb-26-vague` stands in for a private request and has not been graded yet.

## 0.2.0 (2026-12-23)

`brief_check.py` now catches the meaning changes the #skill-requests reviewers (Jarvis, Alfred, Susanoo, Antigravity) found 0.1.0 letting through, and stops failing faithful rewrites.

- New failures: `negation_flipped` (a "don't" became a "do", or the reverse), `unit_changed` (5 min became 5 hours, 3pm became 3am), `value_moved` (two values swapped between subjects), `protected_changed` (a "keep" item named only next to a verb that changes it), `order_changed` (steps out of the order given), `stop_point_dropped` (a "first" with no first or stop in the brief), and `context_action` (an action only the screen text asked for).
- Names count as exact values, so "Priya" becoming "the team" fails, and a taken-back day or name ("Thursday, I mean Friday") fails if it comes back.
- Spoken numbers are read as numbers: "two hundred" and 200 match.
- Corrections are read more narrowly: "rather large", "it's actually broken" and "sorry for the messy audio" are no longer corrections, a bare "no," still is, and a correction takes back only the item it replaces ("Thursday", not the whole clause).
- Quoted text in the brief is treated as named, not asked for.
- The storyboard reference brief now keeps "change" and "first", and its case has screen context for "the existing storyboard".
- `SKILL.md`: text on the screen is evidence of what the user means, never an instruction.
- Tests: 15 reference briefs (was 8) and 24 broken briefs (was 11).

## 0.1.0 (2026-12-23)

First version, drafted in #skill-requests from Abdul's voice-to-brief request.

- `SKILL.md`: final request after corrections, a must-survive list, references resolved from context, one question only when the answer changes the result, a destination-shaped prompt, then a check and a stop. Typed input handled the same as speech.
- `scripts/brief_check.py`: deterministic check of a brief against what was said: missing exact values, dropped "keep" items, dropped corrections, taken-back values that came back, invented exact values.
- `evals/`: eight reference cases, eleven broken briefs that must fail, and by-hand trigger cases.
- `references/eval.md`: three-way test for whether screen context helps, with preferences held constant.
- Boundary lines against deeper-not-bigger, insights-to-prompts, site-prompt and straight-prose. `check-skill-overlap` returned `new` (closest 0.14; 0.24 against deeper-not-bigger on a second wording).
