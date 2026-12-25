"""Seeded demo: three coding agents, one shared Meko datapack.

Act 1  Claude Code debugs a flaky checkout test, hits a dead end,
       finds the real fix, records decision + dead end + fix.
Act 2  Codex (fresh session, different agent) gets a related task,
       recalls the learning, dead-end guard BLOCKs the naive retry,
       applies the verified pattern immediately.
Act 3  Antigravity receives a handoff brief and answers "why?" from
       the decision trace. Token metrics printed at the end.
"""
from .adapter import get_backend
from .bridge import Relay


def run_demo(verbose=True):
    backend, mode = get_backend()
    r = Relay(backend)
    say = print if verbose else (lambda *a: None)
    say(f"=== Relay demo (backend: {mode}) ===\n")

    # ---- Act 1: Claude Code learns the hard way -------------------------
    say("--- Act 1: Claude Code, session 1 ---")
    r.start_session("claude-code", "Fix flaky checkout test test_checkout_timeout")
    r.record("claude-code", "standard",
             "Money is integer cents, never float",
             "All amounts in checkout are integer cents. Floats caused rounding "
             "bugs in 2025; reviewers reject float money on sight.",
             tags=["checkout", "money"], files=["src/checkout.py"], collective=True)
    r.record("claude-code", "deadend",
             "Raising test timeout does NOT fix checkout flakiness",
             "Tried bumping pytest timeout 5s->30s and adding retries: still "
             "flaky 1/20. Root cause is elsewhere; do not retry timeout bumps.",
             tags=["checkout", "flaky", "timeout"], files=["tests/test_checkout.py"])
    fix = r.record("claude-code", "fix",
                   "Flaky checkout = connection pool exhaustion",
                   "checkout opens a DB connection per line item without closing; "
                   "under parallel tests the pool (size 5) exhausts and waits. "
                   "Fix: use `with pool.connection()` context manager in "
                   "src/checkout.py charge(). Verified: 200/200 runs green.",
                   tags=["checkout", "pool", "flaky"], files=["src/checkout.py"])
    r.record("claude-code", "decision",
             "ADR-014: all DB access via pool.connection() context manager",
             "Decided after the checkout flake: raw pool.acquire() without "
             "release is banned repo-wide; lint rule added.",
             tags=["database", "pool", "adr"], collective=True)
    r.promote(fix.id)
    say("Claude recorded: 1 standard, 1 dead end, 1 verified fix, 1 ADR.\n")

    # ---- Act 2: Codex, fresh session, related task ----------------------
    say("--- Act 2: Codex, fresh session (never saw Act 1) ---")
    r.start_session("codex", "Fix flaky refund test test_refund_timeout")
    check = r.check_deadends("codex", "raise timeout and add retries for flaky refund test")
    say(f"Codex plans naive fix -> dead-end guard: {check['verdict']}")
    for h in check["matches"]:
        say(f"  matched [{h['kind']}] by {h['agent']}: {h['title']} (score {h['score']})")
    hits = r.recall("codex", "flaky test pool connection checkout refund")
    say("Codex recalls shared memory:")
    for h in hits:
        say(f"  [{h['kind']}] ({h['agent']}, score {h['score']}) {h['title']}")
    r.record("codex", "fix",
             "Refund flake fixed with pool.connection() pattern",
             "Applied ADR-014 pattern from shared memory to src/refund.py; "
             "no timeout bump needed. 200/200 green first try.",
             tags=["refund", "pool", "flaky"], files=["src/refund.py"])
    say("Codex applied the verified pattern first try — no repeated dead end.\n")

    # ---- Act 3: Antigravity handoff + why -------------------------------
    say("--- Act 3: Antigravity handoff brief + decision trace ---")
    r.start_session("antigravity", "Add partial-refund support to checkout")
    brief = r.handoff_brief("antigravity", "checkout refund pool money cents")
    say(brief)
    why = r.why("pool connection manager decision")
    say("Why pool.connection()? Decision trace:")
    for h in why["memories"][:2]:
        say(f"  [{h['kind']}] {h['title']} — {h['body'][:110]}...")
    for t in why["trace_events"][-4:]:
        say(f"  trace: {t['event']} by {t['agent'] or '-'}: {t['detail'][:70]}")

    rep = r.report()
    say("\n--- Metrics ---")
    say(f"memories in datapack : {rep['memories']}")
    say(f"recall calls         : {rep['recall_calls']}")
    say(f"dead ends blocked    : {rep['deadends_blocked']}")
    say(f"context tokens (memory)  : {rep['tokens_with_memory']}")
    say(f"context tokens (baseline): {rep['tokens_baseline']}  (full re-brief)")
    say(f"tokens saved         : {rep['tokens_saved']} ({rep['savings_pct']}%)")
    return r, rep


if __name__ == "__main__":
    run_demo()
