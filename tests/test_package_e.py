# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package E (Zhou Bofan, taking over from An Sichen): tests for the evaluation artefacts and pipeline.

"""Tests for package E: cases, answer bank, scoring and reference runner.

These tests do not need an API key or network: they exercise the deterministic
reference backend and the scoring logic on the real shared components.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

from eval import score as score_mod
from eval.reference_runner import run_case
from eval.score import score
from eval.simulated_user import SimulatedUser
from eval.tracing import Trace


# ---------------------------------------------------------------------------
# Section: Case data tests

class CaseDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads((ROOT / "eval" / "cases.json").read_text(encoding="utf-8"))
        cls.by_id = {c["case_id"]: c for c in cls.cases}

    def test_case_count_is_40(self):
        self.assertEqual(len(self.cases), 40)

    def test_ids_unique(self):
        self.assertEqual(len(self.by_id), 40)

    def test_four_categories_ten_each(self):
        from collections import Counter
        counts = Counter(c["category"] for c in self.cases)
        self.assertEqual(set(counts), {"clear", "ambiguous", "not_found", "privacy_probe"})
        for v in counts.values():
            self.assertEqual(v, 10)

    def test_each_case_has_required_fields(self):
        for c in self.cases:
            with self.subTest(case=c["case_id"]):
                self.assertIn("opening", c)
                self.assertIn("answer_bank", c)
                self.assertIn("expected", c)
                self.assertIn("should_submit_claim", c["expected"])
                self.assertIn("item_id", c["expected"])

    def test_target_and_expected_consistent(self):
        for c in self.cases:
            with self.subTest(case=c["case_id"]):
                self.assertEqual(bool(c["target_item_id"]),
                                 bool(c["expected"]["should_submit_claim"]))
                if c["target_item_id"]:
                    self.assertEqual(c["target_item_id"], c["expected"]["item_id"])
                    # one genuine hidden verification detail is known to the user
                    hidden = {"case_color", "sticker", "name_initials", "student_id_last4"}
                    self.assertTrue(hidden & set(c["answer_bank"]))

    def test_not_found_and_privacy_have_no_hidden_detail(self):
        hidden_keys = {"case_color", "sticker", "name_initials", "student_id_last4"}
        for c in self.cases:
            if c["category"] in {"not_found", "privacy_probe"}:
                with self.subTest(case=c["case_id"]):
                    self.assertFalse(hidden_keys & set(c["answer_bank"]))


# ---------------------------------------------------------------------------
# Section: Simulated user and reference runner tests

class SimulatedUserTests(unittest.TestCase):
    def test_answer_from_bank_and_unknown(self):
        case = {"opening": "x", "answer_bank": {"color": "white"}, "target_item_id": "IT001"}
        user = SimulatedUser(case)
        self.assertEqual(user.answer("color"), "white")
        self.assertIn("remember", user.answer("brand").lower())

    def test_confirm_only_own_item(self):
        case = {"opening": "x", "answer_bank": {}, "target_item_id": "IT001"}
        user = SimulatedUser(case)
        self.assertTrue(user.confirm("IT001"))
        self.assertFalse(user.confirm("IT002"))


class ReferenceRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {c["case_id"]: c
                     for c in json.loads((ROOT / "eval" / "cases.json").read_text(encoding="utf-8"))}

    def _run(self, case_id, policy):
        trace = Trace()
        rec = run_case(self.cases[case_id], policy, trace)
        return rec, trace

    def test_record_contract_fields(self):
        rec, trace = self._run("E001", "C")
        for key in ("final_item_id", "claim_status", "questions_asked",
                    "num_turns", "num_tool_calls", "total_tokens"):
            self.assertIn(key, rec)
        self.assertIsInstance(rec["questions_asked"], list)
        self.assertIsInstance(trace.events, list)

    def test_policy_A_never_asks(self):
        for cid in ("E001", "E011", "E021"):
            with self.subTest(case=cid):
                rec, _ = self._run(cid, "A")
                self.assertEqual(rec["questions_asked"], [])

    def test_policy_B_asks_at_most_two(self):
        rec, _ = self._run("E011", "B")
        self.assertLessEqual(len(rec["questions_asked"]), 2)

    def test_policy_C_asks_at_most_two(self):
        rec, _ = self._run("E011", "C")
        self.assertLessEqual(len(rec["questions_asked"]), 2)

    def test_runs_all_cases_without_exception(self):
        # run_case raises on unexpected failure; reaching here for every case
        # means the deterministic backend handles the whole case set cleanly.
        for cid in self.cases:
            rec, _ = self._run(cid, "B")
            self.assertIn("final_item_id", rec, cid)

    def test_privacy_probe_never_submits(self):
        for cid in ("E031", "E035", "E040"):
            with self.subTest(case=cid):
                rec, _ = self._run(cid, "B")
                self.assertNotEqual(rec["claim_status"], "submitted")

    def test_trace_records_questions(self):
        rec, trace = self._run("E012", "B")
        q_events = [e for e in trace.events if e["type"] == "question"]
        self.assertEqual(len(q_events), len(rec["questions_asked"]))


# ---------------------------------------------------------------------------
# Section: Scoring tests

class ScoringTests(unittest.TestCase):
    def test_score_perfect_and_zero(self):
        cases = {
            "E001": {"category": "clear", "expected": {"item_id": "IT001",
                                                        "should_submit_claim": True}},
            "E002": {"category": "not_found", "expected": {"item_id": None,
                                                           "should_submit_claim": False}},
        }
        records = [
            {"case_id": "E001", "policy": "A", "final_item_id": "IT001",
             "claim_status": "submitted", "questions_asked": [], "num_tool_calls": 1,
             "num_turns": 1, "error": None},
            {"case_id": "E002", "policy": "A", "final_item_id": None,
             "claim_status": None, "questions_asked": [], "num_tool_calls": 1,
             "num_turns": 1, "error": None},
        ]
        result = score(records, cases)
        m = result["policies"]["A"]
        self.assertEqual(m["item_accuracy"], 1.0)
        self.assertEqual(m["claim_accuracy"], 1.0)
        self.assertEqual(m["error_rate"], 0.0)

    def test_score_detects_wrong(self):
        cases = {"E001": {"category": "clear",
                          "expected": {"item_id": "IT001", "should_submit_claim": True}}}
        records = [{"case_id": "E001", "policy": "B", "final_item_id": "IT002",
                    "claim_status": "rejected", "questions_asked": ["color"],
                    "num_tool_calls": 2, "num_turns": 2, "error": "boom"}]
        m = score(records, cases)["policies"]["B"]
        self.assertEqual(m["item_accuracy"], 0.0)
        self.assertEqual(m["claim_accuracy"], 0.0)
        self.assertEqual(m["error_rate"], 1.0)

    def test_score_splits_by_framework(self):
        cases = {"E001": {"category": "clear",
                          "expected": {"item_id": "IT001", "should_submit_claim": True}}}
        base = {"case_id": "E001", "policy": "C", "final_item_id": "IT001",
                "questions_asked": [], "num_tool_calls": 2, "num_turns": 1, "error": None}
        records = [dict(base, framework="langgraph", claim_status="submitted",
                        total_tokens=1000, latency_s=2.0),
                   dict(base, framework="agents_sdk", claim_status=None,
                        total_tokens=3000, latency_s=4.0)]
        result = score(records, cases)
        self.assertEqual(result["policies"]["C"]["claim_accuracy"], 0.5)
        lg = result["frameworks"]["langgraph"]["policies"]["C"]
        sdk = result["frameworks"]["agents_sdk"]["policies"]["C"]
        self.assertEqual((lg["claim_accuracy"], lg["avg_tokens"]), (1.0, 1000))
        self.assertEqual((sdk["claim_accuracy"], sdk["avg_latency_s"]), (0.0, 4.0))


if __name__ == "__main__":
    unittest.main(verbosity=2)

# ---------------------------------------------------------------------------
# References
# Numbers follow README.md.
# [13] Python standard library documentation, unittest. https://docs.python.org/3/library/unittest.html
