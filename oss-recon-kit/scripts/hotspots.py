import subprocess,argparse,collections,csv,os
a=argparse.ArgumentParser();a.add_argument("--since",type=int,default=180);a.add_argument("--top",type=int,default=40)
a.add_argument("--out",default="research/03_hotspots.md");a.add_argument("--csv",default="research/03_hotspots.csv");g=a.parse_args()
log=subprocess.run(["git","log",f"--since={g.since} days ago","--name-only","--pretty=format:@@%an"],capture_output=True,text=True).stdout
churn=collections.Counter();auth=collections.defaultdict(set);cur=None
for l in log.splitlines():
    if l.startswith("@@"):cur=l[2:]
    elif l.strip():churn[l]+=1;auth[l].add(cur)
rows=[]
for f,c in churn.items():
    if not os.path.isfile(f):continue
    try:loc=sum(1 for _ in open(f,errors="ignore"))
    except Exception:continue
    rows.append((f,c,loc,len(auth[f]),round(c*(loc**0.5)*(1+0.1*len(auth[f])),1)))
rows.sort(key=lambda r:-r[4]);rows=rows[:g.top]
os.makedirs(os.path.dirname(g.out) or ".",exist_ok=True)
csv.writer(open(g.csv,"w",newline="")).writerows([("file","commits","loc","authors","score")]+rows)
with open(g.out,"w") as o:
    o.write(f"# Hotspots (last {g.since}d)\n\n| file | commits | loc | authors | score |\n|---|---|---|---|---|\n")
    for r in rows:o.write("| "+" | ".join(map(str,r))+" |\n")
    o.write("\n## 应深读清单(≤5)\n\n## 可忽略清单\n")
print("done",len(rows))
