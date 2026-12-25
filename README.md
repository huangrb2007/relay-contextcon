# Relay — One Memory, Every Coding Agent

**ContextCon: Remember Everything** (YugabyteDB Meko) · Theme 01: Coding agents

Claude Code, Codex and Antigravity each start every session from zero and
keep separate instruction files (`CLAUDE.md`, `AGENTS.md`, …) that drift.
Relay puts **one shared Meko datapack** under all three: decisions,
learnings, dead ends, verified fixes and handoffs written by any agent are
recalled — ranked by relevance — by the others, with decision traces
answering *"why did the agent do that?"* and token metrics vs. re-briefing
from scratch.

## Run it (zero dependencies, Python 3.10+ stdlib only)

```sh
python3 -m relay            # seeded 3-agent demo (mock Meko backend)
python3 -m relay serve      # web dashboard at http://127.0.0.1:8765
python3 -m unittest discover -s tests -v
```

Demo story: Claude Code debugs a flaky checkout test (dead end: timeout
bumps; real fix: connection-pool exhaustion) and records standard +
dead end + fix + ADR. Codex, in a fresh session, plans the naive timeout
fix — the **dead-end guard BLOCKs it** — recalls the verified pattern and
fixes the sibling refund flake first try. Antigravity gets a handoff brief
and a decision trace. Metrics print context tokens with memory vs. the
full-re-brief baseline.

## How Meko is used

All storage goes through `relay/adapter.py`, whose interface mirrors the
real Meko MCP tools (docs.mekodata.ai):

| Meko primitive | Relay use |
|---|---|
| Datapack | One project datapack shared by Claude Code / Codex / Antigravity |
| `memory_add` / `memory_search` / `memory_get_all` | Typed records (decision, learning, deadend, fix, handoff, standard) with agent/session provenance, tags, files, confidence; relevance-ranked recall |
| Collective memory (promote) | Standards/ADRs promoted so every agent retrieves them |
| `conversation_create` / `conversation_add_message` | Per-agent session traces with reasoning — the decision-trace substrate |
| `knowledgebase_upload_document` / `knowledgebase_search` | Project docs/runbooks searchable alongside memory (`context_search`) |
| `artifact_put` / `artifact_get` | Versioned outputs (briefs, reports) shared across sessions |
| `context_search` | Unified memory + knowledge retrieval |

Backends:
- **MockMeko** (default): in-memory, same tool surface, TF-IDF-style
  relevance + tag/file boosts + confidence/recency weighting. Lets the
  demo and tests run anywhere with no account.
- **MekoMCP**: JSON-RPC `tools/call` to the shared endpoint
  `https://mcp.mekodata.ai/mcp` (Bearer `mko_tkn_…`, `datapack_id` on
  every call), or local open-source Meko at `http://127.0.0.1:7777/mcp`.
  Switch by env only — no code change:

```sh
export MEKO_API_KEY=mko_tkn_...
export MEKO_DATAPACK_ID=<datapack id>
# optional: export MEKO_MCP_URL=http://127.0.0.1:7777/mcp
python3 -m relay
```

## Layout

```
relay/adapter.py    Meko interface + MockMeko + MekoMCP (real MCP client)
relay/bridge.py     Relay logic: record/recall, dead-end guard,
                    handoff brief, why() decision trace, token metrics
relay/demo.py       seeded 3-agent scenario
relay/dashboard.py  stdlib web dashboard (/api/state, /api/search)
tests/test_relay.py 6 unit/integration tests
```

## Real-backend verification (2026-12-24, measured)

Datapack **Relay ContextCon** (`b333789b-4781-4bdf-8c9b-ff5c8809d816`) on
the hosted Meko MCP endpoint. The 6 seeded demo records (standard, dead
end, fix, ADR decision by `claude_code:relay`; refund fix by
`codex:relay`; handoff) were written with `memory_add`
(1.76–2.90 s per call, all returned event `ADD`; `memory_get_all`
confirms 6 memories). Cross-agent recall verified with `memory_search` /
`context_search` under different `agent_id`s (2.60–3.14 s per call):

- As `codex:relay`, "raise timeout and add retries for flaky refund
  test" → top hit is Claude Code's dead end (score 0.586).
- As `codex:relay`, "flaky test connection pool checkout refund fix" →
  top hit is Claude Code's verified pool-exhaustion fix (0.679).
- As `antigravity:relay`, "why pool.connection() … ADR" → ADR-014
  decision in top 3 (0.370), behind the two fixes it produced.
- `context_search` as `antigravity:relay` for partial-refund handoff
  context → standard (0.514), fixes, decision and handoff all returned
  from the memory source; knowledge base empty (nothing uploaded yet).

## Still to wire before submission

1. ~~Meko account + API key + datapack + real-backend seed/recall~~
   done 2026-12-24 (see verification above; mock token numbers remain
   illustrative only).
2. Connect the real agents via MCP config (Claude Code / Codex /
   Antigravity) so sessions write live, not simulated clients.
3. Public GitHub repo + <5 min demo video (script: `DEMO_SCRIPT.md`) +
   HackerEarth submission (draft: `SUBMISSION.md`, deadline 2027-01-17 PT).
