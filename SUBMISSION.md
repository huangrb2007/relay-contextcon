# ContextCon submission draft — Relay

Fill the bracketed fields once the real datapack run and repo are live.
Deadline: 2027-01-17 23:59 PT. Team: Rongbin's Team (solo), registered
2026-12-24 on HackerEarth.

## Title
Relay — One Memory, Every Coding Agent

## Theme
01: Coding agents

## One-liner
Claude Code, Codex and Antigravity share one Meko datapack, so a dead end
one agent hits blocks the others from repeating it, and every decision
stays traceable.

## Description (paste-ready)
Developers increasingly run several coding agents on one repo — Claude
Code, Codex, Antigravity — but each starts every session from zero and
keeps its own instruction file (CLAUDE.md, AGENTS.md, …) that drifts out
of sync. The expensive failure mode is repetition: one agent burns an hour
proving that raising a test timeout does not fix a flake, and the next
agent, in a fresh session, tries exactly that.

Relay puts one shared Meko datapack under all three agents. Everything an
agent learns is written as typed memory — decision, learning, dead end,
verified fix, handoff, standard — with agent/session provenance, tags,
files and confidence. Before an agent acts on a plan, Relay's dead-end
guard checks it against recorded dead ends and returns BLOCK / WARN /
CLEAR. Recall is relevance-ranked (memory_search + context_search over
memory and knowledge base), standards and ADRs are promoted to collective
memory so every agent retrieves them, per-agent session traces
(conversation_create / conversation_add_message) power a decision trace
that answers "why did the agent do that?", and versioned briefs/reports
are shared as artifacts (artifact_put / artifact_get).

The demo runs a seeded three-act scenario: Claude Code debugs a flaky
checkout test (dead end: timeout bumps; real fix: connection-pool
exhaustion) and records a standard, the dead end, the verified fix and an
ADR. Codex, in a fresh session that never saw Act 1, plans the naive
timeout fix and is blocked by the guard, recalls the verified pattern,
and fixes the sibling refund flake first try. Antigravity receives a
handoff brief assembled from the same datapack, plus a decision trace.
Verified on the real hosted Meko backend (2026-12-24): datapack
"Relay ContextCon" holds the 6 seeded records (standard, dead end, fix,
ADR decision, refund fix, handoff), written via memory_add at
1.76–2.90 s per call. Cross-agent recall under a different agent_id
returns the right records first: Codex querying the naive timeout plan
gets Claude Code's dead end as top hit (score 0.586), Codex querying
the flaky-pool fix gets the verified fix first (0.679), and
Antigravity's context_search returns the standard, fixes, ADR and
handoff together (search calls 2.60–3.14 s). [Token-savings numbers
from the mock demo are illustrative; replace with a measured
real-session comparison before submitting if available.]

Relay is zero-dependency Python 3 (stdlib only). The adapter mirrors the
real Meko MCP tool surface; a mock backend with the same interface lets
anyone run the demo and tests with no account, and switching to real Meko
is two environment variables (MEKO_API_KEY, MEKO_DATAPACK_ID) with no
code change.

## How Meko is used (judging: Use of Meko 30%)
- Datapack: one project datapack shared by Claude Code / Codex / Antigravity
- memory_add / memory_search / memory_get_all: typed records, ranked recall
- Collective memory: standards/ADRs promoted for every agent
- conversation_create / conversation_add_message: session traces → decision trace
- knowledgebase_upload_document / knowledgebase_search + context_search:
  runbooks searchable alongside memory
- artifact_put / artifact_get: versioned handoff briefs and reports

## Links
- GitHub repo: [public URL — publish under huangrb2007]
- Demo video (<5 min): recorded 2026-12-25, 2:06, 1920x1080, at ~/workspace/goals/contextcon/files/Relay-ContextCon-demo.mp4 — [upload URL pending]

## Status log
- 2026-12-24: HackerEarth registration done (Rongbin's Team, solo).
- 2026-12-24: Meko free account + API key created and saved by user;
  key connected via secure vault. Datapack "Relay ContextCon"
  (b333789b-4781-4bdf-8c9b-ff5c8809d816) created after initial
  site-side failures; 6 seed records written via memory_add and
  cross-agent recall verified via memory_search/context_search
  (details in README "Real-backend verification").
- Prototype + 6 tests passing locally; demo verified on mock backend.
- 2026-12-25: Demo video recorded (2:06, English VO, 6 slides incl. real-backend measured numbers; mock token % not quoted). Tests re-run 6/6 pass. Remaining: public GitHub repo (user publishes), upload demo, HackerEarth submission by 2027-01-17 PT.
