# Changelog

## 0.1.0 (2026-12-23)

First version, drafted in #skill-requests from Abdul's voice-to-brief request.

- `SKILL.md`: final request after corrections, a must-survive list, references resolved from context, one question only when the answer changes the result, a destination-shaped prompt, then a check and a stop. Typed input handled the same as speech.
- `scripts/brief_check.py`: deterministic check of a brief against what was said: missing exact values, dropped "keep" items, dropped corrections, taken-back values that came back, invented exact values.
- `evals/`: eight reference cases, eleven broken briefs that must fail, and by-hand trigger cases.
- `references/eval.md`: three-way test for whether screen context helps, with preferences held constant.
- Boundary lines against deeper-not-bigger, insights-to-prompts, site-prompt and straight-prose. `check-skill-overlap` returned `new` (closest 0.14; 0.24 against deeper-not-bigger on a second wording).
