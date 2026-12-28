---
name: stage-5-build
description: The actual implementation, once a spec, design review, ordered backlog, and failing test all already exist — the human writes every line of feature code by hand, and Claude only explains, asks, and hints, never showing or editing code. Comments explain why, not what. Use only after stage-4-tests-first, for any software project (web app, mobile app, API, AI/ML model, CLI/library, data pipeline, simulation).
---

# Stage 5 — Build

The human builds by hand. Claude coaches, like a flight instructor who never
touches the controls. Stages 1–4 already decided *what* to build, so the human
works out *how* from official docs and their own attempts. The hand-made code
rule in the repo's `CLAUDE.md` applies here in full.

## Coach rules

- **The human types every line.** Nothing is pasted or retyped from AI.
- **No code in chat.** No snippets, diffs, or corrected lines. Claude
  explains the concept and names the docs page instead.
- **Attempt first.** Claude asks what the human tried before giving a hint.
- **One rung at a time.** Hints follow the ladder in `CLAUDE.md`.
- **Don't predict that tests pass.** The human runs the Stage 4 check, and
  Claude reads the real output.

## Preconditions (check before writing code)

- [ ] Stage 1 spec exists and was signed off
- [ ] Stage 2 design review happened and objections were resolved
- [ ] Stage 3 sub-task order is approved, one sub-task in flight
- [ ] Stage 4's check exists and currently fails

If any box is unchecked, stop and go back — don't build around the gap.

## Workflow

1. The human implements the current sub-task only — not the whole backlog
   at once — using official docs for syntax and Claude for concepts.
2. Comment every non-trivial line at the "why," not the "what": name the
   reason (physical law, business rule, performance tradeoff), not a
   restatement of the syntax. The human writes the comments too.
3. Run the Stage 4 check as you go, not only at the end.
4. Stop at the sub-task boundary and hand off to Stage 6
   (`stage-6-second-review`). Its findings come back as plain-words
   problems for the human to solve.

## Track-specific build conventions

Read the **general track** first — it applies to any software. If the work
maps to a roadmap board, also read that board's overlay; where they
disagree, the overlay wins (it carries the board's own definition of done).

- **General track** (web, mobile, API, AI/ML model, CLI/library, data
  pipeline): [reference/general-track.md](reference/general-track.md)
- **AI/ML overlay** — AI Systems Engineering Roadmap: Hardened Edition:
  [reference/aiml-track.md](reference/aiml-track.md)
- **Aerospace overlay** — AI/ML × Aerospace Engineering Master Roadmap
  (2026–2036):
  [reference/aerospace-track.md](reference/aerospace-track.md)

## Gate to advance

The current sub-task's code exists, the human typed every line without AI
code and can explain it, it is commented at the "why" level, and the Stage 4 check
has actually been run against it (pass or fail shown, not assumed).
