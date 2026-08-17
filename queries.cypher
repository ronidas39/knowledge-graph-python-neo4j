// Every Cypher block from the handbook, in the order it appears.
// Blocks are separated by a line of dashes so check_cypher.py can split them.
// Regenerated from the article; edit the article, not this file.

// follow the stored direction
MATCH (e:Engineer)-[:OWNS]->(s:Service) RETURN e, s

// traverse against it: start from the service
MATCH (s:Service)<-[:OWNS]-(e:Engineer) RETURN s, e

// ignore direction entirely
MATCH (e:Engineer)-[:OWNS]-(s:Service) RETURN e, s
// --------------------------------------------------------------------
MERGE (e:Engineer {email: 'ada@example.com'})-[r:OWNS]->(s:Service {name: 'payments'})
  SET r.since = date('2026-03-01'), r.primary = true
// --------------------------------------------------------------------
MERGE (e:Engineer {email: 'ada@example.com'})
MERGE (s:Service {name: 'payments'})
CREATE (r:OnCallRotation {start: date('2026-03-01'), end: date('2026-03-31')})
MERGE (e)-[:SERVED]->(r)
MERGE (r)-[:FOR_SERVICE]->(s)
// --------------------------------------------------------------------
// close the old ownership rather than deleting it
MATCH (e:Engineer {email: $old})-[r:OWNS]->(s:Service {name: $service})
WHERE r.until IS NULL
SET r.until = date()

// open a new one
MATCH (e:Engineer {email: $new}), (s:Service {name: $service})
MERGE (e)-[r2:OWNS]->(s)
  ON CREATE SET r2.since = date()
// --------------------------------------------------------------------
// everyone under a given manager, at any depth
MATCH path = (m:Engineer {email: $email})<-[:REPORTS_TO*1..10]-(report:Engineer)
RETURN report.name AS name, length(path) AS depth
ORDER BY depth, name
// --------------------------------------------------------------------
MERGE (e:Engineer {email: $email})
  ON CREATE SET e.name = $name, e.created = datetime()
  ON MATCH  SET e.name = $name, e.last_seen = datetime()
// --------------------------------------------------------------------
LOAD CSV WITH HEADERS FROM 'file:///engineers.csv' AS row
CALL {
  WITH row
  MERGE (e:Engineer {email: row.email})
    SET e.name = row.name
  MERGE (s:Service {name: row.service})
  MERGE (e)-[:OWNS]->(s)
} IN TRANSACTIONS OF 1000 ROWS
// --------------------------------------------------------------------
LOAD CSV WITH HEADERS FROM 'https://example.com/services.csv' AS row
MERGE (s:Service {name: row.name})
  SET s.headcount = toInteger(row.headcount),
      s.launched  = date(row.launched)
// --------------------------------------------------------------------
MATCH (s:Service) WHERE s.headcount IS NULL RETURN count(*) AS unparsed
// --------------------------------------------------------------------
MATCH (e:Engineer {email: $email})
SET e.name = $name, e.updated = datetime()
REMOVE e.legacy_id
// --------------------------------------------------------------------
MATCH (e:Engineer {email: $email})
SET e += $props
// --------------------------------------------------------------------
// fails if the engineer owns anything
MATCH (e:Engineer {email: $email}) DELETE e
// --------------------------------------------------------------------
MATCH (e:Engineer {email: $email}) DETACH DELETE e
// --------------------------------------------------------------------
MATCH (n) DETACH DELETE n
// --------------------------------------------------------------------
MATCH (e:Engineer)-[r:OWNS]->(s:Service)
WHERE r.since < date() - duration('P1Y')
RETURN e.name, s.name, duration.between(r.since, date()).years AS years
// --------------------------------------------------------------------
(e:Engineer)-[:OWNS]->(s:Service)
// --------------------------------------------------------------------
MATCH (e:Engineer)-[r:OWNS]->(s:Service)
WHERE r.since < date('2026-01-01') AND s.tier = 'critical'
RETURN e.name, s.name, r.since
// --------------------------------------------------------------------
MATCH (t:Team)<-[:MEMBER_OF]-(e:Engineer)-[:OWNS]->(s:Service)
RETURN t.name AS team, count(DISTINCT s) AS services
ORDER BY services DESC
// --------------------------------------------------------------------
MATCH (e:Engineer)
OPTIONAL MATCH (e)-[:OWNS]->(s:Service)
RETURN e.name AS name, collect(s.name) AS services
// --------------------------------------------------------------------
// WRONG: silently drops teams. Explanation below.
MATCH (i:Incident {ref: $ref})-[:AFFECTS]->(:Service)<-[:OWNS]-(:Engineer)
      -[:MEMBER_OF]->(t:Team)<-[:MEMBER_OF]-(e:Engineer)
