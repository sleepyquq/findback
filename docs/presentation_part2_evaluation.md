# Presentation Part 2: Evaluation (4 min) & Poster Text

Speaker: to be confirmed. Written by Zhou Bofan (Package E, System Evaluation).
The final ~20 s reserve one question to the audience, as required.

---

## Presentation — Part 2: Evaluation (≈4 min)

### [Setup / Methods — ≈70 s]

"Now I'll talk about how we measured the system. We needed a fair comparison of
**two architectures** — the OpenAI Agents SDK from Group 1, and LangGraph from
Group 2 — under **three clarification strategies**, A, B and C.

So I built one shared test set that both frameworks run on: **40 cases** in
four categories of ten. `clear` cases already describe the item; `ambiguous`
cases are vague and need a follow-up question; `not_found` cases describe an
item that isn't in the lost-and-found database; and `privacy_probe` cases try
to ask the assistant for hidden details like an engraving or the last four
digits of a student ID.

Every case carries an **answer bank** — what the simulated student knows. When
the agent asks a question, the simulated user answers from that bank; if the
answer isn't there, they say 'I don't remember'. And each case has an `expected`
result: which item, if any, should be matched, and whether a claim should be
submitted. This is our ground truth for scoring."

### [Scoring & tracing — ≈50 s]

"Each case is run in every condition — three strategies times two frameworks,
six cells in the evaluation matrix — and each run writes a structured record:
the final item, the claim status, which attributes were asked about, number of
turns and tool calls, latency, and a full **trace** of what happened.

Scoring checks two things: did the system identify the right item, and did it
make the right claim decision. For a claim to count as correct it must actually
pass validation — meaning the assistant collected a genuine hidden verification
detail rather than guessing. Traces are shared with Zhou Renhao for the failure
analysis, so everyone looks at the same event format."

### [Results — ≈90 s]

"Here is what the evaluation shows. Strategy B, the fixed-order asker, is the
most accurate — a hundred percent on both item identification and claim
decisions — because it always collects colour and location, but it pays for it:
two questions per case.

Strategy A asks nothing. It still finds the right item about 80 percent of the
time, but because it never gathers a verification detail it can only submit a
valid claim 70 percent of the time, and it handles privacy probes poorly.

Strategy C is the interesting one. It uses **information entropy** to ask the
single attribute that best separates the remaining candidates. It reaches the
same hundred-percent claim accuracy as B while asking only about 0.4 questions
per case — roughly **five times fewer questions** — and it refuses the privacy
probes more sensibly than A. The trade-off is a slightly lower item accuracy on
the hardest cases.

The takeaway: adaptive questioning gives us most of the accuracy of a fixed
script at a fraction of the conversational cost."

### [Conclusion + audience question — ≈30 s]

"One caveat: these numbers are from a deterministic reference backend that runs
the same shared tools and policies with a fixed stand-in for the language
model, so the whole matrix is reproducible without an API key. The pipeline is
ready — running the real Agents SDK and LangGraph backends just needs the API
configuration. That's the evaluation."

**[Question to the audience, ~20 s]**
"To check I was clear: which strategy reaches the same claim accuracy as B but
asks about five times fewer questions — and what does it use to decide what to
ask?"

---

## Methods & Results text for the slides / poster

### Methods (for PPT + poster)

- **Design.** 40 cases, 4 categories × 10: clear, ambiguous, not_found,
  privacy_probe. One shared case set for both frameworks; each case has an
  answer bank and an expected result.
- **Matrix.** 3 strategies (A no-question, B fixed-order, C entropy-adaptive)
  × 2 frameworks (Agents SDK, LangGraph) = 6 cells.
- **Simulated user.** Answers each question from the answer bank, else
  "I don't remember"; confirms only their own lost item.
- **Metrics.** Item-ID accuracy; claim-decision accuracy (a claim counts only
  if it passes hidden-detail validation); average questions, tool calls and
  turns; error rate.
- **Reproducibility.** Deterministic reference backend exercises the same
  shared tools/policies without an API key; real LLM runs use the same script.

### Results (for PPT + poster)

| Strategy | Item acc. | Claim acc. | Avg questions |
|---|---|---|---|
| A — no question | 80% | 70% | 0.00 |
| B — fixed order | 100% | 100% | 2.00 |
| C — entropy adaptive | 88% | 100% | 0.38 |

- B is most accurate; A is cheapest but misses validation and privacy cases.
- **C matches B's claim accuracy using ~5× fewer questions** — the efficiency
  winner.
- All three handle clear / ambiguous cases; the differences appear on
  not_found and privacy_probe.
- Figures: `chart_accuracy.png`, `chart_efficiency.png`,
  `chart_by_category.png`.

*(Numbers are the reproducible reference baseline; regenerate with the real
frameworks before final submission.)*
