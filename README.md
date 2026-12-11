# Customer Support Tickets

Assignment solution by **Anu27n**. Python 3.11+ for Part A; Neo4j 5.x for the graph.

| File | Purpose |
| --- | --- |
| `tickets.json` | Original sample, including the duplicate and missing issue |
| `part_a.py` | Data cleaning, status counts, and resolution times |
| `test_part_a.py` | Tests for the sample and important edge cases |
| `graph.cypher` | Graph constraints, sample import, and required query |
| `README.md` | Assumptions, results, evaluation rubric, and instructions |
| `results/` | Saved analysis, summary scores, Neo4j query result, and graph image |

Saved outputs: [ticket analysis](results/ticket_analysis.json),
[summary scores and reasons](results/summary_scores.json),
[Neo4j query result](results/graph_query.json), and [graph image](results/graph.png).

## Part A: Cleaning and statistics

No Python packages need to be installed:

```shell
python part_a.py
python part_a.py --output results/ticket_analysis.json
python -m unittest test_part_a -v
```

The script prints cleaned tickets, a cleaning report, and statistics as JSON.
For another input: `python part_a.py --input path/to/tickets.json`.

### Decisions

- Trim strings, lowercase statuses, and normalize blank/missing values to `None`.
  Preserve case in IDs and product names. Do not modify the input.
- Remove identical records sharing a ticket ID. Conflicting duplicate IDs raise
  an error because no update timestamp identifies the latest version.
- Missing ID/product/status, unsupported statuses, and invalid field types raise
  errors. Missing optional information is flagged rather than invented.
- Retain T4: its missing issue does not prevent counting its product and status.
- For resolved tickets, calculate `(resolved_at - created_at).total_seconds() / 3600`.
  Open tickets do not contribute a zero duration. Zero-hour resolutions are valid.
- Invalid/missing dates, negative durations, and mixed aware/naive timestamps
  are reported and excluded from averages; resolved counts are retained.
  `valid_resolution_count` exposes the average's denominator.
- With no valid durations, return `null`. Use the sample's timezone-naive dates
  as provided without guessing a timezone; offset-aware pairs are supported.

### Results

Five rows become **four unique tickets**. One duplicate T1 is removed; T4 is
flagged for a missing issue.

| Product | Open | Resolved | Average resolution hours |
| --- | ---: | ---: | ---: |
| CloudSync | 1 | 1 | 5.0 |
| InvoicePro | 1 | 1 | 22.0 |

**Overall average: 13.5 hours**, calculated from individual valid resolved
tickets, not from product averages. Main processing is average O(n), with
O(p log p) for sorting p product names and O(n) space.

## Part B.1: Summary evaluation

Use a human semantic rubric out of **5**, applied consistently to all summaries:

| Criterion | Maximum | Meaning |
| --- | ---: | --- |
| Product | 1 | Correct product identified |
| Problem | 1 | Central malfunction preserved |
| Diagnostic detail | 1 | Specific trigger or context retained |
| Faithfulness | 1 | Assertions supported by the reference |
| Clarity | 1 | Readable, understandable wording |

For each criterion, award **1** for full satisfaction, **0.5** for partial
satisfaction, and **0** for absence/failure. Omissions reduce coverage; they do
not automatically make the remaining statements unfaithful. Readable but
incomplete wording is not penalized again under clarity.

| Ticket | Product | Problem | Detail | Faithfulness | Clarity | Total / 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| T1 | 1 | 1 | 0 | 1 | 1 | **4.0** |
| T2 | 0 | 1 | 0 | 1 | 1 | **3.0** |
| T3 | 1 | 1 | 0.5 | 1 | 1 | **4.5** |

**T1**

- Reference: "Customer locked out of CloudSync after resetting their password."
- LLM: "User cannot log in to CloudSync."
- Correctly preserves the product and access problem. "Cannot log in" is a
  valid paraphrase of "locked out," but the password-reset trigger is omitted.
  There is no unsupported claim, and the wording is clear.

**T2**

- Reference: "CloudSync sync process hangs near completion."
- LLM: "Sync is stuck."
- Preserves the central failure, but omits CloudSync and the near-completion
  context. The statement is faithful and readable, though less useful for triage.

**T3**

- Reference: "InvoicePro-generated PDFs are missing invoice line items."
- LLM: "PDF export has a missing items bug in InvoicePro."
- Preserves the product, PDF export, and missing-content problem. Generic "items"
  partially retains "invoice line items," earning half credit for detail.
  "Bug" describes the malfunction without inventing a technical cause.

T3 is the closest paraphrase. These are manual judgments on three examples, not
a general model-accuracy estimate. A semantic rubric accepts valid paraphrases
that exact word matching could penalize. No LLM/API call is required.

## Part B.2: Neo4j graph

Model: `(Customer)-[:RAISED]->(Ticket)-[:ABOUT]->(Product)`.

![Customer, ticket, and product graph](results/graph.png)

The diagram is rendered from the sample's actual Neo4j nodes and relationships.
The highlighted paths show Asha Rao's tickets about two distinct products.
The database query output is saved in [`results/graph_query.json`](results/graph_query.json).
Customer/product names and ticket IDs have uniqueness constraints. Names are
assumed to identify customers within this sample; production data should use
stable customer IDs. Dates remain ISO text; optional null properties are absent
in Neo4j. T4 retains its relationships despite its missing issue.

Use a dedicated, initially empty Neo4j 5.x database. Run the statements in
`graph.cypher` in order using Neo4j Browser, or use Cypher Shell (it prompts for
your password):

```shell
cypher-shell -u neo4j -f graph.cypher
```

The file contains the four cleaned sample records and uses `MERGE`, making
repeated imports of this same sample idempotent. It is a sample graph script,
not a general-purpose synchronization pipeline for changing customer/product
assignments.

The required query is:

```cypher
MATCH (c:Customer)-[:RAISED]->(:Ticket)-[:ABOUT]->(p:Product)
WITH c, count(DISTINCT p) AS product_count,
     collect(DISTINCT p.name) AS products
WHERE product_count > 1
RETURN c.name AS customer, product_count, products
ORDER BY customer;
```

Expected result: **Asha Rao**, **2** products: **CloudSync** and **InvoicePro**.
Product-list order may vary. `DISTINCT` ensures several tickets about one product
do not incorrectly qualify a customer.

To visualize the graph in Neo4j Browser:

```cypher
MATCH path = (:Customer)-[:RAISED]->(:Ticket)-[:ABOUT]->(:Product)
RETURN path;
```

## Verification

All **11 Python tests pass**. They cover sample results, missing fields, input
immutability, conflicting duplicates, empty/open-only input, weighted averages,
invalid dates, zero/negative durations, and timezone handling.

`graph.cypher` was executed against Neo4j 5.26 Community. The sample creates
**3 customers, 4 tickets, 2 products, and 8 relationships**; repeated imports
preserve those counts. The required query returns Asha Rao. Adding another
CloudSync ticket for Liam does not make him a multi-product customer.
