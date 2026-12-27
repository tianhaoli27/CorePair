#!/usr/bin/env python3
"""Independent stress test for CorePair, Algorithm 1 (Plan B), at k = 3.

Run with Python 3.9 or newer. No dependencies or downloads are needed.

  python3 family.py
  python3 family.py 3 10 128
  python3 family.py 1024 --export-only graph1024

The third command creates a new directory with edges.tsv and bank.tsv.
Each file contains two integer vertex IDs per line, no header. IDs start at 0.
Use the listed bank of eligible edges, not the full edge set.

Construction and proof for all r >= 3
------------------------------------
The x vertices form a cycle. Each x_i has one more neighbor p_i. Make
{p_i, a_i, b_i, z} a clique for every i, sharing the same z. Only the
edges e_i = a_i b_i are eligible. Thus n = 4r + 1 and M = 8r. The x
cycle is one tight component, and each {a_i, b_i} is a different tight
component. Each eligible edge therefore has its own active group.

Removing e_i forces a_i and b_i out, followed by p_i and the whole cycle.
All intact cliques survive. Removing e_i and e_j destroys exactly those
two branches and the cycle because r >= 3 leaves at least one intact
clique. Therefore F_ij = F_i union F_j and Q = 0.

For every surviving p_t, slack is one. Its r-1 nonempty postings all
contain just x_t. Every combination passes the length test, yet every
union has size one. At z the combined lengths are six, at most its slack
3r-3. All other surviving rows have empty loss lists. Algorithm 1 as
printed thus reaches the union test r * choose(r-1, 2) times. The counter measures
row-level tests. Singleton profiling has a separate cost.

The eager variant groups identical loss sets within each row.
Skip internal pairs because a survivor's single loss fits its slack.
Test each pair of different buckets once. Expand the group-ID product
only after a violation, retaining global key deduplication. Equal local
losses do not by themselves justify global substitution.

This script independently peels every singleton and pair, constructs the
postings, and compares the literal row loop with the local bucket rule.
The separate C++ driver measures time. The full Python check takes
cubic time. Use --export-only for large cases.
"""
import argparse
from collections import defaultdict, deque
from itertools import combinations
from math import comb
from pathlib import Path


def make_graph(r):
    edges, bank = [], []
    for i in range(r):
        x, p, a, b = range(1 + 4*i, 5 + 4*i)
        edges.append(tuple(sorted((x, 1 + 4*((i+1) % r)))))
        edges.append((x, p))
        edges.extend(combinations((0, p, a, b), 2))
        bank.append((a, b))
    assert len(set(edges)) == len(edges) == 8*r
    return edges, bank


def adjacency(r, edges):
    adj = [set() for _ in range(4*r+1)]
    for x, y in edges:
        adj[x].add(y)
        adj[y].add(x)
    return adj


def peel(adj, deleted):
    """Return the vertices outside the 3-core after deleting the given edges."""
    deg = list(map(len, adj))
    pending = deque()
    for a, b in deleted:
        for u in (a, b):
            deg[u] -= 1
            if deg[u] == 2:
                pending.append(u)
    removed = set()
    while pending:
        u = pending.popleft()
        removed.add(u)
        for v in adj[u]:
            if v in removed or (min(u, v), max(u, v)) in deleted:
                continue
            deg[v] -= 1
            if deg[v] == 2:
                pending.append(v)
    return removed


def row_join(postings, slack, bucketed):
    blocks = defaultdict(list)
    for i, loss in postings:
        blocks[(loss, None if bucketed else i)].append(i)
    ordered = sorted(((x[0], ids) for x, ids in blocks.items()),
                     key=lambda item: -len(item[0]))
    checks = 0
    keys = set()
    for t, (a, left) in enumerate(ordered):
        for u in range(t+1, len(ordered)):
            b, right = ordered[u]
            if len(a) + len(b) <= slack:
                break
            checks += 1
            if len(a | b) > slack:
                keys.update((min(i,j), max(i,j)) for i in left for j in right)
    return checks, keys


def verify(r):
    edges, bank = make_graph(r)
    adj = adjacency(r, edges)
    assert min(map(len, adj)) == 3
    cycle = set(range(1, 4*r+1, 4))
    single = []
    rows = defaultdict(list)
    for i, e in enumerate(bank):
        a, b = e
        assert len(adj[a]) == len(adj[b]) == 3
        assert {u for u in adj[a] if len(adj[u]) == 3} == {b}
        assert {u for u in adj[b] if len(adj[u]) == 3} == {a}
        failed = peel(adj, (e,))
        assert failed == cycle | {a-1, a, b}
        single.append(failed)
        for v, neighbors in enumerate(adj):
            if v in failed:
                continue
            # Both endpoints of the deleted edge are already gone.
            loss = frozenset(neighbors & failed)
            assert len(loss) <= len(neighbors)-3
            if loss:
                rows[v].append((i, loss))

    truth = set()
    for i, j in combinations(range(r), 2):
        joint = peel(adj, (bank[i], bank[j]))
        assert joint >= single[i] | single[j]
        if joint - single[i] - single[j]:
            truth.add((i, j))
    assert not truth

    totals = []
    for bucketed in (False, True):
        tests, keys = 0, set()
        for v, postings in rows.items():
            count, hits = row_join(postings, len(adj[v])-3, bucketed)
            tests += count
            keys.update(hits)
        assert keys == truth
        totals.append(tests)
    assert totals == [r*comb(r-1, 2), 0]
    print(r, len(adj), len(edges), comb(r, 2), len(truth), *totals, sep="\t")


def main():
    if not __debug__:
        raise SystemExit("Run without -O so that the checks remain enabled.")
    parser = argparse.ArgumentParser(description="Check equal boundary postings at k=3.")
    parser.add_argument("sizes", nargs="*", type=int, default=[3, 8, 16, 32, 64, 128])
    parser.add_argument("--export-only", type=Path, metavar="NEW_DIRECTORY")
    args = parser.parse_args()
    if any(r < 3 for r in args.sizes):
        parser.error("Every r must be at least 3.")
    if args.export_only:
        if len(args.sizes) != 1:
            parser.error("Specify exactly one size when exporting.")
        edges, bank = make_graph(args.sizes[0])
        args.export_only.mkdir(exist_ok=False)
        for name, entries in (("edges.tsv", edges), ("bank.tsv", bank)):
            with (args.export_only / name).open("x", encoding="ascii") as stream:
                for u, v in entries:
                    stream.write(f"{u}\t{v}\n")
        return
    print("r\tvertices\tedges\tpairs\tQ\tunion_tests\tbucket_tests")
    for r in args.sizes:
        verify(r)


if __name__ == "__main__":
    main()
