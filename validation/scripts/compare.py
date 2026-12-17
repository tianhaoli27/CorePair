"""Compare deterministic fields only. Timings, confidence intervals on time and RSS can change."""
from pathlib import Path as P
import sys,csv
for t,fields in [('D_cells','case rule rep exe n m active groups Q AA AS SS digest bank_hash total acted scheduled'),('N','g k b mode replay Q B digest'),('A','g k requested mode hash phash'),('B_census','case n m P Q K hidden B digest'),('B_scores','case method budget q disc hL1 recall nonzero mass rbo'),('V','case method pct q disc hL1 recall below'),('C','g k bank batch mode hash phash keys interacting replay excess')]:
 def rec(folder):
  f=P(folder)/'results/processed'/(t+'.csv')
  return sorted(tuple(z[i] for i in fields.split()) for z in csv.DictReader(f.open()))
 assert rec(sys.argv[1])==rec(sys.argv[2]),t
 print('same deterministic values',t)
