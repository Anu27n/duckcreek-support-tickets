"""Import the cleaned ticket snapshot into Neo4j and query its relationships.

Requires: pip install -r requirements.txt
Configuration: NEO4J_PASSWORD (required); NEO4J_URI and NEO4J_DATABASE (optional).
Run against a dedicated, initially empty assignment database.
"""

import argparse
import json
import os
from pathlib import Path

from part_a import clean_tickets


ROOT = Path(__file__).resolve().parent
SCHEMA = (ROOT / "graph" / "schema.cypher").read_text(encoding="utf-8")
LOAD = (ROOT / "graph" / "load_tickets.cypher").read_text(encoding="utf-8")
QUERY = (ROOT / "graph" / "multi_product_customers.cypher").read_text(encoding="utf-8")


def load_graph(driver, database, tickets):
    """Import a canonical snapshot; identical imports are idempotent.

    Reject conflicting existing ticket identity or relationship assignments
    instead of silently retaining stale edges or overwriting another snapshot.
    """
    cleaned, _ = clean_tickets(tickets)
    for statement in SCHEMA.split(";"):
        if statement.strip():
            driver.execute_query(statement, database_=database)

    def import_snapshot(tx):
        # Keep all ticket writes atomic. Missing customers still produce Ticket/Product
        # nodes but do not create a fictitious shared Customer node.
        existing = tx.run(
            "UNWIND $tickets AS row MATCH (t:Ticket {ticket_id: row.ticket_id}) "
            "RETURN t.ticket_id AS ticket_id LIMIT 1", tickets=cleaned,
        ).single()
        conflict = None
        if existing:
            conflict = tx.run(
                """
                UNWIND $tickets AS row
                MATCH (t:Ticket {ticket_id: row.ticket_id})
                OPTIONAL MATCH (t)-[:ABOUT]->(p:Product)
                OPTIONAL MATCH (c:Customer)-[:RAISED]->(t)
                WITH row, t, collect(DISTINCT p.name) AS products,
                     collect(DISTINCT c.name) AS customers
                WHERE products <> [row.product]
                   OR customers <> CASE WHEN row.customer IS NULL THEN [] ELSE [row.customer] END
                   OR t.status <> row.status
                   OR coalesce(t.issue, '') <> coalesce(row.issue, '')
                   OR coalesce(t.created_at, '') <> coalesce(row.created_at, '')
                   OR coalesce(t.resolved_at, '') <> coalesce(row.resolved_at, '')
                RETURN row.ticket_id AS ticket_id LIMIT 1
                """, tickets=cleaned,
            ).single()
        if conflict:
            raise ValueError(f"Existing graph conflicts with ticket {conflict['ticket_id']}")
        tx.run(LOAD, tickets=cleaned).consume()

    with driver.session(database=database) as session:
        session.execute_write(import_snapshot)
    return len(cleaned)


def multi_product_customers(driver, database):
    records, _, _ = driver.execute_query(QUERY, database_=database)
    # Cypher guarantees unique products; sort the display list for stable JSON.
    return [
        {**record.data(), "products": sorted(record["products"])}
        for record in records
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "tickets.json")
    args = parser.parse_args()
    password = os.environ.get("NEO4J_PASSWORD")
    if not password:
        parser.exit(1, "Set NEO4J_PASSWORD before connecting to the assignment database.\n")
    try:
        from neo4j import GraphDatabase
    except ImportError:
        parser.exit(1, "Install the Neo4j driver: python -m pip install -r requirements.txt\n")
    uri = os.environ.get("NEO4J_URI", "bolt://localhost:17687")
    database = os.environ.get("NEO4J_DATABASE", "neo4j")
    try:
        tickets = json.loads(args.input.read_text(encoding="utf-8"))
        with GraphDatabase.driver(uri, auth=("neo4j", password)) as driver:
            driver.verify_connectivity()
            imported = load_graph(driver, database, tickets)
            result = {
                "imported_unique_tickets": imported,
                "multi_product_customers": multi_product_customers(driver, database),
            }
    except Exception as error:
        # No credentials are included in this error message.
        parser.exit(1, f"Graph operation failed ({type(error).__name__}). Check configuration and input.\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
