from paired_controls import *
f=(R/'V.jsonl').open('w')
for g,k in [('astro',10),('amazon',5),('dblp',10),('pokec',8),('pokec',24),('livejournal',8)]:
 run(f,'cv',g,k,0,-1,'suite',[path(g),str(k),'-1','suite'])
