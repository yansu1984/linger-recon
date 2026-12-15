import os,re,sys
pat=[r"func main\(",r"if __name__ *== *['\"]__main__['\"]",r"\bapp\.listen\(",r"createServer\(",
 r"@(Get|Post|Put|Delete)Mapping",r"\.(get|post|put|delete)\(['\"]/",r"fn main\(",r"public static void main",
 r"argparse|click\.command|cobra\.Command|commander",r"\"bin\"\s*:"]
rx=re.compile("|".join(pat))
skip={".git","node_modules","vendor","dist","build","target",".venv","__pycache__"}
out=[]
for d,ds,fs in os.walk("."):
    ds[:]=[x for x in ds if x not in skip]
    for f in fs:
        p=os.path.join(d,f)
        try:
            for i,l in enumerate(open(p,errors="ignore"),1):
                if rx.search(l): out.append(f"{p}:{i}: {l.strip()[:120]}")
        except Exception: pass
os.makedirs("research",exist_ok=True)
open("research/02_entry_points.md","w").write("# Entry point candidates\n\n"+"\n".join(out[:500]))
print(len(out),"candidates")
