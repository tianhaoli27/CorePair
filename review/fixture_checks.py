"""Compare the actual C++ paths to an independent feasible-subset oracle on four fixtures."""
import argparse
import csv
import itertools
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

FIXTURES = {
    # Sparse original IDs. Every edge participates in a star at both ends.
    'overlapping_silent_centers': (1, [(0, 1), (0, 5), (1, 4), (4, 5)]),
    'mixed_residual_group': (2, [(0, 1), (0, 2), (0, 3), (1, 2), (2, 3)]),
    'one_active_group': (2, [(0, 1), (0, 2), (1, 2)]),
    'two_active_groups': (2, [(0, 1), (0, 2), (0, 3), (0, 4), (1, 2), (3, 4)]),
}
PLANS = [('unit', 'unit', 0, 0, 100), ('inverse', 'inverse', 60, 0, 100),
         ('skew', 'skew', 0, 42, 100), ('zero', 'unit', 0, 0, 0),
         ('half', 'unit', 0, 0, 50), ('halfskew', 'skew', 0, 42, 50)]
MASK = (1 << 64) - 1


def splitmix(x):
    v = (x + 0x9e3779b97f4a7c15) & MASK
    v = ((v ^ (v >> 30)) * 0xbf58476d1ce4e5b9) & MASK
    v = ((v ^ (v >> 27)) * 0x94d049bb133111eb) & MASK
    return v ^ (v >> 31)


def losses(vertices, surviving_edges, k):
    # A union of feasible vertex subsets is feasible. Enumerating all subsets is
    # independent of both the peeling implementation and the certificate.
    retained = set()
    for width in range(len(vertices) + 1):
        for subset in itertools.combinations(vertices, width):
            selected = set(subset)
            counts = {v: 0 for v in selected}
            for u, v in surviving_edges:
                if u in selected and v in selected:
                    counts[u] += 1
                    counts[v] += 1
            if all(d >= k for d in counts.values()):
                retained.update(selected)
    return set(vertices) - retained


def reference(k, edges, half):
    vertices = sorted({v for edge in edges for v in edge})
    degree = {v: sum(v in edge for edge in edges) for v in vertices}
    singles = [losses(vertices, set(edges) - {edge}, k) for edge in edges]
    pair = {(e, f): losses(vertices, set(edges) - {edges[e], edges[f]}, k)
            for e, f in itertools.combinations(range(len(edges)), 2)}
    summaries = {}
    for planid, model, scale, seed, percent in PLANS:
        weights = []
        for i, (u, v) in enumerate(edges):
            if model == 'inverse':
                w = max(1, scale // (degree[u] + degree[v]))
            elif model == 'skew':
                z = splitmix(i ^ (seed << 32)) % 1000
                w = 256 if z < 10 else 16 if z < 100 else 1
            else:
                w = 1
            weights.append(w if percent == 100 or (percent == 50 and i in half) else 0)
        rows = []
        for v in vertices:
            a = sum(w for w, fell in zip(weights, singles) if v in fell)
            b = sum(weights[e] * weights[f] for (e, f), lost in pair.items()
                    if v in lost and v not in singles[e] and v not in singles[f])
            total = sum(weights[e] * weights[f] for (e, f), lost in pair.items() if v in lost)
            rows.append([v, degree[v], a, b, total])
        summaries[planid] = rows
    return pair, summaries


def read_rows(p):
    with p.open() as f:
        rows = csv.reader(f)
        assert next(rows) == ['vertex', 'd_core', 'a_single', 'b_union_correction', 'all_pair_losses']
        return [[int(n) for n in row] for row in rows]


def invoke(argv, env=None):
    return subprocess.run([str(s) for s in argv], env=env, capture_output=True, text=True, check=True).stdout


def run(args):
    receipts = {}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        binary = root / 'enumerate_point'
        invoke(['g++', '-std=c++20', '-O2', '-I', args.factor_include,
                Path(__file__).with_name('enumerate_point.cpp'), '-o', binary, '-lcrypto'])
        for name, (k, edges) in FIXTURES.items():
            case = root / name
            case.mkdir()
            graph = case / 'graph.u32'
            graph.write_bytes(b''.join(struct.pack('<II', *edge) for edge in edges))
            half = list(map(int, invoke([binary, '--bank', len(edges), len(edges)//2]).splitlines()))
            pairs, expected = reference(k, edges, half)
            index = case / 'index'
            invoke([args.exporter, graph, k, 0, 71, 'indexstar', 1], dict(os.environ, PAIRCORE_FACTORS=str(index)))
            decoded = {}
            for line in invoke([binary, index]).splitlines():
                e, f, *vertices = map(int, line.split(','))
                assert vertices == sorted(set(vertices))
                decoded[e, f] = set(vertices)
            assert pairs == decoded
            residual_modes = [('cooccurrence', args.residual, 'residual'), ('complete', args.residual, 'complete'),
                              ('length_bound', args.residual_guarded, 'residual')]
            for variant, executable, mode in residual_modes:
                for bank_size, label in [(0, 'unit'), (len(half), 'half')]:
                    row_path = case / (variant + '-' + label + '.csv')
                    invoke([executable, graph, k, bank_size, 71, mode, 1], dict(os.environ, PAIRCORE_NODES=str(row_path)))
                    assert read_rows(row_path) == expected[label]
            invalid = subprocess.run([str(x) for x in [args.exporter, graph, k, len(half), 71, 'indexstar', 1]],
                                     env=dict(os.environ, PAIRCORE_FACTORS=str(case/'invalid-bank')),
                                     capture_output=True, text=True)
            assert invalid.returncode != 0
            plans = case / 'plans.txt'
            plans.write_text(''.join(f'{planid} {model} {scale} {seed} {percent}\n' for planid, model, scale, seed, percent in PLANS))
            for mode, source in [('resident', index), ('direct', graph)]:
                folder = case / mode
                invoke([args.weighted, mode, source, k, plans, folder])
                for model, rows in expected.items():
                    assert read_rows(folder / (model + '.csv')) == rows
            receipts[name] = dict(k=k, edge_order=edges, complete_point_pairs=len(decoded),
                                  rejected_invalid_pairs=2, rejected_partial_export=True, half_bank=half, residual_modes=[v for v, _, _ in residual_modes],
                                  weighted_modes=['resident', 'direct'], verified_rows=expected)
    receipt = dict(oracle='union of all induced vertex subsets of minimum degree >= k',fixtures=receipts)
    args.out.write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ['exporter','residual','residual-guarded','weighted','factor-include','out']:
        parser.add_argument('--'+arg, type=Path, required=True)
    run(parser.parse_args())
