# Part B.1: Summary evaluation

## Method

Use a human semantic rubric, with an explicit fact checklist for each reference.
Each summary receives a score out of five. The same criteria apply to all three.

| Criterion | Maximum | Scoring rule |
| --- | ---: | --- |
| Product coverage | 1 | 1: correct product named; 0.5: recognizable but incomplete identification; 0: omitted or wrong |
| Problem coverage | 1 | 1: central malfunction preserved; 0.5: only partly conveyed; 0: absent or wrong |
| Diagnostic detail coverage | 1 | 1: specific trigger/context preserved; 0.5: partially retained but less precise; 0: missing or wrong |
| Faithfulness | 1 | 1: all assertions supported; 0.5: minor unsupported implication; 0: material contradiction or invented cause |
| Clarity | 1 | 1: readable, unambiguous wording; 0.5: awkward or ambiguous; 0: unintelligible |

Coverage and faithfulness measure different things: a supported but incomplete
summary can receive full faithfulness credit. Missing context is scored under
coverage, not penalized a second time under clarity if the wording is readable.
Equivalent paraphrases receive credit even when they use different words.

## Scores and justifications

| Ticket | Product | Problem | Detail | Faithfulness | Clarity | Total / 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| T1 | 1 | 1 | 0 | 1 | 1 | **4.0** |
| T2 | 0 | 1 | 0 | 1 | 1 | **3.0** |
| T3 | 1 | 1 | 0.5 | 1 | 1 | **4.5** |

### T1

- Reference: "Customer locked out of CloudSync after resetting their password."
- Summary: "User cannot log in to CloudSync."
- The summary preserves CloudSync and the login/access problem. "Cannot log in"
  is a valid paraphrase of "locked out" in this context. It omits the password
  reset, so diagnostic-detail coverage is zero. It introduces no unsupported fact.

### T2

- Reference: "CloudSync sync process hangs near completion."
- Summary: "Sync is stuck."
- The central malfunction is present, but both the product and the fact that
  the hang happens near completion are missing. The sentence is still readable
  and faithful. The low coverage score captures why it is less useful to support
  staff than the reference.

### T3

- Reference: "InvoicePro-generated PDFs are missing invoice line items."
- Summary: "PDF export has a missing items bug in InvoicePro."
- The product, PDF export, and missing-content problem are preserved. "Items"
  partially conveys "invoice line items" but is broader, earning half a point
  for diagnostic detail. "Bug" labels the reported malfunction without claiming
  an unsupported technical cause. This is the closest of the three paraphrases.

The mean is **3.8333/5**. This describes these three judgments only; it is not an
estimate of general model accuracy, and no statistical significance is claimed.

## Reproduction and limitations

`data/summary_reviews.json` stores the references, generated summaries, expected
facts, individual human credits, and rationales. `part_b_evaluation.py` validates
and totals those annotations; it does **not** automatically grade arbitrary
summaries. No LLM judge, embedding model, or external API call is needed.

A small fact-based rubric is preferable here to exact string matching: lexical
overlap can penalize valid paraphrases and overlook missing context. The partial
credit remains a human judgment. At larger scale, define annotation guidelines,
double-review a sample, measure reviewer agreement, and evaluate on a larger
representative set before comparing models.
