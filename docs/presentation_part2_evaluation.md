# Presentation Part 2: Evaluation (4 min) & Poster Text

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

Speaker: An Sichen. Written by Zhou Bofan (Package E, System Evaluation).
The numbers below are the final DeepSeek runs in `eval/report/`. The script
read in the talk is the speaker notes of slides 13-15 in
`FindBack_Final_Presentation.pptx`; the audience question is on slide 7.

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

Scoring checks the claim decision: a claim should be submitted when the
student's item is in the catalogue, and the case saved when it is not. We also
check every submitted claim: none was for a wrong item. Traces are shared with
Zhou Renhao for the failure analysis, so everyone looks at the same event
format."

### [Results — ≈90 s]

"All 240 runs use DeepSeek `deepseek-flash` at temperature 0. Policy A, with no
question, makes 75 percent correct claim decisions. Policy B, the fixed order,
makes 85 to 88 percent and asks about 1.4 questions per case. Policy C, the
best split, makes 95 percent in both frameworks with about 0.8 questions.

Every miss is an ambiguous case. On the ten ambiguous cases A gets none right,
B four or five, and C eight. Clear, not-found and privacy-probe cases are
correct under every policy. Most failures are 'found, not claimed': the right
item was there, but more than one item still fit after two questions, so the
case was saved instead of guessed."

### [Closing — ≈20 s]

"No claim was submitted for a wrong item, and no hidden detail was shown. Zhou
Bofan now compares the two frameworks."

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
- **Metrics.** Claim-decision accuracy; item accuracy; average questions,
  tool calls, tokens and seconds per conversation; error rate.
- **Runs.** DeepSeek `deepseek-flash`, temperature 0, one run per case and
  condition (240 runs, 0 errors). A deterministic reference backend runs the
  same matrix without an API key (`eval/report/reference/`).

### Results (for PPT + poster)

| Framework | Policy | Claim correct | Questions | Tokens | Seconds |
|---|---|---|---|---|---|
| Agents SDK | A | 75% | 0.0 | 5,767 | 6.6 |
| Agents SDK | B | 88% | 1.4 | 7,993 | 7.4 |
| Agents SDK | C | 95% | 0.7 | 8,526 | 7.8 |
| LangGraph | A | 75% | 0.0 | 1,802 | 5.7 |
| LangGraph | B | 85% | 1.4 | 2,443 | 5.7 |
| LangGraph | C | 95% | 0.9 | 2,545 | 5.5 |

- C is the most accurate and asks fewer questions than B.
- Every miss is an ambiguous case; the other three categories are 100%.
- The two frameworks reach the same decision in 119 of 120 paired runs; the
  Agents SDK uses about 3.3 times the tokens.
- Figures: `eval/report/chart_accuracy.png`, `chart_efficiency.png`,
  `chart_by_category.png`, `chart_frameworks.png`.
