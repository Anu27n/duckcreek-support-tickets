"""Write reproducible Part A/B results; add --with-graph for live Neo4j output."""

import argparse
import json
import os
from pathlib import Path

from part_a import analyze_tickets
from part_b_evaluation import score_reviews


ROOT = Path(__file__).resolve().parent


def save(name, value):
    folder = ROOT / "results"
    folder.mkdir(exist_ok=True)
    (folder / name).write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Wrote results/{name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-graph", action="store_true")
    args = parser.parse_args()
    tickets = json.loads((ROOT / "data" / "tickets.json").read_text(encoding="utf-8"))
    reviews = json.loads((ROOT / "data" / "summary_reviews.json").read_text(encoding="utf-8"))
    save("part_a.json", analyze_tickets(tickets))
    save("summary_evaluation.json", score_reviews(reviews))
    if args.with_graph:
        password = os.environ.get("NEO4J_PASSWORD")
        if not password:
            parser.error("--with-graph requires NEO4J_PASSWORD")
        from neo4j import GraphDatabase
        from part_b_graph import load_graph, multi_product_customers
        database = os.environ.get("NEO4J_DATABASE", "neo4j")
        with GraphDatabase.driver(
            os.environ.get("NEO4J_URI", "bolt://localhost:17687"),
            auth=("neo4j", password),
        ) as driver:
            driver.verify_connectivity()
            imported = load_graph(driver, database, tickets)
            nodes, _, _ = driver.execute_query(
                "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS count ORDER BY label",
                database_=database,
            )
            edges, _, _ = driver.execute_query(
                "MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS count ORDER BY type(r)",
                database_=database,
            )
            save("graph_result.json", {
                "imported_unique_tickets": imported,
                "node_counts": {r["label"]: r["count"] for r in nodes},
                "relationship_counts": {r["type"]: r["count"] for r in edges},
                "multi_product_customers": multi_product_customers(driver, database),
            })


if __name__ == "__main__":
    main()
