# Part B.2: Neo4j knowledge graph

## Model

```mermaid
graph LR
    A["Customer: Asha Rao"] -->|RAISED| T1["Ticket: T1"]
    A -->|RAISED| T3["Ticket: T3"]
    L["Customer: Liam Chen"] -->|RAISED| T2["Ticket: T2"]
    P["Customer: Priya Nair"] -->|RAISED| T4["Ticket: T4"]
    T1 -->|ABOUT| C["Product: CloudSync"]
    T2 -->|ABOUT| C
    T3 -->|ABOUT| I["Product: InvoicePro"]
    T4 -->|ABOUT| I
```

- `Customer {name}`: one node per supplied customer name.
- `Ticket {ticket_id, issue, status, created_at, resolved_at}`: one per unique ID.
- `Product {name}`: one per supplied product name.
- `(Customer)-[:RAISED]->(Ticket)-[:ABOUT]->(Product)` captures the requested edges.

The sample contains no customer ID, so matching names are assumed to identify
the same customer **within this sample**. A production system should use stable
customer IDs; unrelated people may share names. Product names and IDs retain
case rather than applying unsupported entity-resolution rules.

## Query

The runnable query is in `graph/multi_product_customers.cypher`:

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

`DISTINCT` is essential: two tickets for the same product still count as one
product. Product-name uniqueness constraints make identity explicit. The Python
wrapper sorts the displayed product list; Cypher does not promise collection order.

Expected result:

| Customer | Distinct products | Products |
| --- | ---: | --- |
| Asha Rao | 2 | CloudSync, InvoicePro |

## Import behaviour

`part_b_graph.py` cleans raw input using Part A, creates uniqueness constraints,
and sends ticket values as parameters to `graph/load_tickets.cypher`. `MERGE`
reuses existing nodes and edges, so importing the same snapshot twice does not
double-count it. Ticket writes are in one transaction.

Use a dedicated, initially empty assignment database. This loader imports a
canonical snapshot, not a historical event stream. If an existing ticket has
conflicting properties or customer/product relationships, import fails instead
of mixing snapshots. A different snapshot should use a fresh assignment
database. No existing graph is deleted by the Python code.

T4's missing issue does not remove its graph relationships. A missing customer
does not create an invented shared "Unknown" customer; the ticket and its product
can still be imported. Optional null properties are absent in Neo4j. Dates are
stored as their ISO text values, preserving the sample's unspecified timezone;
Part A owns duration validation and calculation.

## Sources

- [Neo4j Python driver: running queries](https://neo4j.com/docs/python-manual/current/query-simple/)
- [Cypher aggregation and DISTINCT](https://neo4j.com/docs/cypher-manual/current/functions/aggregating/)
- [Neo4j Docker setup](https://neo4j.com/docs/operations-manual/current/docker/introduction/)
