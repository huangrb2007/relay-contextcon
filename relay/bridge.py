"""Relay bridge: the shared-memory logic every coding agent sits on.

Claude Code, Codex and Antigravity each get a thin client; all of them
read/write ONE Meko datapack through the adapter. The bridge adds:
  * typed records (decision / learning / deadend / fix / handoff / standard)
  * dead-end guard: check before retrying a fix another agent proved fails
  * handoff brief: compact context pack for a fresh session
  * decision tracing: "why did the agent do that?" answered from traces
  * token metrics: context tokens with memory vs re-explaining from scratch
"""
from __future__ import annotations

import time

AGENTS = ("claude-code", "codex", "antigravity")


def est_tokens(text: str) -> int:
    return max(1, len(text) // 4)


class Relay:
    def __init__(self, backend):
        self.meko = backend
        self.sessions: dict[str, str] = {}   # agent -> conversation id
        self.metrics = {"recall_calls": 0, "tokens_with_memory": 0,
                        "tokens_baseline": 0, "deadends_blocked": 0}

    # --- session lifecycle ---------------------------------------------
    def start_session(self, agent: str, task: str) -> str:
        cid = self.meko.conversation_create(agent, title=task)
        self.sessions[agent] = cid
        self.meko.conversation_add_message(cid, agent, "user", task)
        return cid

    def note(self, agent: str, content: str, reasoning: str = ""):
        cid = self.sessions.get(agent) or self.start_session(agent, content[:60])
        return self.meko.conversation_add_message(
            cid, agent, "assistant", content, reasoning=reasoning)

    # --- write path ------------------------------------------------------
    def record(self, agent, kind, title, body, tags=None, files=None,
               confidence=0.9, collective=False):
        m = self.meko.memory_add(kind=kind, title=title, body=body, agent=agent,
                                 session=self.sessions.get(agent, ""),
                                 tags=tags, files=files, confidence=confidence,
                                 collective=collective)
        self.note(agent, f"recorded {kind}: {title}", reasoning=body[:200])
        return m

    def promote(self, memory_id: str):
        """Promote a private memory to collective memory for every agent."""
        m = self.meko.memories.get(memory_id) if hasattr(self.meko, "memories") else None
        if m:
            m.collective = True
        return bool(m)

    # --- read path -------------------------------------------------------
    def recall(self, agent: str, query: str, limit: int = 5):
        hits = self.meko.memory_search(query, limit=limit)
        self.metrics["recall_calls"] += 1
        packed = "\n".join(f"[{h['kind']}] {h['title']}: {h['body']}" for h in hits)
        self.metrics["tokens_with_memory"] += est_tokens(packed)
        # Baseline: without shared memory the agent must be re-briefed with
        # the full project history (every memory + conversation so far).
        history = "\n".join(m["body"] for m in self.meko.memory_get_all())
        for msgs in getattr(self.meko, "conversations", {}).values():
            history += "\n" + "\n".join(x["content"] for x in msgs)
        self.metrics["tokens_baseline"] += est_tokens(history)
        self.note(agent, f"recalled {len(hits)} memories for: {query}")
        return hits

    def check_deadends(self, agent: str, planned_fix: str):
        """BLOCK / WARN / CLEAR before an agent retries a known dead end."""
        hits = self.meko.memory_search(planned_fix, limit=5, kinds=["deadend"])
        strong = [h for h in hits if h["score"] >= 2.0]
        if strong:
            self.metrics["deadends_blocked"] += 1
            verdict = "BLOCK"
        elif hits:
            verdict = "WARN"
        else:
            verdict = "CLEAR"
        self.note(agent, f"dead-end check [{verdict}]: {planned_fix}")
        return {"verdict": verdict, "matches": hits}

    def handoff_brief(self, agent: str, task: str, limit: int = 8) -> str:
        hits = self.recall(agent, task, limit=limit)
        lines = [f"# Handoff brief for {agent}", f"Task: {task}", ""]
        for kind, label in [("standard", "Standards"), ("decision", "Decisions"),
                            ("deadend", "Dead ends — DO NOT RETRY"),
                            ("fix", "Verified fixes"), ("learning", "Learnings"),
                            ("handoff", "Handoffs")]:
            group = [h for h in hits if h["kind"] == kind]
            if group:
                lines.append(f"## {label}")
                lines += [f"- ({h['agent']}) {h['title']}: {h['body']}" for h in group]
                lines.append("")
        return "\n".join(lines)

    # --- decision tracing --------------------------------------------------
    def why(self, query: str):
        """Answer 'why did the agent do that?' from memories + traces."""
        hits = self.meko.memory_search(query, limit=3)
        traces = [t for t in getattr(self.meko, "traces", [])
                  if any(w in t["detail"].lower() for w in query.lower().split())]
        return {"memories": hits, "trace_events": traces[-10:]}

    def report(self):
        m = self.metrics
        saved = m["tokens_baseline"] - m["tokens_with_memory"]
        pct = round(100 * saved / m["tokens_baseline"], 1) if m["tokens_baseline"] else 0.0
        return {**m, "tokens_saved": saved, "savings_pct": pct,
                "memories": len(self.meko.memory_get_all()),
                "generated_at": time.strftime("%Y-%m-%d %H:%M:%S")}
