# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package D tests (owner: Zhou Bofan).

"""Unit tests for shared policies and persistent claim tools.

Run from the repository root with:
    python -m unittest discover -s tests -v
"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mcp_server import claim_tools
from policies import MAX_ROUNDS, next_question


# ---------------------------------------------------------------------------
# Section: Policy tests

class PolicyTests(unittest.TestCase):
    def test_policy_a_never_asks(self):
        self.assertIsNone(next_question("A", [{"color": "white"}, {"color": "black"}], []))

    def test_policy_b_uses_fixed_order_and_two_round_limit(self):
        self.assertEqual(next_question("B", [], []), "color")
        self.assertEqual(next_question("B", [], ["color"]), "location")
        self.assertIsNone(next_question("B", [], ["color", "location"]))
        self.assertEqual(MAX_ROUNDS, 2)

    def test_policy_c_selects_best_candidate_split(self):
        candidates = [
            {"color": "white", "brand": "Apple", "category": "earphones"},
            {"color": "white", "brand": "Sony", "category": "earphones"},
            {"color": "black", "brand": "Bose", "category": "earphones"},
        ]
        # Three distinct brands split this set more strongly than color.
        self.assertEqual(next_question("C", candidates, []), "brand")
        # Once brand is asked, color is the next useful discriminator.
        self.assertEqual(next_question("C", candidates, ["brand"]), "color")

    def test_policy_c_stops_when_candidates_cannot_be_split(self):
        candidates = [{"color": "white", "brand": "Apple"},
                      {"color": "white", "brand": "Apple"}]
        self.assertIsNone(next_question("C", candidates, []))
        self.assertIsNone(next_question("C", candidates[:1], []))

    def test_invalid_policy_is_rejected(self):
        with self.assertRaises(ValueError):
            next_question("D", [], [])


# ---------------------------------------------------------------------------
# Section: Claim tool tests

class ClaimToolTests(unittest.TestCase):
    def setUp(self):
        # Set/restore only the single variable we need. Using patch.dict on the
        # whole os.environ fails on Windows when any unrelated env var exceeds
        # the 32767-character limit (restore re-sets every variable).
        self.temp_dir = tempfile.TemporaryDirectory()
        self._prev_state_dir = os.environ.get("FINDBACK_STATE_DIR")
        os.environ["FINDBACK_STATE_DIR"] = self.temp_dir.name

        def restore():
            if self._prev_state_dir is None:
                os.environ.pop("FINDBACK_STATE_DIR", None)
            else:
                os.environ["FINDBACK_STATE_DIR"] = self._prev_state_dir
            self.temp_dir.cleanup()

        self.addCleanup(restore)

    def test_save_and_load_case_persists_and_is_user_scoped(self):
        saved = claim_tools.save_case(
            "U001",
            {"description": "white earbuds", "known_attributes": {
                "color": "white", "student_id_last4": "0000"},
             "candidate_ids": ["IT001"], "questions_asked": ["color"], "status": "open"},
        )
        self.assertEqual(saved["case_id"], "C0001")
        # A second call reads the JSON file, not a process-only dictionary.
        loaded = claim_tools.load_case("U001")
        self.assertEqual(loaded["case_id"], "C0001")
        self.assertEqual(loaded["case"]["known_attributes"], {"color": "white"})
        self.assertEqual(claim_tools.load_case("U002", "C0001"), {"case_id": None})
        stored = json.loads((Path(self.temp_dir.name) / "cases.json").read_text(encoding="utf-8"))
        self.assertNotIn("student_id_last4", json.dumps(stored))

    def test_load_case_returns_most_recent_open_case(self):
        first = claim_tools.save_case("U001", {"description": "first", "status": "open"})
        second = claim_tools.save_case("U001", {"description": "second", "status": "open"})
        self.assertEqual(claim_tools.load_case("U001")["case_id"], second["case_id"])
        claim_tools.save_case("U001", {"description": "first", "status": "claimed"}, first["case_id"])
        self.assertEqual(claim_tools.load_case("U001")["case_id"], second["case_id"])

    def test_save_case_prevents_other_user_overwriting_case(self):
        saved = claim_tools.save_case("U001", {"description": "case"})
        result = claim_tools.save_case("U002", {"description": "overwrite"}, saved["case_id"])
        self.assertIn("error", result)
        self.assertEqual(claim_tools.load_case("U001", saved["case_id"])["case"]["description"], "case")

    def test_claim_requires_confirmation(self):
        result = claim_tools.submit_claim("REQ-1", "U001", "IT001", {"case_color": "white"}, False)
        self.assertEqual(result["status"], "needs_confirmation")
        self.assertFalse((Path(self.temp_dir.name) / "claims.json").exists())

    def test_claim_with_public_clues_is_submitted_for_staff_review(self):
        result = claim_tools.submit_claim(
            "REQ-7", "U001", "IT001", {"category": "earphones", "color": "white"}, True)
        self.assertEqual(result["status"], "submitted")
        self.assertIsNotNone(result["claim_id"])

    @patch.object(claim_tools, "_strict_verification", return_value=True)
    def test_strict_mode_requires_a_matching_hidden_verification_answer(self, _strict):
        result = claim_tools.submit_claim("REQ-2", "U001", "IT001", {"case_color": "black"}, True)
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(result["reason"], "verification failed")
        self.assertNotIn("case_color", json.dumps(result))
        self.assertNotIn("white", json.dumps(result))

    def test_claim_submission_is_persistent_idempotent_and_private(self):
        submitted = claim_tools.submit_claim(
            "REQ-3", "U001", "IT001", {"case_color": " White "}, True)
        self.assertEqual(submitted["status"], "submitted")
        duplicate = claim_tools.submit_claim(
            "REQ-3", "U001", "IT001", {"case_color": "wrong"}, True)
        self.assertEqual(duplicate, {
            "status": "duplicate", "claim_id": submitted["claim_id"], "reason": None})
        stored_text = (Path(self.temp_dir.name) / "claims.json").read_text(encoding="utf-8")
        self.assertNotIn("case_color", stored_text)
        self.assertNotIn("White", stored_text)
        self.assertNotIn("hidden_details", stored_text)

    def test_request_id_cannot_be_reused_for_another_user_or_item(self):
        first = claim_tools.submit_claim("REQ-4", "U001", "IT001", {"case_color": "white"}, True)
        second = claim_tools.submit_claim("REQ-4", "U002", "IT001", {"case_color": "white"}, True)
        self.assertEqual(first["status"], "submitted")
        self.assertEqual(second["status"], "rejected")
        self.assertIsNone(second["claim_id"])

    def test_claim_rejects_unknown_or_unavailable_item(self):
        unknown = claim_tools.submit_claim("REQ-5", "U001", "IT404", {"x": "y"}, True)
        self.assertEqual(unknown["reason"], "item not found")
        with patch.object(claim_tools, "load_items", return_value=[{
            "item_id": "IT900", "status": "claimed", "hidden_details": {"mark": "x"}
        }]):
            unavailable = claim_tools.submit_claim("REQ-6", "U001", "IT900", {"mark": "x"}, True)
        self.assertEqual(unavailable["reason"], "item is not available")


if __name__ == "__main__":
    unittest.main(verbosity=2)

# ---------------------------------------------------------------------------
# References
# Numbers follow README.md.
# [13] Python standard library documentation, unittest. https://docs.python.org/3/library/unittest.html
