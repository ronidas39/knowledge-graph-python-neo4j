"""Proves you loaded the same data the handbook measured.

Two independent checks, because they catch different mistakes:

1. The CSV files on disk match the checksums recorded when the handbook's
   numbers were taken. This catches a corrupted download, a partial clone, a
   line-ending change, or a re-generation on a machine that produced something
   different.
2. The graph in your database matches the expected counts. This catches a load
   that failed halfway, ran twice, or pointed at the wrong database.

    python3 verify_dataset.py            # checks files, and the DB if reachable
    python3 verify_dataset.py --files    # checks the CSV files only

If check 1 passes and check 2 fails, your data is fine and your load is not:
re-run `load_dataset.py`. If check 1 fails, re-clone the repository - do not
try to fix the CSVs by hand.
"""

import csv
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

# Recorded from the committed CSVs. `generate_dataset.py` uses only
# random.random(), which is stable across CPython releases, so regenerating on
# any Python 3 reproduces these exactly.
SHA256 = {
    "affects.csv":    "5ed454353784ece1fa357e86399207ad377aec9eb5fd75feb8c66c40c076105e",
    "depends_on.csv": "2059dd67ddf1173de5bb681989ddd0489b53b94e1a3b373e681bcd6450a3288b",
    "engineers.csv":  "c9f3e06f46716d7db11a769cd2a22e77aabc4dd3ca620c4b49712697d09ae38e",
    "incidents.csv":  "c341f4c93f4a5d142d88578ae46715e0fb739952608817f9ecab6c62bb6683ab",
    "member_of.csv":  "053a0ae0456d4868a2729a63fc727345806699cae4ea99a36029e328bdc8ec82",
    "owns.csv":       "f2799231fc8fd6f035890da63908c701d5128d53c075fa88993119f04f9112e5",
    "services.csv":   "c47b25442876b9cff206629fea8c29b39e26aa1c1255e252ea3a914e18b8e316",
    "teams.csv":      "6046ff3f4503f4b1ba4177e910dd0cdefa983d828149837f22c0ea7816dd5ae2",
}

EXPECTED_NODES = {"Engineer": 50_000, "Service": 5_000, "Team": 500, "Incident": 20_000}
EXPECTED_RELS = {"MEMBER_OF": 50_000, "OWNS": 48_014, "DEPENDS_ON": 10_039, "AFFECTS": 40_066}


def check_files():
    print("1. CSV files")
    ok = True
    for name, want in sorted(SHA256.items()):
        p = os.path.join(DATA, name)
        if not os.path.exists(p):
            print(f"   MISSING  {name}")
            ok = False
            continue
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        n = sum(1 for _ in open(p, encoding="utf-8")) - 1
        if h == want:
            print(f"   ok       {name:16} {n:>7,} rows")
        else:
            print(f"   MISMATCH {name:16} got {h[:16]}... want {want[:16]}...")
            ok = False
    return ok


def check_db():
    try:
        from neo4j import GraphDatabase
    except ImportError:
        print("\n2. database: SKIPPED (neo4j driver not installed)")
        return None
    if "NEO4J_PASSWORD" not in os.environ:
        print("\n2. database: SKIPPED (NEO4J_PASSWORD not set)")
        return None

    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    db = os.environ.get("NEO4J_DATABASE", "neo4j")
    print(f"\n2. database at {uri}")
    ok = True
    try:
        with GraphDatabase.driver(
            uri, auth=(os.environ.get("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"])
        ) as d:
            d.verify_connectivity()
            for label, want in sorted(EXPECTED_NODES.items()):
                got = d.execute_query(
                    f"MATCH (n:{label}) RETURN count(n) AS c", database_=db)[0][0]["c"]
                print(f"   {'ok      ' if got == want else 'WRONG   '} {label:12} {got:>7,} "
                      f"{'' if got == want else f'(expected {want:,})'}")
                ok &= got == want
            for rel, want in sorted(EXPECTED_RELS.items()):
                got = d.execute_query(
                    f"MATCH ()-[r:{rel}]->() RETURN count(r) AS c", database_=db)[0][0]["c"]
                print(f"   {'ok      ' if got == want else 'WRONG   '} {rel:12} {got:>7,} "
                      f"{'' if got == want else f'(expected {want:,})'}")
                ok &= got == want
    except Exception as e:
        print(f"   could not connect: {str(e).splitlines()[0][:100]}")
        return None
    return ok


if __name__ == "__main__":
    files_ok = check_files()
    db_ok = None if "--files" in sys.argv else check_db()

    print()
    if not files_ok:
        print("FAIL: the CSV files are not the ones the handbook measured.")
        sys.exit(1)
    if db_ok is False:
        print("FAIL: files are correct but the loaded graph is not. Re-run load_dataset.py.")
        sys.exit(1)
    print("PASS: files match the handbook." if db_ok is None
          else "PASS: files and loaded graph both match the handbook.")
