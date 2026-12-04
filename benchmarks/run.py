"""Repeatable actual timing; no benchmark superiority or target-pass claim."""
import argparse
import json
from importlib.metadata import version
import platform
import statistics
import time

import numpy as np

from aethercosmos.experiments import build_experiment
from aethercosmos.sdk import simulate


def workload(n,seed):
    rng=np.random.default_rng(seed)
    p=build_experiment("circular-orbit",{"solver":"verlet","steps":1000}).data
    p["solver"].update(duration_s=1000.,step_s=1.,steps_per_sample=10,max_steps=1001)
    bodies=p["bodies"][:1]
    for i in range(n-1):
        angle=2*np.pi*i/max(1,n-1)
        radius=1e7*(1+.1*rng.random())
        v=np.sqrt(p["model"]["G"]*bodies[0]["mass_kg"]/radius)
        bodies.append({"id":f"planet-{i:04d}","name":f"body {i}","mass_kg":1e14,"radius_m":0,
            "position_m":[radius*np.cos(angle),radius*np.sin(angle),0.],
            "velocity_m_s":[-v*np.sin(angle),v*np.cos(angle),0.]})
    p["bodies"]=bodies
    return p


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--bodies",nargs="+",type=int,default=[2,8,32])
    ap.add_argument("--seed",type=int,default=42)
    ap.add_argument("--warmups",type=int,default=2)
    ap.add_argument("--repetitions",type=int,default=5)
    args=ap.parse_args()
    if not 2<=args.warmups<=10 or not 5<=args.repetitions<=30 or any(not 2<=n<=256 for n in args.bodies):
        ap.error("benchmark requires 2..10 warmups, 5..30 repetitions, 2..256 bodies")
    rows=[]
    for n in args.bodies:
        p=workload(n,args.seed)
        for _ in range(args.warmups):
            simulate(p)
        records=[]
        for _ in range(args.repetitions):
            start=time.perf_counter()
            result=simulate(p)
            records.append({"seconds":time.perf_counter()-start,"status":result.status,
                "samples":len(result.time_s),"accepted_steps":result.metadata["accepted_steps"],
                "energy_scaled_error":max((d["energy_scaled_error"] for d in result.diagnostics),default=None)})
        times=[r["seconds"] for r in records]
        rows.append({"bodies":n,"records":records,"median_seconds":statistics.median(times),
                     "min_seconds":min(times),"max_seconds":max(times),"all_completed":all(r["status"]=="completed" for r in records)})
    print(json.dumps({"platform":platform.platform(),"processor":platform.processor(),"python":platform.python_version(),
          "numpy":version("numpy"),"scipy":version("scipy"),"seed":args.seed,
          "warmups":args.warmups,"repetitions":args.repetitions,"rows":rows,
          "peak_rss":"not measured by this runner"},indent=2))


if __name__=="__main__":
    main()
