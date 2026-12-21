"""Render the 3D hook frames for every vNN project: python3 hook3d/make_hooks.py [first] [last] -> 3 parallel node renderers."""
import json, glob, math, os, subprocess, sys, importlib.util as u, re
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
lo, hi = int(sys.argv[1]) if len(sys.argv) > 1 else 1, int(sys.argv[2]) if len(sys.argv) > 2 else 50
jobs = []
for p in sorted(glob.glob(os.path.join(root, "projects/v[0-9][0-9]_*"))):
    n = int(re.search(r"/v(\d\d)_", p).group(1))
    if not (lo <= n <= hi) or not os.path.exists(p + "/timings.json"):
        continue
    t = json.load(open(p + "/timings.json"))
    total = t["segments"][1][0]
    src = open(p + "/scenes.py").read()
    cfg = eval("dict(" + re.search(r"^CFG = dict\((.*)\)$", src, re.M).group(1).replace("dir=os.path.dirname(os.path.abspath(__file__)), ", "") + ")")
    jobs.append(dict(template=cfg["stunt"], params=cfg["params"], frames=int(math.ceil(total * 30)) + 6, total=total, out=p + "/hook3d", w=720, h=1280))
chunks = [jobs[i::3] for i in range(3)]
procs = []
for i, c in enumerate(chunks):
    if not c:
        continue
    f = f"/tmp/hookjobs_{i}.json"; json.dump(c, open(f, "w"))
    env = dict(os.environ, NODE_PATH=subprocess.check_output(["npm", "root", "-g"]).decode().strip())
    procs.append(subprocess.Popen(["node", os.path.join(here, "render2.js"), f], env=env, stdout=open(f"/tmp/hook_{i}.log", "w"), stderr=subprocess.STDOUT))
for p in procs:
    p.wait()
print("rendered", len(jobs))
