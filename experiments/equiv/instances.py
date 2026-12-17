#!/usr/bin/env python3
"""Generate the finite systems. With a source tree, compare the complete byte stream."""
import ast
from hashlib import sha256
from io import StringIO
from itertools import product
from pathlib import Path
import random
import sys

stream = StringIO()
def emit(clauses, n, m):
    fields = [n, m, len(clauses)]
    for owner, tau, ids in clauses:
        fields.extend((owner, tau, len(ids)))
        for inputs, rows in ids:
            fields.extend((inputs, rows))
    print(*fields, file=stream)

rng = random.Random(7117)
def choose(n):
    return sum(1 << x for x in rng.sample(range(n), rng.randint(0, min(n, 3))))

for facts in product(range(4), repeat=2):
    for rows in product(range(2), repeat=2):
        for t in (1, 2):
            emit([(0, t, list(zip(facts, rows)))], 1, 2)
for _ in range(4000):
    n, m = rng.randint(2, 5), rng.randint(3, 6)
    needs = []
    for r in range(n):
        for _ in range(rng.randint(0, 2)):
            size = rng.randint(1, 5)
            body = [(choose(m), choose(n)) for _ in range(size)]
            needs.append((r, rng.randint(1, min(3, size)), body))
    emit(needs, n, m)

data = stream.getvalue().encode()
if sha256(data).hexdigest() != "427eba5b7c11d2c6b476cfa0fe0d14e55e888578b6ae8dcb430578b527df995e":
    raise RuntimeError("finite-system generator differs")
if len(sys.argv) > 1:
    source = Path(sys.argv[1]) / "validation/scripts/logic.py"
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != "7af520b87dc6733e4b885544bcb9cb1202137ef7f677ac5214533b94ec5a860f":
        raise RuntimeError("unexpected source")
    syntax = ast.parse(raw)
    subset = []
    for st in syntax.body:
        if isinstance(st, ast.FunctionDef) and st.name == "check":
            continue
        if isinstance(st, ast.For) and isinstance(st.target, ast.Name) and st.target.id == "truth":
            break
        subset.append(st)
    stream = StringIO()
    exec(compile(ast.Module(body=subset, type_ignores=[]), "instances", "exec"), {"check": emit})
    if data != stream.getvalue().encode():
        raise RuntimeError("input stream replay")
sys.stdout.buffer.write(data)
