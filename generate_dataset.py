"""Writes the handbook's realistic-scale dataset to CSV files.

WHY THIS EXISTS. The teaching dataset in the handbook is fourteen nodes, which
is the right size to learn on: you can hold it in your head and check every
answer by eye. It is the wrong size to *demonstrate* anything about performance.
A missing index costs nothing at fourteen nodes, an unbounded variable length
path walks nothing, and a PROFILE showing 25 database hits impresses no one.

This writes the same schema at a size where those effects are real, and small
enough to fit inside Neo4j Aura's free tier ceiling of 200,000 nodes, so any
reader can reproduce the numbers rather than take them on trust.

⚠ YOU PROBABLY DO NOT NEED TO RUN THIS. The CSV files it produces are committed
in `data/`. Load those with `load_dataset.py` and you get byte-identical data to
the numbers quoted in the handbook. Run this only if you want a different size
or a different seed.

⚠ WHY THERE IS NO random.choice / random.sample IN HERE. Those helpers are not
guaranteed to produce the same stream across CPython releases - `random.sample`
internals have changed historically. `random.random()` is the raw Mersenne
Twister output and is stable across versions, so every random decision below is
derived from it arithmetically. That means this script produces the same graph
on any Python 3, not merely on the version it was written against.

    python3 generate_dataset.py            # 75,500 nodes -> data/*.csv
    python3 generate_dataset.py --small    # 7,550 nodes, for a quick run
"""

import csv
import os
import random
import sys
import time

SEED = 4471
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

SMALL = "--small" in sys.argv
N_ENGINEERS = 5_000 if SMALL else 50_000
N_SERVICES = 500 if SMALL else 5_000
N_TEAMS = 50 if SMALL else 500
N_INCIDENTS = 2_000 if SMALL else 20_000

FIRST = ["Ada","Grace","Linus","Mira","Tom","Nadia","Ivan","Sara","Kofi","Yuki","Omar","Elena",
         "Raj","Lena","Diego","Anya","Noor","Felix","Ines","Hugo","Priya","Marco","Zara","Kai"]
LAST  = ["Okonjo","Lin","Berg","Haddad","Ferreira","Rossi","Petrov","Nakamura","Mensah","Alvarez",
         "Novak","Dubois","Kaur","Silva","Osei","Lindqvist","Moreau","Iqbal","Castro","Weber"]
DOMAIN = ["payments","checkout","auth","search","catalog","shipping","billing","notify","identity",
          "inventory","pricing","recommend","fraud","ledger","gateway","session","media","reports"]


def pick(seq):
    """Uniform choice built only on random.random(), so it is version-stable."""
    return seq[int(random.random() * len(seq))]


def pick_n(seq, n):
    """n distinct items, same stability guarantee as pick()."""
    out = []
    while len(out) < n:
        c = pick(seq)
        if c not in out:
            out.append(c)
    return out


def write(name, header, rows):
    path = os.path.join(OUT, name)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")   # \n on every platform, so the
        w.writerow(header)                        # checksums match everywhere
        w.writerows(rows)
    print(f"  {name:22} {len(rows):>7,} rows")
    return len(rows)


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    random.seed(SEED)

    teams = [f"{pick(DOMAIN)}-{i}" for i in range(N_TEAMS)]
    services = [f"{pick(DOMAIN)}-{i}" for i in range(N_SERVICES)]

    print(f"writing CSV to {OUT}")
    write("teams.csv", ["name"], [[t] for t in teams])
    write("services.csv", ["name", "tier"],
          [[s, "critical" if random.random() < 0.15 else "standard"] for s in services])

    engineers, owns, member_of = [], [], []
    for i in range(N_ENGINEERS):
        email = f"eng{i}@example.com"
        engineers.append([email, f"{pick(FIRST)} {pick(LAST)}"])
        member_of.append([email, pick(teams)])
        # ~4% own nothing, so OPTIONAL MATCH has something to show at scale
        if random.random() >= 0.04:
            owns.append([email, pick(services)])
    write("engineers.csv", ["email", "name"], engineers)
    write("member_of.csv", ["email", "team"], member_of)
    write("owns.csv", ["email", "service"], owns)

    deps = set()
    for s in services:
        for _ in range(1 + int(random.random() * 3)):     # 1..3
            u = pick(services)
            if u != s:
                deps.add((s, u))
    write("depends_on.csv", ["service", "depends_on"], sorted(deps))

    incidents, affects = [], []
    for i in range(N_INCIDENTS):
        ref = f"INC-{10000+i}"
        incidents.append([ref])
        for sv in pick_n(services, 1 + int(random.random() * 3)):
            affects.append([ref, sv])
    write("incidents.csv", ["ref"], incidents)
    write("affects.csv", ["ref", "service"], affects)

    nodes = N_TEAMS + N_SERVICES + N_ENGINEERS + N_INCIDENTS
    rels = len(member_of) + len(owns) + len(deps) + len(affects)
    print(f"\ndone in {time.time()-t0:.1f}s")
    print(f"  nodes         {nodes:,}")
    print(f"  relationships {rels:,}")
    print("\nnow run:  python3 load_dataset.py")


if __name__ == "__main__":
    main()
