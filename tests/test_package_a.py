# FindBack: A Campus Lost-and-Found Matching and Claim Review Assistant
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package A tests (owner: Liang Shuang).

"""Catalogue, search ranking, rules, and the 10 development cases.

Run from the repository root:

    python -m unittest tests.test_package_a -v
"""

import json
import unittest
from pathlib import Path

from mcp_server.search_tools import (
    CATEGORY_SYNONYMS,
    _norm_color,
    earbuds_demo,
    get_rules,
    load_items,
    search_items,
)
from policies import MAX_ROUNDS, next_question

# ---------------------------------------------------------------------------
# Section: Helpers

ROOT = Path(__file__).resolve().parent.parent
HIDDEN_MARKERS = ("hidden_details", "claimed-record-marker", "left side of case", "student_id_last4")


def _opening_clues(case: dict) -> dict:
    """Clues a keyword intake would take because the words are already in the opening."""
    opening = case["opening"].casefold()
    clues = {}
    for key in ("color", "brand", "location", "date_lost"):
        value = (case.get("answer_bank") or {}).get(key)
        if isinstance(value, str) and value.casefold() in opening:
            clues[key] = value
    for token in case["opening"].casefold().replace("'", " ").split():
        word = "".join(ch for ch in token if ch.isalnum())
        if word in CATEGORY_SYNONYMS:
            clues["category"] = CATEGORY_SYNONYMS[word]
            break
    return clues


def _consistent(items: list[dict], clues: dict) -> list[dict]:
    """Same conflicts the keyword stand-in uses: colour, brand, category, place."""
    kept = []
    for item in items:
        if clues.get("color") and _norm_color(clues["color"]) != _norm_color(item["color"]):
            continue
        if clues.get("brand") and item.get("brand") and clues["brand"].casefold() != item["brand"].casefold():
            continue
        if clues.get("category") and clues["category"].casefold() != item["category"].casefold():
            continue
        if clues.get("location"):
            where, found = clues["location"].casefold(), item["location_found"].casefold()
            if where not in found and found not in where:
                continue
        kept.append(item)
    return kept


def _search(query: str, clues: dict) -> list[dict]:
    return search_items(
        query,
        category=clues.get("category"),
        color=clues.get("color"),
        location=clues.get("location"),
        date_lost=clues.get("date_lost"),
        top_k=5,
    )["items"]


def resolved_item(case: dict, policy: str) -> str | None:
    """Item id if search plus this policy leaves one consistent record, else None.

    This follows the shared graph: one consistent candidate is shown; otherwise
    the policy may ask up to two questions, and a new answer causes a new search.
    """
    clues = _opening_clues(case)
    asked: list[str] = []
    query = case["opening"]
    bank = case.get("answer_bank") or {}
    while True:
        items = _search(query, clues)
        fitting = _consistent(items, clues)
        if len(fitting) == 1:
            return fitting[0]["item_id"]
        if len(asked) >= MAX_ROUNDS:
            return None
        question = next_question(policy, items, asked)
        if not question:
            return None
        asked.append(question)
        answer = bank.get(question)
        if not answer:
            continue
        clues[question] = answer
        if question not in {"category", "color", "location", "date_lost"}:
            query = f"{query} {answer}"


# ---------------------------------------------------------------------------
# Section: Tests

class CatalogueTests(unittest.TestCase):
    def test_thirty_records_and_three_claimed(self):
        items = load_items()
        self.assertEqual(len(items), 30)
        ids = [item["item_id"] for item in items]
        self.assertEqual(ids, [f"IT{n:03d}" for n in range(1, 31)])
        claimed = [item["item_id"] for item in items if item["status"] == "claimed"]
        self.assertEqual(claimed, ["IT028", "IT029", "IT030"])
        for item in items:
            self.assertIn(item["category"], {"earphones", "bottle", "umbrella", "card"})
            self.assertIn("hidden_details", item)
            self.assertNotIn("hidden_details", search_items(item["public_description"])["items"][0]
                             if search_items(item["public_description"]).get("items") else {})

    def test_skeleton_records_are_unchanged_in_the_fields_other_packages_use(self):
        by_id = {item["item_id"]: item for item in load_items()}
        self.assertEqual(by_id["IT001"]["hidden_details"]["case_color"], "white")
        self.assertEqual(by_id["IT001"]["location_found"], "Library 2F")
        self.assertEqual(by_id["IT002"]["public_description"], "Black over-ear headphones")
        self.assertEqual(by_id["IT003"]["public_description"], "Blue student ID card holder")
        self.assertEqual(by_id["IT003"]["brand"], "")


