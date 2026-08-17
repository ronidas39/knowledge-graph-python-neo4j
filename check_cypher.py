"""EXPLAINs every Cypher snippet from the handbook against a real Neo4j.

EXPLAIN parses and plans a query without running it, so this catches syntax
errors, unknown functions and deprecated clauses in the published snippets
without touching data. Every block in queries.cypher is checked.

queries.cypher holds each Cypher block from the article, separated by a
comment line of dashes.

    NEO4J_URI=bolt://localhost:7688 NEO4J_PASSWORD=... python3 check_cypher.py
"""

import os
import re
import sys
from neo4j import GraphDatabase

QUERIES = os.path.join(os.path.dirname(__file__), "queries.cypher")
URI = os.environ.get("NEO4J_URI", "bolt://localhost:7688")
AUTH = (os.environ.get("NEO4J_USER", "neo4j"), os.environ.get("NEO4J_PASSWORD", "graphbook2026"))

# Any parameter a snippet might reference. EXPLAIN still needs them to exist.
PARAMS = {
    "ref": "INC-4471", "email": "ada@example.com", "name": "payments",
    "service": "payments", "from": "a@example.com", "to": "b@example.com",
    "old": "a@example.com", "new": "b@example.com", "from_email": "a@example.com",
    "to_email": "b@example.com", "rows": [], "props": {}, "subject": "x",
    "source": "doc", "upstream": "auth", "downstream": "payments",
}

def statements(block: str):
    """Split a fenced block into individual statements."""
    # Split on blank lines AND on a semicolon that ends a line. The constraint
    # block is four statements separated only by semicolons, and treating it as
    # one produced a false "invalid" on perfectly good Cypher.
    parts = re.split(r"\n\s*\n|;\s*\n", block)
    for p in parts:
        # drop comment-only lines, keep the rest
        body = "\n".join(l for l in p.split("\n") if not l.strip().startswith("//")).strip()
        if body:
            yield body.rstrip(";")

def main():
    text = open(QUERIES).read()
    blocks = [b for b in re.split(r"^// -{20,}\s*$", text, flags=re.M) if b.strip()]
    print(f"{len(blocks)} cypher blocks found\n")

    ok = bad = skipped = 0
    with GraphDatabase.driver(URI, auth=AUTH) as driver:
        driver.verify_connectivity()
        for bi, block in enumerate(blocks, 1):
            for st in statements(block):
                # a bare pattern is illustrative, not a runnable statement
                if not re.match(r"^\s*(MATCH|MERGE|CREATE|UNWIND|PROFILE|EXPLAIN|CALL|WITH|RETURN|DROP|SHOW|LOAD)", st, re.I):
                    skipped += 1
                    print(f"  block {bi}: SKIP (illustrative pattern) {st[:52]}...")
                    continue
                q = st if st.upper().startswith(("EXPLAIN", "PROFILE")) else "EXPLAIN " + st
                q = q.replace("PROFILE ", "EXPLAIN ", 1) if st.upper().startswith("PROFILE") else q
                try:
                    driver.execute_query(q, database_="neo4j", **PARAMS)
                    ok += 1
                except Exception as e:
                    bad += 1
                    msg = str(e).split("}")[-1].strip() or str(e)
                    print(f"  block {bi}: FAIL {st[:60]!r}\n         {msg[:150]}")
    print(f"\nvalid {ok}   invalid {bad}   skipped {skipped}")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
