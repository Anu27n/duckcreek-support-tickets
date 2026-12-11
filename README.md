# Customer support ticket analysis

Part A of the support-ticket assignment. Python 3.11+; no third-party packages
are needed. Evaluation and Neo4j work will be added in Part B.

## Run

From this directory:

```shell
python part_a.py
python -m unittest discover -s tests -v
```

To analyze another JSON list:

```shell
python part_a.py --input path/to/tickets.json
```

The script prints cleaned tickets, a cleaning report, and statistics as JSON.
`results/part_a.json` contains the output for the supplied sample.

## Cleaning decisions

- The known seven ticket fields are copied and normalized. Input data is not
  modified. Strings are trimmed, blank strings become `None`, and statuses
  become lowercase. IDs and product names retain their case.
- A missing key and an explicit JSON `null` both become Python `None`.
- Identical normalized tickets with the same ID are counted once. Conflicting
  records for one ID fail explicitly: there is no update timestamp that would
  let us safely select the latest version.
- Missing ticket ID, product, or status, unsupported statuses, and invalid
  field types fail explicitly instead of silently changing the statistics.
- Missing customer, issue, or creation date is flagged. A missing resolution
  date is flagged for resolved tickets. `null` resolution dates are expected
  for open tickets.
- T4's blank issue becomes `None`. It remains an open InvoicePro ticket because
  its product and status are known. No issue description is invented.
- Resolution time is `(resolved_at - created_at).total_seconds() / 3600`.
  Open tickets do not contribute durations. A zero-hour resolution is valid.
- Missing or invalid timestamps, negative durations, and mixed timezone-aware
  and timezone-naive pairs are reported and excluded from averages, while their
  resolved-ticket counts are retained. `valid_resolution_count` makes the
  denominator explicit. With no valid durations, the average is `null`.
- The sample's timestamps contain no timezone offsets; their differences are
  calculated as provided, without inventing a timezone. Offset-aware pairs
  are supported; mixed aware/naive pairs are not guessed.

## Expected results

Five input rows become four unique tickets. One duplicate T1 is removed and
T4 is flagged for a missing issue.

| Product | Open | Resolved | Valid resolved durations | Average hours |
| --- | ---: | ---: | ---: | ---: |
| CloudSync | 1 | 1 | 1 | 5.0 |
| InvoicePro | 1 | 1 | 1 | 22.0 |

The overall resolved-ticket average is **13.5 hours**. It is calculated from
individual ticket durations, not by averaging product averages, which would
give equal weight to products with different ticket volumes.

## Reading the code

1. `main` reads the JSON file. JSON `null` becomes Python `None` automatically.
2. `clean_tickets` validates and normalizes each row, uses a dictionary keyed by
   ticket ID for deduplication, and returns cleaned records plus an audit report.
3. `summarize_tickets` groups records by product, counts statuses, and accumulates
   valid resolution durations before calculating averages.
4. `analyze_tickets` connects cleaning to aggregation.

Dictionary lookups make the main processing average O(n) time for n input
rows. Sorting the p product names for deterministic output adds O(p log p).
The implementation stores cleaned rows and durations, using O(n) space.

## Verification

The unittest suite covers the supplied results, input immutability, missing
fields, normalization, conflicting duplicates, invalid input, empty/open-only
data, ticket-weighted averages, zero durations, invalid dates, negative
durations, and timezone-offset handling.
