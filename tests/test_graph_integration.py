"""Opt in only against the disposable Compose assignment database.

RUN_NEO4J_TESTS=1 is required. These tests never delete pre-existing data.
"""

import json
import os
from pathlib import Path
import unittest

from part_b_graph import load_graph, multi_product_customers


@unittest.skipUnless(os.environ.get("RUN_NEO4J_TESTS") == "1", "set RUN_NEO4J_TESTS=1 for Neo4j tests")
class GraphIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from neo4j import GraphDatabase
        cls.database = os.environ.get("NEO4J_DATABASE", "neo4j")
        cls.driver = GraphDatabase.driver(
            os.environ.get("NEO4J_URI", "bolt://localhost:17687"),
            auth=("neo4j", os.environ["NEO4J_PASSWORD"]),
        )
        cls.driver.verify_connectivity()
        records, _, _ = cls.driver.execute_query("MATCH (n) RETURN count(n) AS n", database_=cls.database)
        if records[0]["n"]:
            cls.driver.close()
            raise RuntimeError("Integration tests require an empty disposable database")
        path = Path(__file__).resolve().parents[1] / "data" / "tickets.json"
        cls.tickets = json.loads(path.read_text(encoding="utf-8"))
        load_graph(cls.driver, cls.database, cls.tickets)

    @classmethod
    def tearDownClass(cls):
        cls.driver.close()

    def test_01_actual_query_result(self):
        self.assertEqual(multi_product_customers(self.driver, self.database), [
            {"customer": "Asha Rao", "distinct_product_count": 2,
             "products": ["CloudSync", "InvoicePro"]}
        ])

    def test_02_reimport_is_idempotent(self):
        load_graph(self.driver, self.database, self.tickets)
        records, _, _ = self.driver.execute_query(
            "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label",
            database_=self.database,
        )
        self.assertEqual({r["label"]: r["n"] for r in records}, {
            "Customer": 3, "Product": 2, "Ticket": 4,
        })
        records, _, _ = self.driver.execute_query(
            "MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS n ORDER BY type(r)",
            database_=self.database,
        )
        self.assertEqual({r["type"]: r["n"] for r in records}, {"ABOUT": 4, "RAISED": 4})

    def test_03_same_product_tickets_do_not_make_customer_multi_product(self):
        extra = dict(self.tickets[1], ticket_id="TEST-SAME-PRODUCT")
        load_graph(self.driver, self.database, [extra])
        self.assertEqual([r["customer"] for r in multi_product_customers(self.driver, self.database)], ["Asha Rao"])

    def test_04_missing_customer_does_not_create_unknown_person(self):
        extra = dict(self.tickets[4], ticket_id="TEST-MISSING-CUSTOMER", customer=None)
        load_graph(self.driver, self.database, [extra])
        records, _, _ = self.driver.execute_query(
            "MATCH (t:Ticket {ticket_id: 'TEST-MISSING-CUSTOMER'}) "
            "OPTIONAL MATCH (c:Customer)-[:RAISED]->(t) RETURN count(c) AS n",
            database_=self.database,
        )
        self.assertEqual(records[0]["n"], 0)

    def test_05_conflicting_graph_assignment_is_rejected_atomically(self):
        modified = dict(self.tickets[0], product="OtherProduct")
        new = dict(self.tickets[0], ticket_id="SHOULD-NOT-BE-CREATED")
        with self.assertRaisesRegex(ValueError, "Existing graph conflicts"):
            load_graph(self.driver, self.database, [new, modified])
        records, _, _ = self.driver.execute_query(
            "MATCH (t:Ticket {ticket_id: 'SHOULD-NOT-BE-CREATED'}) RETURN count(t) AS n",
            database_=self.database,
        )
        self.assertEqual(records[0]["n"], 0)


if __name__ == "__main__":
    unittest.main()
