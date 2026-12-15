"""Cross-app import + cycle + fan-in analysis of dependency-cruiser JSON.

Usage: python3 research/05_graphs/analyze_cruise.py research/05_graphs/cruise-newline.json
"""
import json
import os
import sys
from collections import defaultdict

data = json.load(open(sys.argv[1]))
mods = [m for m in data["modules"] if "/" in m["source"]]

EXTS = ["", ".ts", ".tsx", ".mts", ".js", ".mjs", ".cjs", "/index.ts", "/index.tsx", "/index.mjs", "/index.js"]

def resolve_target(name, from_source):
    if name.startswith("@/"):
        cand = os.path.join("apps/web/src", name[2:])
        for e in EXTS:
            if os.path.isfile(cand + e):
                return cand + e
        return None
    return name if "/" in name else None

def app_of(source):
    parts = source.split("/")
    if parts[0] == "apps" and len(parts) > 1:
        return "apps/" + parts[1]
    if parts[0] == "packages" and len(parts) > 1:
        return "packages/" + parts[1]
    return None

edges = []          # (from, to) resolved file-level, repo-internal only
unresolved = []
cycles = set()
for m in mods:
    frm = m["source"]
    for dep in m["dependencies"]:
        to = dep.get("resolved") or dep.get("module")
        if dep.get("module") and dep["module"].startswith("@linger/"):
            to = dep["module"]
        if dep.get("cycle"):
            cycles.add(frm)
        if not to or to.startswith(("node:", "typescript")) or "." not in to and "/" not in to:
            continue
        if to.startswith("@linger/"):
            pkg = to[len("@linger/"):].split("/")[0]
            target = None
            for e in EXTS:
                cand = f"packages/{pkg}/src/{to[len('@linger/')+len(pkg):].strip('/') or 'index'}{e}"
                if os.path.isfile(cand):
                    target = cand
                    break
                cand2 = f"packages/{pkg}/{to[len('@linger/')+len(pkg):].strip('/')}{e}"
                if os.path.isfile(cand2):
                    target = cand2
                    break
                cand3 = f"apps/{pkg}/{to[len('@linger/')+len(pkg):].strip('/')}{e}"
                if os.path.isfile(cand3):
                    target = cand3
                    break
            if target:
                edges.append((frm, target))
            else:
                unresolved.append((frm, to))
            continue
        if to.startswith("@/"):
            target = resolve_target(to, frm)
            if target:
                edges.append((frm, target))
            else:
                unresolved.append((frm, to))
            continue
        if "/" in to and (to.startswith(("apps/", "packages/", "contracts/")) or to.startswith("../") or to.startswith("./")):
            if to.startswith(("../", "./")):
                base = os.path.normpath(os.path.join(os.path.dirname(frm), to))
                target = None
                for e in EXTS:
                    if os.path.isfile(base + e):
                        target = base + e
                        break
                if target is None:
                    unresolved.append((frm, to))
                    continue
            else:
                target = to
            edges.append((frm, target))

# 1. cross-app edges
cross = defaultdict(list)
for f, t in edges:
    af, at = app_of(f), app_of(t)
    if af and at and af != at and af.startswith("apps/") and at.startswith("apps/"):
        cross[(af, at)].append((f, t))
print("== cross-app file edges ==")
if not cross:
    print("(none)")
for (a, b), pairs in sorted(cross.items()):
    print(f"{a} -> {b}: {len(pairs)}")
    for f, t in pairs[:5]:
        print(f"   {f} -> {t}")

# 2. @linger/app-name imports (source reuse via package name)
pkgapp = defaultdict(list)
for m in mods:
    for dep in m["dependencies"]:
        mod = dep.get("module", "")
        if mod.startswith("@linger/"):
            name = mod[len("@linger/"):]
            if app_of(m["source"],) and app_of(m["source"]).startswith("apps/") and app_of(m["source"])[5:] != name:
                pkgapp[(app_of(m["source"]), name)].append(m["source"])
print("== @linger/<name> imports ==")
for (a, b), srcs in sorted(pkgapp.items()):
    print(f"{a} imports @linger/{b}: {len(srcs)} files, e.g. {srcs[:3]}")

# 3. cycles via Tarjan on resolved edges
graph = defaultdict(set)
nodes = set()
for f, t in edges:
    graph[f].add(t)
    nodes.add(f)
    nodes.add(t)
index = {}
low = {}
onstack = set()
stack = []
sccs = []
counter = [0]

def strongconnect(v):
    work = [(v, iter(graph[v]))]
    index[v] = low[v] = counter[0]
    counter[0] += 1
    stack.append(v)
    onstack.add(v)
    while work:
        node, it = work[-1]
        advanced = False
        for w in it:
            if w not in index:
                index[w] = low[w] = counter[0]
                counter[0] += 1
                stack.append(w)
                onstack.add(w)
                work.append((w, iter(graph[w])))
                advanced = True
                break
            elif w in onstack:
                low[node] = min(low[node], index[w])
        if not advanced:
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                comp = []
                while True:
                    w = stack.pop()
                    onstack.discard(w)
                    comp.append(w)
                    if w == node:
                        break
                if len(comp) > 1:
                    sccs.append(comp)

for v in list(nodes):
    if v not in index:
        strongconnect(v)
print(f"== cycles: {len(sccs)} SCCs ==")
for comp in sorted(sccs, key=len, reverse=True):
    apps = defaultdict(int)
    for n in comp:
        a = app_of(n)
        apps[a or "other"] += 1
    print(f"size {len(comp)}: {dict(apps)}")
    for n in comp[:6]:
        print("   ", n)

fan = defaultdict(int)
for _, t in edges:
    fan[t] += 1
print("== fan-in top 12 ==")
for n, c in sorted(fan.items(), key=lambda kv: -kv[1])[:12]:
    print(f"{c:4d} {n}")
print("unresolved sample:", unresolved[:8], "total", len(unresolved))