RETURN DISTINCT t.name AS team, e.name AS name
ORDER BY team, name
// --------------------------------------------------------------------
MATCH (i:Incident {ref: $ref})-[:AFFECTS]->(:Service)<-[:OWNS]-(:Engineer)-[:MEMBER_OF]->(t:Team)
WITH DISTINCT t
MATCH (t)<-[:MEMBER_OF]-(e:Engineer)
RETURN t.name AS team, e.name AS name
ORDER BY team, name
// --------------------------------------------------------------------
MATCH (s:Service {name: $name})<-[:DEPENDS_ON*1..4]-(affected:Service)
RETURN DISTINCT affected.name
// --------------------------------------------------------------------
MATCH p = shortestPath(
  (a:Engineer {email: $from})-[:MEMBER_OF|OWNS*..6]-(b:Engineer {email: $to})
)
RETURN [n IN nodes(p) | coalesce(n.name, n.email)] AS hops
// --------------------------------------------------------------------
PROFILE MATCH (n) WHERE n.email = 'eng25000@example.com' RETURN n.name
// --------------------------------------------------------------------
PROFILE MATCH (e:Engineer) WHERE e.email = 'eng25000@example.com' RETURN e.name
// --------------------------------------------------------------------
CREATE CONSTRAINT engineer_email IF NOT EXISTS
FOR (e:Engineer) REQUIRE e.email IS UNIQUE
// --------------------------------------------------------------------
PROFILE MATCH (e:Engineer) WHERE e.email = 'eng25000@example.com' RETURN e.name
// --------------------------------------------------------------------
CREATE INDEX service_tier IF NOT EXISTS FOR (s:Service) ON (s.tier)
// --------------------------------------------------------------------
CREATE INDEX service_tier_name IF NOT EXISTS FOR (s:Service) ON (s.tier, s.name)
// --------------------------------------------------------------------
CREATE INDEX owns_since IF NOT EXISTS FOR ()-[r:OWNS]-() ON (r.since)
// --------------------------------------------------------------------
SHOW INDEXES
// --------------------------------------------------------------------
SHOW INDEXES YIELD name, type, owningConstraint
WHERE owningConstraint IS NOT NULL
RETURN name, type, owningConstraint
// --------------------------------------------------------------------
CREATE CONSTRAINT engineer_email IF NOT EXISTS
FOR (e:Engineer) REQUIRE e.email IS UNIQUE
// --------------------------------------------------------------------
CREATE INDEX service_tier IF NOT EXISTS
FOR (s:Service) ON (s.tier)
// --------------------------------------------------------------------
CREATE CONSTRAINT engineer_email IF NOT EXISTS FOR (e:Engineer) REQUIRE e.email IS UNIQUE;
CREATE CONSTRAINT service_name  IF NOT EXISTS FOR (s:Service)  REQUIRE s.name  IS UNIQUE;
CREATE CONSTRAINT incident_ref  IF NOT EXISTS FOR (i:Incident) REQUIRE i.ref   IS UNIQUE;
CREATE CONSTRAINT team_name     IF NOT EXISTS FOR (t:Team)     REQUIRE t.name  IS UNIQUE;
// --------------------------------------------------------------------
EXPLAIN MATCH (e:Engineer)-[:OWNS]->(s:Service {tier:'critical'}) RETURN count(e) AS c
// --------------------------------------------------------------------
CREATE VECTOR INDEX service_notes IF NOT EXISTS
FOR (s:Service) ON (s.embedding)
OPTIONS {indexConfig: {
  `vector.dimensions`: 1536,
  `vector.similarity_function`: 'cosine'
}}
// --------------------------------------------------------------------
MATCH ()-[r]->()
WHERE r.source = $source_doc
DELETE r
// --------------------------------------------------------------------
MATCH (e:Engineer)-[r:OWNS]->(s:Service)
WHERE r.confidence IS NULL OR r.confidence > 0.8
RETURN e.name, s.name
// --------------------------------------------------------------------
