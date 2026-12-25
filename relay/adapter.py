"""Meko adapter layer.

The bridge talks to Meko exclusively through this interface, whose method
names mirror the real Meko MCP tools (docs.mekodata.ai):

    datapack_list / datapack_search
    memory_add / memory_search / memory_get_all
    conversation_create / conversation_add_message
    knowledgebase_upload_document / knowledgebase_search
    artifact_put / artifact_get
    context_search

Two implementations:
  * MockMeko  -- in-memory, dependency-free, used for the demo and tests.
  * MekoMCP   -- JSON-RPC 2.0 `tools/call` against the shared MCP endpoint
                 (https://mcp.mekodata.ai/mcp, Bearer mko_tkn_... key,
                 datapack_id passed on every call). Activated by env vars
                 MEKO_API_KEY + MEKO_DATAPACK_ID; no code change needed.
"""
from __future__ import annotations

import json
import math
import os
import re
import time
import urllib.request
import uuid
from collections import Counter
from dataclasses import asdict, dataclass, field


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_]+", text.lower())


@dataclass
class Memory:
    id: str
    datapack_id: str
    kind: str                 # decision | learning | deadend | fix | handoff | standard
    title: str
    body: str
    agent: str                # claude-code | codex | antigravity | human
    session: str = ""
    tags: list = field(default_factory=list)
    files: list = field(default_factory=list)
    confidence: float = 0.9
    collective: bool = False  # promoted to shared/collective memory
    created_at: float = field(default_factory=time.time)
    metadata: dict = field(default_factory=dict)

    def text(self) -> str:
        return f"[{self.kind}] {self.title}\n{self.body}"


class MockMeko:
    """In-memory stand-in for a Meko datapack, same tool surface."""

    def __init__(self, datapack_id: str = "relay-demo", name: str = "relay-demo"):
        self.datapack_id = datapack_id
        self.name = name
        self.memories: dict[str, Memory] = {}
        self.conversations: dict[str, list[dict]] = {}
        self.knowledge: dict[str, str] = {}
        self.artifacts: dict[str, str] = {}
        self.traces: list[dict] = []          # decision-trace events
        self.token_events: list[dict] = []

    # --- datapacks -----------------------------------------------------
    def datapack_list(self):
        return [{"id": self.datapack_id, "name": self.name,
                 "memories": len(self.memories)}]

    def datapack_search(self, query: str):
        return [d for d in self.datapack_list() if query.lower() in d["name"].lower()]

    # --- memory --------------------------------------------------------
    def memory_add(self, *, kind, title, body, agent, session="",
                   tags=None, files=None, confidence=0.9, collective=False,
                   metadata=None) -> Memory:
        m = Memory(id=uuid.uuid4().hex[:12], datapack_id=self.datapack_id,
                   kind=kind, title=title, body=body, agent=agent,
                   session=session, tags=tags or [], files=files or [],
                   confidence=confidence, collective=collective,
                   metadata=metadata or {})
        self.memories[m.id] = m
        self._trace("memory_add", agent, m.id, f"{kind}: {title}")
        return m

    def _score(self, query: str, m: Memory) -> float:
        """TF-IDF-ish relevance + tag/file boosts + confidence + recency."""
        q = Counter(_tokens(query))
        if not q:
            return 0.0
        doc = Counter(_tokens(m.title + " " + m.body + " " + " ".join(m.tags)))
        n = max(len(self.memories), 1)
        score = 0.0
        for term, qf in q.items():
            if term not in doc:
                continue
            df = sum(1 for x in self.memories.values()
                     if term in _tokens(x.title + " " + x.body))
            idf = math.log(1 + n / (1 + df))
            score += qf * (1 + math.log(doc[term])) * idf
        qset = set(q)
        if qset & {t.lower() for t in m.tags}:
            score *= 1.6
        if any(any(tok in f.lower() for tok in qset) for f in m.files):
            score *= 1.4
        age_days = (time.time() - m.created_at) / 86400
        score *= m.confidence * (0.85 + 0.15 * math.exp(-age_days / 30))
        if m.collective:
            score *= 1.15
        return round(score, 4)

    def memory_search(self, query: str, limit: int = 5, kinds=None):
        hits = [(self._score(query, m), m) for m in self.memories.values()
                if not kinds or m.kind in kinds]
        hits = sorted([h for h in hits if h[0] > 0], key=lambda h: -h[0])[:limit]
        self._trace("memory_search", "", "", f"q={query!r} hits={len(hits)}")
        return [{"score": s, **asdict(m)} for s, m in hits]

    def memory_get_all(self, limit: int = 100):
        ms = sorted(self.memories.values(), key=lambda m: m.created_at)
        return [asdict(m) for m in ms[:limit]]

    def context_search(self, query: str, limit: int = 5):
        """Unified search across memory + knowledge base (like Meko's)."""
        out = self.memory_search(query, limit)
        for name, text in self.knowledge.items():
            if set(_tokens(query)) & set(_tokens(text)):
                out.append({"score": 0.5, "kind": "knowledge", "title": name,
                            "body": text[:400], "agent": "knowledgebase"})
        return sorted(out, key=lambda h: -h["score"])[:limit]

    # --- conversations / decision traces -------------------------------
    def conversation_create(self, agent: str, title: str = "") -> str:
        cid = uuid.uuid4().hex[:12]
        self.conversations[cid] = []
        self._trace("conversation_create", agent, cid, title)
        return cid

    def conversation_add_message(self, conversation_id: str, agent: str,
                                 role: str, content: str, reasoning: str = ""):
        msg = {"agent": agent, "role": role, "content": content,
               "reasoning": reasoning, "at": time.time()}
        self.conversations.setdefault(conversation_id, []).append(msg)
        self._trace("conversation_add_message", agent, conversation_id, content[:80])
        return msg

    def _trace(self, event, agent, ref, detail):
        self.traces.append({"event": event, "agent": agent, "ref": ref,
                            "detail": detail, "at": time.time()})

    # --- knowledge base / artifacts ------------------------------------
    def knowledgebase_upload_document(self, name: str, text: str):
        self.knowledge[name] = text
        return {"name": name, "status": "indexed"}

    def knowledgebase_search(self, query: str, limit: int = 5):
        q = set(_tokens(query))
        return [{"title": n, "body": t[:400]} for n, t in self.knowledge.items()
                if q & set(_tokens(t))][:limit]

    def artifact_put(self, name: str, content: str):
        self.artifacts[name] = content
        return {"name": name, "bytes": len(content.encode())}

    def artifact_get(self, name: str):
        return self.artifacts.get(name)

    def track_token_usage(self, agent: str, tokens: int, label: str = ""):
        self.token_events.append({"agent": agent, "tokens": tokens, "label": label})


