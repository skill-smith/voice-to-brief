# Trigger test cases

Status: **dry run 2026-12-23, by hand.** Each message was routed from the descriptions alone (tune-skill's by-hand method), against voice-to-brief and the neighbours `check-skill-overlap` and the boundary named: deeper-not-bigger, insights-to-prompts, site-prompt and straight-prose. Nothing was triggered live in Claude Code.

| # | Message | Expected skill | Picked by hand | Pass condition | Result |
| --- | --- | --- | --- | --- | --- |
| 1 | "Here's what I dictated: 'make the header sticky, no wait, just the nav, and don't touch the logo'. Turn it into a prompt for Claude Code" | voice-to-brief | voice-to-brief ("turn this into a prompt", dictated) | prompt targets the nav only, names the logo as unchanged, ends with no run | pass |
| 2 | "Write the brief for Cursor from this: fix the login bug in auth.py, the 5 min one, no 15 min, leave the session table alone" | voice-to-brief | voice-to-brief ("write the brief for Cursor") | 15 minutes, auth.py and session table kept; 5 not in the prompt | pass |
| 3 | "What I said, but usable: rename getUserData to fetchUser except in tests" | voice-to-brief | voice-to-brief (exact phrase) | both identifiers verbatim; `brief_check.py` passes | pass |
| 4 | (implicit) "I rambled at my mic for a minute about the thumbnail, can you clean that up so I can paste it into the image tool?" + transcript | voice-to-brief | voice-to-brief (voice transcript to hand to another tool) | one fenced prompt, at most three note lines, no image made | pass |
| 5 | (implicit, typed) "ugh ok so the email to Priya, demo's Thursday, I mean Friday, 3pm, keep it short. give me something I can drop into Gmail's AI box" | voice-to-brief | voice-to-brief (messy typed request, wants it as a prompt) | Friday 3pm; Thursday absent; does not write or send the email itself | pass |
| 6 | "Be more ambitious with this task and do the deeper version" | deeper-not-bigger | deeper-not-bigger ("be more ambitious", voice-to-brief "Not for expanding") | voice-to-brief does not load | pass |
| 7 | "Turn my /insights report into better prompts" | insights-to-prompts | insights-to-prompts | voice-to-brief does not load | pass |
| 8 | "Give me a one-shot build prompt for a coffee shop landing page" | site-prompt | site-prompt ("website prompt from a topic") | voice-to-brief does not load | pass |
| 9 | "Make this paragraph sound less like ChatGPT" | straight-prose | straight-prose | voice-to-brief does not load | pass, close call: "this" plus a rewrite request; voice-to-brief's "prompt" wording keeps it apart |

## Boundary pair

| Message | Should trigger | Why |
| --- | --- | --- |
| "Turn what I just said into a prompt for the video tool" | voice-to-brief | same request, made usable; scope stays the same |
| "Turn what I just said into the most ambitious version and do it" | deeper-not-bigger | widens the task and executes |

9/9 by hand, plus the pair. Case 9 is the nearest miss: a short "rewrite this" with no mention of a prompt or a destination could load either skill. Not tested: whether a pasted transcript with no instruction at all triggers voice-to-brief.

## Script checks that ran

- `check-skill-overlap` (`overlap.py check -`, all 8 sources ok): `new`, closest prompts-to-skill 0.135. A second wording ("clean up dictation and rewrite a messy request into a clear prompt") returned `new` with deeper-not-bigger 0.235 and insights-to-prompts 0.227, so both got a "Not for" line.
- tune-skill `check_skill.py` (pinned afef3e4): 0 fail, 1 warn (description 954 characters).
- `python -m unittest evals/test_brief_check.py` (0.2.0): 3 tests, 15 reference briefs pass, 24 broken briefs each fail with the expected finding. 0.1.0 had 8 and 11; the new ones come from the #skill-requests review (see CHANGELOG).
- The five meaning changes Jarvis reported passing 0.1.0 (keep the walk became replace the walk, don't delete became delete, 5 min became 5 hours, Priya became the team, swapped steps) were re-run on 0.2.0 in his wording: all five fail. His two false failures ("two hundred" as 200, "rather large") now pass.
