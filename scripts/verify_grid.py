"""Reconstruct the observed median reversals and the two validation grids of Figure 8."""
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path

if not __debug__:
    raise SystemExit('Enable Python assertions')

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'recursive' / 'results'


def rows(name):
    with (DATA / (name + '.jsonl')).open() as stream:
        for line in stream:
            yield json.loads(line)


def timings(*files):
    """Keep chronological trials paired by graph, bank, cohort and repetition."""
    samples = defaultdict(dict)
    counts = {}
    fingerprints = {}
    for group in files:
        for row in rows(group):
            graph, k = row['graph'], row['bank']
            cohort, r = row.get('cohort', 0), row['rep']
            assert row['exit'] == 0 and row['view'] == 'nested'
            assert row['total'] == counts.setdefault(graph, row['total'])
            metric, = csv.DictReader(row['stdout'].splitlines())
            result = metric['rows'], metric['fingerprint']
            assert result == fingerprints.setdefault((graph, k), result)
            key = graph, k, cohort, row['mode']
            assert 0 <= r <= 7 and r not in samples[key]
            samples[key][r] = row['wall_ns']
    assert all(set(group) == set(range(8)) for group in samples.values())
    return counts, {k: [v[i] for i in range(1, 8)] for k, v in samples.items()}


def wins(x, y):
    return sum(a < b for a, b in zip(x, y, strict=True))


def bracket_check():
    n, samples = timings('density', 'density-extra')
    median = statistics.median
    signs = {}
    for b in rows('phase-brackets'):
        g, a, c = b['graph'], b['A'], b['B']
        if 'lower' not in b:
            continue
        ratios = []
        for label in ['lower', 'upper']:
            endpoint = b[label]
            k = endpoint['bank']
            x = samples[g, k, 0, a]
            y = samples[g, k, 0, c]
            rs = [u / v for u, v in zip(x, y, strict=True)]
            assert endpoint['percent'] == 100 * k / n[g]
            assert endpoint['A_wins'] == wins(x, y)
            assert endpoint['ratio_medians'] == median(x) / median(y)
            assert endpoint['paired_ratio_range'] == [min(rs), max(rs)]
            ratios.append(endpoint['ratio_medians'] < 1)
        assert ratios[0] != ratios[1]
        if a == 'ROLE' and c == 'IMPLICIT':
            signs[g] = [round(b[t]['percent'], 3) for t in ['lower', 'upper']]
    assert signs['epinions'] == [3.406, 3.453]
    print('Epinions median reversal (%):', signs['epinions'])


def cohort_check():
    for validation in [False, True]:
        phase = 'phase-validation' if validation else 'phase-confirm'
        n, samples = timings(phase)
        filename = phase + ('-metrics' if validation else '-medians')
        exhibit = {}
        for rec in rows(filename):
            g, k, c = rec['graph'], rec['bank'], rec.get('cohort', 0)
            assert rec['percent'] == 100 * k / n[g]
            assert (g, k, c) not in exhibit
            measures = rec['median_ms' if validation else 'ms']
            x = samples[g, k, c, 'ROLE']
            for mode in ['ROLE', 'IMPLICIT', 'WIDTH']:
                y = samples[g, k, c, mode]
                assert measures[mode] == statistics.median(y) / 1e6
                if mode != 'ROLE':
                    assert wins(x, y) == rec['role_wins'][mode]
            exhibit[g, k, c] = wins(samples[g, k, c, 'IMPLICIT'], x)
        assert len(exhibit) == (50 if validation else 12)
        assert len(samples) == len(exhibit) * 3
        if not validation:
            grid = sorted(k for g, k, _ in exhibit if g == 'epinions')
            faster = [statistics.median(samples['epinions', k, 0, 'ROLE']) <
                      statistics.median(samples['epinions', k, 0, 'IMPLICIT']) for k in grid]
            changes = sum(a != b for a, b in zip(faster, faster[1:]))
            assert changes > 1
            print('Epinions confirmation, changes of median order:', changes)

    limits = {r['graph']: r for r in rows('phase-envelope') if r['mode'] == 'IMPLICIT'}
    for g, targets in [('epinions', [5, 7.5, 10]), ('otc', [20, 25])]:
        ks = sorted({k for graph, k, _ in exhibit if graph == g})
        trailing = []
        for k in reversed(ks):
            if min(exhibit[g, k, c] for c in (1, 2)) < 6:
                break
            trailing.insert(0, k)
        assert trailing == [int(n[g] * pct / 100) for pct in targets]
        assert trailing[0] == limits[g]['competitor_from_edges']
        assert limits[g]['competitor_from_pct'] == 100 * trailing[0] / n[g]
        print(g, 'tested suffix (%), paired wins in each cohort:',
              [(t, [exhibit[g, k, c] for c in (1, 2)]) for t, k in zip(targets, trailing)])


if __name__ == '__main__':
    bracket_check()
    cohort_check()
