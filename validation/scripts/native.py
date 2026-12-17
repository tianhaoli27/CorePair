from paired_controls import *
# Additional experiment, never mixed into A/B. Restrict the simple frontier
# to <=10,000 groups by case design. Full Amazon compares the other routes.
f=(R/'N.jsonl').open('w')
for g,k,b in [('astro',50,0),('astro',10,0),('amazon',5,2048),('dblp',10,0),('amazon',5,0),('pokec',24,2048)]:
 modes=['A','B','front','touch']
 if g=='amazon' and b==0:modes.remove('front')
 for i in range(len(modes)):
  for m in modes[i:]+modes[:i]:run(f,'native',g,k,b,i,m,[path(g),str(k),str(b),m])

