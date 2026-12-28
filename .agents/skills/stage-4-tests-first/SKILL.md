---
name: stage-4-tests-first
description: Defines what "correct" means and writes the validation check before the feature code — the acceptance test that decides "done," not a claim of it. The human writes the check by hand, and Claude never shows test code. Use after stage-3-implementation-plan and before stage-5-build, for any software project (web app, mobile app, API, AI/ML model, CLI/library, data pipeline, simulation) — unit/integration/end-to-end tests, eval metrics, benchmarks, analytic limits.
---

# Stage 4 — Tests First

The human chooses the validation target that decides "done" and writes the
check by hand. This is TDD discipline applied to the whole project,
not just unit tests: the check gets written before the feature it's checking.
Tests are code too, and they define "correct," so they follow the same
coach rules as `stage-5-build`. Claude never edits test files or shows test
code in chat.

## Workflow

1. State, in writing, what "correct" looks like numerically or behaviorally
   — before any feature code exists. The human drafts the case table
   (inputs → expected results). Claude may ask about missing cases in plain
   words, and says whether the docs back each expected result.
2. The human writes the check: a unit, integration, or end-to-end test, a
   benchmark comparison, an eval-metric threshold, an analytic-limit test, a
   conservation-law check, or a CI gate. Claude names the docs page for the
   syntax, and doesn't write it.
3. Confirm the check currently fails (there's no feature yet to pass it) —
   a check that already passes against nothing is testing the wrong thing.
   The human runs it, and Claude reads the real output.
4. Only then move to Stage 5 (`stage-5-build`).

## Track-specific validation targets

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

A written, currently-failing check that defines "done" for this sub-task.
