"""Part A: clean ticket records and calculate counts and resolution times.

Run: python part_a.py
Optional input: python part_a.py --input path/to/tickets.json
"""

import argparse
import json
from datetime import datetime
from pathlib import Path


FIELDS = (
    "ticket_id", "customer", "product", "issue", "status",
    "created_at", "resolved_at",
)


def clean_tickets(tickets):
    """Normalize fields, remove identical duplicates, and flag missing values.

    Missing IDs/products/statuses and conflicting duplicate IDs fail explicitly:
    they cannot be resolved safely from the supplied fields.
    """
    if not isinstance(tickets, list):
        raise ValueError("Input must be a list of ticket objects")

    unique = {}
    duplicates_removed = 0
    missing_fields = []

    for position, raw in enumerate(tickets, start=1):
        if not isinstance(raw, dict):
            raise ValueError(f"Row {position} must be a ticket object")

        ticket = {}
        for field in FIELDS:
            value = raw.get(field)
            if value is not None and not isinstance(value, str):
                raise ValueError(f"Row {position}: {field} must be text or null")
            ticket[field] = (value.strip() or None) if value is not None else None

        for field in ("ticket_id", "product", "status"):
            if ticket[field] is None:
                raise ValueError(f"Row {position}: missing required field {field}")

        ticket["status"] = ticket["status"].lower()
        if ticket["status"] not in {"open", "resolved"}:
            raise ValueError(f"Row {position}: unsupported status {ticket['status']!r}")

        ticket_id = ticket["ticket_id"]
        if ticket_id in unique:
            if unique[ticket_id] != ticket:
                raise ValueError(f"Conflicting records for ticket_id {ticket_id}")
            duplicates_removed += 1
            continue

        unique[ticket_id] = ticket
        expected_fields = ["customer", "issue", "created_at"]
        if ticket["status"] == "resolved":
            expected_fields.append("resolved_at")
        for field in expected_fields:
            if ticket[field] is None:
                missing_fields.append({"ticket_id": ticket_id, "field": field})

    return list(unique.values()), {
        "input_rows": len(tickets),
        "unique_tickets": len(unique),
        "duplicates_removed": duplicates_removed,
        "missing_fields": missing_fields,
    }


def summarize_tickets(tickets):
    """Count cleaned tickets; average only valid resolved-ticket durations.

    Invalid/missing resolution dates keep their resolved count, but contribute
    no duration. Return a separate error list to make that exclusion visible.
    """
    by_product = {}
    resolution_errors = []
    all_hours = []

    for ticket in tickets:
        product = ticket["product"]
        if product not in by_product:
            by_product[product] = {"open": 0, "resolved": 0, "hours": []}

        group = by_product[product]
        group[ticket["status"]] += 1
        if ticket["status"] != "resolved":
            continue

        try:
            created = datetime.fromisoformat(ticket["created_at"])
            resolved = datetime.fromisoformat(ticket["resolved_at"])
            hours = (resolved - created).total_seconds() / 3600
            if hours < 0:
                raise ValueError("resolved_at is earlier than created_at")
        except (ValueError, TypeError) as error:
            resolution_errors.append({
                "ticket_id": ticket["ticket_id"],
                "reason": str(error),
            })
            continue

        group["hours"].append(hours)
        all_hours.append(hours)

    products = {}
    for product, group in sorted(by_product.items()):
        hours = group["hours"]
        products[product] = {
            "open": group["open"],
            "resolved": group["resolved"],
            "valid_resolution_count": len(hours),
            "average_resolution_hours": sum(hours) / len(hours) if hours else None,
        }

    return {
        "per_product": products,
        "overall_average_resolution_hours": (
            sum(all_hours) / len(all_hours) if all_hours else None
        ),
        "resolution_time_errors": resolution_errors,
    }


def analyze_tickets(tickets):
    cleaned, cleaning_report = clean_tickets(tickets)
    return {
        "cleaned_tickets": cleaned,
        "cleaning_report": cleaning_report,
        "statistics": summarize_tickets(cleaned),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path,
        default=Path(__file__).with_name("tickets.json"),
    )
    parser.add_argument("--output", type=Path, help="Save the JSON result to a file")
    args = parser.parse_args()
    try:
        tickets = json.loads(args.input.read_text(encoding="utf-8"))
        result = analyze_tickets(tickets)
        output = json.dumps(result, indent=2, ensure_ascii=False)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output + "\n", encoding="utf-8")
        else:
            print(output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
