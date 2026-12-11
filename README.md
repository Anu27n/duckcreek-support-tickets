# Customer Support Tickets

Python ticket cleaning and statistics, a documented summary-evaluation rubric,
and a Neo4j customer-ticket-product graph. Prepared by **Anu27n**.

## Results

### Part A: Ticket analysis

Five input rows become four unique tickets. Duplicate T1 is removed. T4's missing
issue is flagged and retained as `null`; its open-ticket count is preserved.

| Product | Open | Resolved | Valid resolved durations | Average hours |
| --- | ---: | ---: | ---: | ---: |
| CloudSync | 1 | 1 | 1 | 5.0 |
| InvoicePro | 1 | 1 | 1 | 22.0 |

Overall resolved-ticket average: **13.5 hours**.

### Part B.1: Summary evaluation

| Ticket | Score / 5 | Main finding |
| --- | ---: | --- |
| T1 | 4.0 | Correct product/access problem; omits the password-reset trigger |
| T2 | 3.0 | Correct central problem; omits product and near-completion context |
| T3 | 4.5 | Closest paraphrase; "items" is less precise than "invoice line items" |

These are human semantic judgments under a fixed rubric, not automatic model
predictions. [The rubric and justifications](docs/evaluation.md) explain every
score. Python validates and totals the saved judgments without an LLM/API call.

### Part B.2: Neo4j graph

`(Customer)-[:RAISED]->(Ticket)-[:ABOUT]->(Product)`

The sample creates **3 customers, 4 tickets, 2 products, and 8 relationships**.
The required query returns **Asha Rao**, with **CloudSync** and **InvoicePro**.
[Graph diagram, assumptions, and import behaviour](docs/graph.md).

```cypher
MATCH (c:Customer)-[:RAISED]->(:Ticket)-[:ABOUT]->(p:Product)
WITH c, count(DISTINCT p) AS product_count,
     collect(DISTINCT p.name) AS products
WHERE product_count > 1
RETURN c.name AS customer,
       product_count AS distinct_product_count,
       products
ORDER BY customer
```

## Quick start: Python only

Python **3.11+** is required. Parts A and B.1 use only the standard library.
From the repository root:

```shell
python part_a.py
python part_b_evaluation.py
python generate_reports.py
python -m unittest discover -s tests -v
```

The first two commands print results; the third reproduces `results/part_a.json`
and `results/summary_evaluation.json`. Unit tests work without Neo4j; five
integration tests are explicitly skipped unless enabled. Another input can be
analyzed with `python part_a.py --input path/to/tickets.json`.

## Run the real Neo4j graph

Requires Docker with Compose and the driver in `requirements.txt`. Compose pins
the Neo4j image digest and exposes Browser/Bolt only on localhost, ports
**17474** and **17687**.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:NEO4J_PASSWORD = 'choose-a-local-password'
docker compose -p duckcreek-assignment up -d --wait
.\.venv\Scripts\python.exe part_b_graph.py
.\.venv\Scripts\python.exe generate_reports.py --with-graph
```

### macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export NEO4J_PASSWORD='choose-a-local-password'
docker compose -p duckcreek-assignment up -d --wait
.venv/bin/python part_b_graph.py
.venv/bin/python generate_reports.py --with-graph
```

Choose a local development password of at least eight characters. Use the same
password for the container and driver. No real credentials are committed.
Optional variables: `NEO4J_URI` defaults to `bolt://localhost:17687`;
`NEO4J_DATABASE` defaults to `neo4j`.

Open [Neo4j Browser](http://localhost:17474), connect to
`bolt://localhost:17687`, log in as `neo4j`, and paste the required query.
To display the graph:

```cypher
MATCH path = (:Customer)-[:RAISED]->(:Ticket)-[:ABOUT]->(:Product)
RETURN path
```

Identical imports are idempotent. Conflicting existing ticket records are
rejected; use a dedicated, initially empty assignment database. Python does not
delete existing graph data. Dates are stored as ISO text; Part A owns duration
validation. When finished: `docker compose -p duckcreek-assignment stop`.

## Run all tests, including Neo4j

Integration tests require a **fresh disposable database** and refuse a nonempty
one. They add edge-case records. Stop the demo project first to free its ports.
With the driver installed and `NEO4J_PASSWORD` set, use PowerShell:

```powershell
docker compose -p duckcreek-assignment stop
docker compose -p duckcreek-assignment-tests up -d --wait
$env:RUN_NEO4J_TESTS = '1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Remove-Item Env:RUN_NEO4J_TESTS
docker compose -p duckcreek-assignment-tests down --volumes
```

The last command removes only the disposable test project's containers/volumes.
For another test run, create a fresh test project with the same commands.
On macOS/Linux, use `export RUN_NEO4J_TESTS=1`, `.venv/bin/python`, and
`unset RUN_NEO4J_TESTS` for the corresponding steps.

Verified with Python 3.12 and Neo4j 5.26 Community: **20 tests passed**, including
five live database tests. Tests cover sample results, missing fields, conflicting
IDs, invalid/negative durations, timezone offsets, empty/open-only data,
ticket-weighted averages, rubric scoring, idempotent graph imports, distinct
products, missing customers, and atomic conflict rejection.

## Cleaning and calculation decisions

- Copy and normalize the known seven fields without modifying input. Trim text,
  lowercase statuses, and convert blank/missing/null values to `None`. Preserve
  case in IDs and product names.
- Remove identical normalized records sharing an ID. Conflicting records fail:
  no update timestamp establishes which version is current.
- Missing ticket ID/product/status, unsupported statuses, and invalid field
  types fail explicitly instead of silently changing statistics.
- Flag missing customer, issue, or creation date. Flag missing resolution dates
  for resolved tickets. Open tickets normally have no resolution date.
- Retain T4 for counting because its product/status are known. Do not invent an
  issue description.
- Calculate `(resolved_at - created_at).total_seconds() / 3600` only for resolved
  tickets. Zero hours is valid. Open tickets do not contribute zero durations.
- Report missing/invalid dates, negative durations, and mixed aware/naive
  timestamp pairs. Exclude those durations while retaining resolved counts;
  `valid_resolution_count` makes the denominator explicit.
- Return `null` for averages without valid durations. Use sample naive times as
  provided without inventing a timezone; offset-aware pairs are supported.
- Overall averages use individual ticket durations. Averaging product means
  would incorrectly weight products equally when ticket volumes differ.

Main processing is average **O(n)** time, plus **O(p log p)** to sort p product
names for stable output, with **O(n)** space for records and durations.

## Files

| File | Purpose |
| --- | --- |
| `data/tickets.json` | Raw sample, including duplicate and missing issue |
| `data/summary_reviews.json` | References, summaries, human credits, and reasons |
| `part_a.py` | Cleaning and statistics |
| `part_b_evaluation.py` | Rubric validation and score aggregation |
| `part_b_graph.py` | Neo4j import and customer query |
| `generate_reports.py` | Reproduce committed results |
| `graph/` | Constraints, parameterized import, required DISTINCT query |
| `docs/evaluation.md` | Full rubric and score justifications |
| `docs/graph.md` | Graph model, diagram, assumptions, and official references |
| `results/` | Generated Part A, evaluation, and live graph outputs |
| `tests/` | Unit tests and opt-in Neo4j tests |
| `compose.yaml` | Pinned local Neo4j service |

The graph uses names to identify customers within this sample. Production
systems should use stable customer IDs; see `docs/graph.md` for scope.
