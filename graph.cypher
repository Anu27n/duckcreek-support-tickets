// Part B.2. Run these statements in order in a dedicated Neo4j 5.x database.
// The four unique tickets below are the cleaned sample from Part A.

CREATE CONSTRAINT customer_name_unique IF NOT EXISTS
FOR (c:Customer) REQUIRE c.name IS UNIQUE;

CREATE CONSTRAINT ticket_id_unique IF NOT EXISTS
FOR (t:Ticket) REQUIRE t.ticket_id IS UNIQUE;

CREATE CONSTRAINT product_name_unique IF NOT EXISTS
FOR (p:Product) REQUIRE p.name IS UNIQUE;

// MERGE makes repeated imports of this sample idempotent.
UNWIND [
  {ticket_id: 'T1', customer: 'Asha Rao', product: 'CloudSync',
   issue: 'Login fails after password reset', status: 'resolved',
   created_at: '2026-09-01T09:00:00', resolved_at: '2026-09-01T14:00:00'},
  {ticket_id: 'T2', customer: 'Liam Chen', product: 'CloudSync',
   issue: 'Sync stuck at 90%', status: 'open',
   created_at: '2026-09-02T10:00:00', resolved_at: null},
  {ticket_id: 'T3', customer: 'Asha Rao', product: 'InvoicePro',
   issue: 'PDF export missing line items', status: 'resolved',
   created_at: '2026-09-03T11:00:00', resolved_at: '2026-09-04T09:00:00'},
  {ticket_id: 'T4', customer: 'Priya Nair', product: 'InvoicePro',
   issue: null, status: 'open',
   created_at: '2026-09-05T08:30:00', resolved_at: null}
] AS row
MERGE (c:Customer {name: row.customer})
MERGE (t:Ticket {ticket_id: row.ticket_id})
SET t.issue = row.issue,
    t.status = row.status,
    t.created_at = row.created_at,
    t.resolved_at = row.resolved_at
MERGE (p:Product {name: row.product})
MERGE (c)-[:RAISED]->(t)
MERGE (t)-[:ABOUT]->(p);

// Required query: customers with tickets about more than one distinct product.
MATCH (c:Customer)-[:RAISED]->(:Ticket)-[:ABOUT]->(p:Product)
WITH c, count(DISTINCT p) AS product_count,
     collect(DISTINCT p.name) AS products
WHERE product_count > 1
RETURN c.name AS customer, product_count, products
ORDER BY customer;
