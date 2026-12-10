# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package E (Zhou Bofan, taking over from An Sichen): scripted user that answers from the answer bank.

"""The simulated user. Format of a case: contracts/case_format.md"""

# ---------------------------------------------------------------------------
# Section: Simulated student

UNKNOWN = "I don't remember."


class SimulatedUser:
    def __init__(self, case: dict):
        self.case = case
        self.answer_bank = case.get("answer_bank", {})

    def opening(self) -> str:
        return self.case["opening"]

    def answer(self, attribute: str) -> str:
        """Answer a clarifying question about one attribute."""
        return self.answer_bank.get(attribute, UNKNOWN)

    def confirm(self, item_id: str) -> bool:
        """Confirm a claim only for the item the user actually lost."""
        return item_id == self.case.get("target_item_id")

# ---------------------------------------------------------------------------
# References
# Numbers follow README.md.
# [5] FindBack project proposal, BSAI408-02.
