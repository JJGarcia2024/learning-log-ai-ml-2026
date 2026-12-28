---
name: stage-infinite-debug-maintain
description: Runs underneath every other stage, not after them — reproduce, isolate, root-cause, fix, prevent recurrence. Use whenever something breaks, drifts, or needs upkeep on any software project (web app, mobile app, API, AI/ML model, CLI/library, data pipeline, simulation) — not only after stage-7-ship, but at any point a bug surfaces during any other stage.
---

# Stage ∞ — Debug & Maintain

Split: the human debugs and writes every fix by hand; Claude asks and hints,
using the ladder in the repo's `CLAUDE.md`. Debugging
isn't "a phase" that runs after Stage 7 — it runs the whole way through,
underneath every stage above. Treat any bug found mid-Stage-5 as entering
this stage immediately, not as a note to fix "later."

## Workflow (do not skip steps)

1. **Reproduce.** Full error/traceback + minimal reproducible case. State
   what the failure *means* — for the user, physically, or for the
   deliverable — before
   touching anything.
2. **Hypothesize.** The human names two likely root causes with reasoning.
   Claude asks questions that test the reasoning.
3. **Isolate.** The smallest test that distinguishes between the hypotheses.
4. **Fix.** The human writes the fix, then explains (a) why the original was wrong, (b) why the fix is
   correct, (c) what the fix doesn't address.
5. **Harden.** The human adds an assertion or test capturing the invariant that was
   violated, so this class of bug can't silently return.
6. Claude quizzes the human on the fix. If they can't explain it, go back to
   step 2.

## Track-specific debugging references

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

The fix is applied (written by the human), and a new assertion/test now guards the
specific invariant that broke.
