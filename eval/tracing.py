# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package E (Zhou Bofan, taking over from An Sichen): shared trace recorder. Format: contracts/run_output.md

"""Both implementations record their steps with this class, so traces look the same."""

import time


# ---------------------------------------------------------------------------
# Section: Trace recorder

class Trace:
    def __init__(self):
        self.start = time.perf_counter()
        self.events: list[dict] = []

    def _add(self, type_: str, **fields) -> None:
        t = round(time.perf_counter() - self.start, 3)
        self.events.append({"t": t, "type": type_, **fields})

    def user(self, content: str) -> None:
        self._add("user", content=content)

    def agent(self, content: str) -> None:
        self._add("agent", content=content)

    def question(self, attribute: str, content: str) -> None:
        self._add("question", attribute=attribute, content=content)

    def tool_call(self, name: str, args: dict) -> None:
        self._add("tool_call", name=name, args=args)

    def tool_result(self, name: str, result: dict) -> None:
        self._add("tool_result", name=name, result=result)

    def elapsed(self) -> float:
        return round(time.perf_counter() - self.start, 3)

# ---------------------------------------------------------------------------
# References
# Numbers follow README.md.
# [13] Python standard library documentation. https://docs.python.org/3/library/
