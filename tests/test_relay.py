import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from relay.adapter import MockMeko
from relay.bridge import Relay
from relay.demo import run_demo


class TestRelay(unittest.TestCase):
    def setUp(self):
        self.r = Relay(MockMeko())
        self.r.start_session("claude-code", "fix flaky checkout")
        self.r.record("claude-code", "deadend",
                      "Raising timeout does not fix checkout flakiness",
                      "Timeout bumps and retries still flaky; pool exhaustion.",
                      tags=["checkout", "flaky", "timeout"])
        self.r.record("claude-code", "fix",
                      "Pool exhaustion fix via pool.connection()",
                      "Use context manager; verified 200/200 green.",
                      tags=["checkout", "pool"])

    def test_cross_agent_recall(self):
        hits = self.r.recall("codex", "flaky checkout pool")
        self.assertTrue(hits)
        self.assertEqual(hits[0]["agent"], "claude-code")

    def test_deadend_guard_blocks(self):
        out = self.r.check_deadends("codex", "raise timeout retries flaky checkout")
        self.assertEqual(out["verdict"], "BLOCK")

    def test_deadend_guard_clear(self):
        out = self.r.check_deadends("codex", "rename variable in readme")
        self.assertEqual(out["verdict"], "CLEAR")

    def test_handoff_brief_has_sections(self):
        brief = self.r.handoff_brief("antigravity", "checkout flaky pool")
        self.assertIn("DO NOT RETRY", brief)
        self.assertIn("Verified fixes", brief)

    def test_token_savings_positive(self):
        for _ in range(3):
            self.r.recall("codex", "checkout pool")
        rep = self.r.report()
        self.assertGreater(rep["tokens_saved"], 0)

    def test_demo_end_to_end(self):
        _, rep = run_demo(verbose=False)
        self.assertGreaterEqual(rep["memories"], 5)
        self.assertGreaterEqual(rep["deadends_blocked"], 1)


if __name__ == "__main__":
    unittest.main()
