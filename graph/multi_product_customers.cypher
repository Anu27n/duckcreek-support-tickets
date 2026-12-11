MATCH (c:Customer)-[:RAISED]->(:Ticket)-[:ABOUT]->(p:Product)
WITH c, count(DISTINCT p) AS product_count,
     collect(DISTINCT p.name) AS products
WHERE product_count > 1
RETURN c.name AS customer,
       product_count AS distinct_product_count,
       products
ORDER BY customer
