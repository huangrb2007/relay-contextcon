# Relay — demo video script (<5 min)

Target 4:30. Screen-record terminal + dashboard only; voiceover lines below.
Record AFTER the real Meko datapack is wired, so Act 2/3 run on the real
backend and the metrics are submission-grade. Mock numbers (21.7%) are
illustrative only — do not quote them as results.

## 0:00–0:35 — The problem
Show three config files side by side (CLAUDE.md / AGENTS.md / Antigravity rules).
VO: "I run Claude Code, Codex and Antigravity on the same repo. Each one
starts every session from zero, keeps its own instruction file, and happily
repeats the dead end another agent already burned an hour on. Relay gives
all three one shared memory: a single Meko datapack."

## 0:35–1:40 — Act 1: Claude Code learns the hard way
Run `python3 -m relay` (or the live session). Highlight the records written:
standard (money = integer cents), dead end (timeout bumps don't fix the
checkout flake), verified fix (connection-pool exhaustion), ADR-014.
VO: "Claude Code debugs a flaky checkout test. The obvious fix — raise the
timeout — fails. The real cause is connection-pool exhaustion. Relay writes
all of it to Meko as typed memory: standard, dead end, fix, decision, each
with agent and session provenance."

## 1:40–2:50 — Act 2: Codex, fresh session, blocked from the dead end
Show Codex planning the naive timeout fix → dead-end guard: BLOCK, matched
record on screen. Then ranked recall and the sibling refund flake fixed
first try.
VO: "Codex opens a brand-new session — it never saw Act 1. It plans the same
naive timeout bump, and Relay's dead-end guard blocks it before a single
token is spent re-learning. It recalls the verified pattern instead and
fixes the refund flake first try."

## 2:50–3:50 — Act 3: Antigravity handoff + "why?"
Show the handoff brief, then `why()` decision trace. Open the dashboard
(`python3 -m relay serve`, http://127.0.0.1:8765) and search the datapack.
VO: "Antigravity gets a handoff brief assembled from the same datapack —
standards, decisions, dead ends, verified fixes. And when anyone asks why
the code looks like this, the decision trace answers from the recorded
conversations, not from guesswork."

## 3:50–4:30 — Metrics + close
Show metrics block (real-backend numbers). 
VO: "Recall costs fewer context tokens than re-briefing from scratch, one
dead end was blocked outright, and no agent repeated another's mistake.
One memory, every coding agent. That's Relay, built on Meko."
End card: repo URL + "ContextCon: Remember Everything".

## Recording checklist
- [x] Real Meko datapack wired, verified 2026-12-24 (6 records, cross-agent recall)
- [ ] Terminal font large, dashboard tab ready, notifications off
- [ ] No API key visible anywhere on screen
- [x] Export <5:00 (2026-12-25, 2:06, ~/workspace/goals/contextcon/files/Relay-ContextCon-demo.mp4)
- [ ] Upload unlisted/public, link into HackerEarth submission
