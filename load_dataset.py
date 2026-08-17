"""Loads the committed CSV dataset into any Neo4j instance.

This is the path the handbook's measured numbers were taken on. The CSV files in
`data/` are committed, so what you load here is byte-identical to what I loaded,
regardless of your Python version, your operating system, or whether you ever
run `generate_dataset.py` at all.

    export NEO4J_URI='bolt://localhost:7687'
    export NEO4J_PASSWORD='your-password'
    python3 load_dataset.py

Works against Docker, a native install, EC2, and Aura. For Aura use the
`neo4j+s://` URI from the credentials file you downloaded, or `neo4j+ssc://` if
your network intercepts TLS (see the handbook's troubleshooting section).

Verify what you loaded afterwards with:

    python3 verify_dataset.py
"""

import csv
import os
import time
from neo4j import GraphDatabase

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
AUTH = (os.environ.get("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"])
DB = os.environ.get("NEO4J_DATABASE", "neo4j")
BATCH = 5_000


def rows(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def load(driver, name, cypher):
    data = rows(name)
    t = time.time()
    for b in chunks(data, BATCH):
        driver.execute_query(cypher, database_=DB, rows=b)
    print(f"  {name:22} {len(data):>7,} rows  {time.time()-t:5.1f}s")


def main():
    t0 = time.time()
    with GraphDatabase.driver(URI, auth=AUTH) as driver:
        driver.verify_connectivity()
        print(f"connected to {URI}\n")

        print("wiping any existing data...")
        while True:
            _, s, _ = driver.execute_query(
                "MATCH (n) WITH n LIMIT 20000 DETACH DELETE n RETURN count(n) AS c", database_=DB)
            if s.counters.nodes_deleted == 0:
                break

        print("constraints (these also create the backing indexes)...")
        for c in [
            "CREATE CONSTRAINT engineer_email IF NOT EXISTS FOR (e:Engineer) REQUIRE e.email IS UNIQUE",
            "CREATE CONSTRAINT service_name  IF NOT EXISTS FOR (s:Service)  REQUIRE s.name  IS UNIQUE",
            "CREATE CONSTRAINT team_name     IF NOT EXISTS FOR (t:Team)     REQUIRE t.name  IS UNIQUE",
            "CREATE CONSTRAINT incident_ref  IF NOT EXISTS FOR (i:Incident) REQUIRE i.ref   IS UNIQUE",
        ]:
            driver.execute_query(c, database_=DB)

        print("\nnodes...")
        load(driver, "teams.csv", "UNWIND $rows AS r MERGE (:Team {name: r.name})")
        load(driver, "services.csv",
             "UNWIND $rows AS r MERGE (s:Service {name: r.name}) SET s.tier = r.tier")
        load(driver, "engineers.csv",
             "UNWIND $rows AS r MERGE (e:Engineer {email: r.email}) SET e.name = r.name")
        load(driver, "incidents.csv", "UNWIND $rows AS r MERGE (:Incident {ref: r.ref})")

        print("\nrelationships...")
        load(driver, "member_of.csv", """UNWIND $rows AS r
             MATCH (e:Engineer {email: r.email}), (t:Team {name: r.team})
             MERGE (e)-[:MEMBER_OF]->(t)""")
        load(driver, "owns.csv", """UNWIND $rows AS r
             MATCH (e:Engineer {email: r.email}), (s:Service {name: r.service})
             MERGE (e)-[:OWNS]->(s)""")
        load(driver, "depends_on.csv", """UNWIND $rows AS r
             MATCH (a:Service {name: r.service}), (b:Service {name: r.depends_on})
             MERGE (a)-[:DEPENDS_ON]->(b)""")
        load(driver, "affects.csv", """UNWIND $rows AS r
             MATCH (i:Incident {ref: r.ref}), (s:Service {name: r.service})
             MERGE (i)-[:AFFECTS]->(s)""")

        n, _, _ = driver.execute_query("MATCH (n) RETURN count(n) AS c", database_=DB)
        rl, _, _ = driver.execute_query("MATCH ()-[x]->() RETURN count(x) AS c", database_=DB)
        print(f"\nloaded in {time.time()-t0:.0f}s")
        print(f"  nodes         {n[0]['c']:,}")
        print(f"  relationships {rl[0]['c']:,}")


if __name__ == "__main__":
    main()