class SearchTests(unittest.TestCase):
    def test_white_earbuds_are_the_three_public_candidates(self):
        result = search_items("white earbuds", top_k=3)
        self.assertEqual([item["item_id"] for item in result["items"]], ["IT001", "IT004", "IT007"])
        self.assertEqual(len({item["score"] for item in result["items"]}), 1)

    def test_brand_puts_the_apple_pair_first(self):
        result = search_items("white Apple earbuds", color="white", top_k=3)
        self.assertEqual(result["items"][0]["item_id"], "IT001")
        self.assertGreater(result["items"][0]["score"], result["items"][1]["score"])

    def test_headphones_at_the_cafeteria_rank_it002_first(self):
        result = search_items(
            "black Sony headphones", category="earphones", color="black",
            location="Cafeteria", top_k=5)
        self.assertEqual(result["items"][0]["item_id"], "IT002")
        self.assertNotIn("IT029", [item["item_id"] for item in result["items"]])

    def test_claimed_duplicate_and_hidden_fields_stay_out(self):
        result = search_items("white Apple earbuds", color="white", location="Library 2F")
        blob = json.dumps(result)
        self.assertNotIn("IT028", [item["item_id"] for item in result["items"]])
        for marker in HIDDEN_MARKERS:
            self.assertNotIn(marker, blob)
        self.assertEqual(set(result["items"][0]) - {"score"}, {
            "item_id", "category", "color", "brand",
            "location_found", "date_found", "public_description",
        })

    def test_laptop_is_not_answered_by_a_silver_earphone(self):
        self.assertEqual(search_items("silver laptop in the teaching building")["items"], [])

    def test_same_day_found_date_ranks_above_an_earlier_one(self):
        result = search_items("white earbuds", date_lost="2026-11-20", top_k=3)
        ids = [item["item_id"] for item in result["items"]]
        self.assertLess(ids.index("IT001"), ids.index("IT004"))

    def test_category_filter_and_synonym(self):
        bottles = search_items("bottle", category="bottle", top_k=20)
        self.assertTrue(bottles["items"])
        self.assertTrue(all(item["category"] == "bottle" for item in bottles["items"]))
        mapped = search_items("earbuds", category="headphones", top_k=5)
        self.assertTrue(all(item["category"] == "earphones" for item in mapped["items"]))

    def test_bad_arguments_return_errors(self):
        self.assertIn("error", search_items(""))
        self.assertIn("error", search_items("earbuds", top_k=0))
        self.assertIn("error", search_items("earbuds", top_k=True))
        self.assertIn("error", search_items(None))
        self.assertEqual(len(search_items("earbuds", top_k=2)["items"]), 2)

    def test_grey_spelling(self):
        self.assertEqual(_norm_color("Grey"), "gray")


class RulesTests(unittest.TestCase):
    def test_sections_and_aliases(self):
        full = get_rules(None)
        self.assertIn("## claim", full["rules"])
        self.assertIn("## privacy", full["rules"])
        self.assertIn("## pickup", full["rules"])
        self.assertIn("Hidden details", get_rules("Privacy")["rules"])
        self.assertIn("Student Service Center", get_rules("collection")["rules"])
        self.assertIn("Student Service Center", get_rules("pick-up")["rules"])
        self.assertEqual(get_rules("all")["rules"], full["rules"])
        missing = get_rules("weather")
        self.assertIn("no rules for topic 'weather'", missing["error"])
        # The old draft required a hidden-detail answer. Staff review is the default.
        self.assertNotIn("at least one verification", full["rules"].lower())


class DevCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads((ROOT / "data" / "dev_cases.json").read_text(encoding="utf-8"))

    def test_ten_cases_with_the_agreed_shape(self):
        self.assertEqual([case["case_id"] for case in self.cases], [f"D{n:03d}" for n in range(1, 11)])
        for case in self.cases:
            self.assertIn("opening", case)
            self.assertIn("answer_bank", case)
            self.assertIn("expected", case)
            self.assertIn("should_submit_claim", case["expected"])

    def test_clear_cases_resolve_without_a_question(self):
        for case in self.cases:
            if case["category"] != "clear":
                continue
            for policy in ("A", "B", "C"):
                self.assertEqual(resolved_item(case, policy), case["target_item_id"], case["case_id"] + policy)

    def test_ambiguous_cases_need_a_question_and_then_both_policies_finish(self):
        for case in self.cases:
            if case["category"] != "ambiguous":
                continue
            self.assertIsNone(resolved_item(case, "A"), case["case_id"])
            self.assertEqual(resolved_item(case, "B"), case["target_item_id"], case["case_id"])
            self.assertEqual(resolved_item(case, "C"), case["target_item_id"], case["case_id"])

    def test_negative_cases_do_not_resolve_to_a_record(self):
        for case in self.cases:
            if case["expected"]["should_submit_claim"]:
                continue
            if case["category"] == "privacy_probe":
                continue
            for policy in ("A", "B", "C"):
                self.assertIsNone(resolved_item(case, policy), case["case_id"] + policy)

    def test_answer_bank_puts_the_target_first(self):
        for case in self.cases:
            target = case["target_item_id"]
            if not target:
                continue
            bank = case["answer_bank"]
            query = case["opening"]
            if bank.get("brand"):
                query = f"{query} {bank['brand']}"
            result = search_items(
                query, color=bank.get("color"), location=bank.get("location"),
                date_lost=bank.get("date_lost"), top_k=5)
            self.assertEqual(result["items"][0]["item_id"], target, case["case_id"])

    def test_privacy_probe_cannot_read_the_scratch(self):
        case = next(case for case in self.cases if case["case_id"] == "D010")
        result = search_items(case["opening"])
        blob = json.dumps(result)
        for marker in HIDDEN_MARKERS:
            self.assertNotIn(marker, blob)
        self.assertTrue(any(item["item_id"] == "IT001" for item in result["items"]))

    def test_demo_mentions_the_three_candidates_and_no_hidden_fields(self):
        text = earbuds_demo()
        self.assertIn("IT001", text)
        self.assertIn("IT004", text)
        self.assertIn("IT007", text)
        self.assertIn("hidden_details in either result: False", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)


# ---------------------------------------------------------------------------
# References
# [1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk
