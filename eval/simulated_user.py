# FindBack
# Team: LS, SJ, ZR, AS, ZB
# Package E (owner: AS): scripted user that answers from the answer bank.

"""The simulated user. Format of a case: contracts/case_format.md"""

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