class MekoMCP:
    """Real Meko over the shared MCP endpoint (JSON-RPC tools/call).

    Env: MEKO_API_KEY (mko_tkn_...), MEKO_DATAPACK_ID,
         MEKO_MCP_URL (default https://mcp.mekodata.ai/mcp;
         local OSS Meko: http://127.0.0.1:7777/mcp).
    """

    def __init__(self, api_key=None, datapack_id=None, url=None):
        self.api_key = api_key or os.environ["MEKO_API_KEY"]
        self.datapack_id = datapack_id or os.environ["MEKO_DATAPACK_ID"]
        self.url = url or os.environ.get("MEKO_MCP_URL", "https://mcp.mekodata.ai/mcp")
        self._id = 0

    def _call(self, tool: str, args: dict):
        self._id += 1
        payload = json.dumps({
            "jsonrpc": "2.0", "id": self._id, "method": "tools/call",
            "params": {"name": tool,
                       "arguments": {"datapack_id": self.datapack_id, **args}},
        }).encode()
        req = urllib.request.Request(self.url, data=payload, headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "relay-contextcon/0.1",
        })
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode()
        # Streamable-HTTP MCP may answer as SSE; take the last data: line.
        if body.startswith("event:") or "\ndata:" in body:
            lines = [l[5:].strip() for l in body.splitlines() if l.startswith("data:")]
            body = lines[-1] if lines else body
        result = json.loads(body)
        if "error" in result:
            raise RuntimeError(f"Meko {tool}: {result['error']}")
        return result.get("result", {})

    # Same surface as MockMeko; records are stored as typed memory text
    # with structured metadata, mirroring how Meko memories carry metadata.
    def datapack_list(self):
        return self._call("datapack_list", {})

    def memory_add(self, *, kind, title, body, agent, session="",
                   tags=None, files=None, confidence=0.9, collective=False,
                   metadata=None):
        return self._call("memory_add", {
            "content": f"[relay:{kind}] {title}\n{body}",
            "metadata": {"kind": kind, "agent": agent, "session": session,
                         "tags": tags or [], "files": files or [],
                         "confidence": confidence, "collective": collective,
                         **(metadata or {})},
        })

    def memory_search(self, query: str, limit: int = 5, kinds=None):
        return self._call("memory_search", {"query": query, "limit": limit})

    def memory_get_all(self, limit: int = 100):
        return self._call("memory_get_all", {"limit": limit})

    def context_search(self, query: str, limit: int = 5):
        return self._call("context_search", {"query": query, "limit": limit})

    def conversation_create(self, agent: str, title: str = ""):
        return self._call("conversation_create", {"title": title or agent})

    def conversation_add_message(self, conversation_id, agent, role, content,
                                 reasoning=""):
        return self._call("conversation_add_message", {
            "conversation_id": conversation_id, "role": role,
            "content": content, "reasoning": reasoning})

    def knowledgebase_upload_document(self, name: str, text: str):
        return self._call("knowledgebase_upload_document",
                          {"name": name, "content": text})

    def knowledgebase_search(self, query: str, limit: int = 5):
        return self._call("knowledgebase_search", {"query": query, "limit": limit})

    def artifact_put(self, name: str, content: str):
        return self._call("artifact_put", {"name": name, "content": content})

    def artifact_get(self, name: str):
        return self._call("artifact_get", {"name": name})


def get_backend():
    """Real Meko when credentials exist, mock otherwise."""
    if os.environ.get("MEKO_API_KEY") and os.environ.get("MEKO_DATAPACK_ID"):
        return MekoMCP(), "meko-mcp"
    return MockMeko(), "mock"
