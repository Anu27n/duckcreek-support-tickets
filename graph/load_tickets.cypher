UNWIND $tickets AS row
MERGE (t:Ticket {ticket_id: row.ticket_id})
SET t.issue = row.issue,
    t.status = row.status,
    t.created_at = row.created_at,
    t.resolved_at = row.resolved_at
MERGE (p:Product {name: row.product})
MERGE (t)-[:ABOUT]->(p)
FOREACH (_ IN CASE WHEN row.customer IS NULL THEN [] ELSE [1] END |
    MERGE (c:Customer {name: row.customer})
    MERGE (c)-[:RAISED]->(t)
)
