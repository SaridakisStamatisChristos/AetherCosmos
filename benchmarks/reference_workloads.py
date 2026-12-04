"""Measure the remaining initial release workloads without claiming reference-PC equivalence."""
import json
import os
import platform
import statistics
import subprocess
import sys
import time

from aethercosmos import simulate
from aethercosmos.experiments import build_experiment


def main():
    def doctor():
        p=subprocess.run([sys.executable,"-m","aethercosmos.cli","doctor","--json"],
                         check=True,capture_output=True,timeout=60)
        result=json.loads(p.stdout)
        return {"status":"completed","installed_capabilities":result["dependencies"]}

    def run_project(project):
        result=simulate(project)
        return {"status":result.status,"samples":len(result.time_s),
                "accepted_steps":result.metadata.get("accepted_steps"),
                "force_evaluations":result.metadata.get("force_evaluations"),
                "hash":result.content_hash}

    projects={
        "adaptive-circular-1024":build_experiment("circular-orbit",{"steps":1023}),
        "eccentric-0.6":build_experiment("eccentric-orbit",{"steps":1023}),
        "builtin-ephemeris-1000":build_experiment("earth-moon",{"samples":1000}),
        "massless-long-horizon":build_experiment("circular-orbit",{"solver":"verlet","steps":1024,"periods":20}),
    }
    contact=build_experiment("circular-orbit",{"steps":64}).data
    radius=contact["bodies"][1]["position_m"][0]
    contact["bodies"][0]["radius_m"]=radius*.5
    contact["bodies"][1]["velocity_m_s"]=[0.,0.,0.]
    projects["radial-contact"]=contact
    jobs=[("doctor",doctor,3.,"completed",None)]
    for name,p in projects.items():
        limit={"adaptive-circular-1024":1.,"builtin-ephemeris-1000":5.}.get(name)
        samples={"adaptive-circular-1024":1024,"builtin-ephemeris-1000":1000}.get(name)
        jobs.append((name,lambda p=p:run_project(p),limit,
                     "event_stopped" if name=="radial-contact" else "completed",samples))
    rows=[]
    for name,fn,limit,status,samples in jobs:
        for _ in range(2):
            fn()
        reps=[]
        for _ in range(5):
            start=time.perf_counter()
            result=fn()
            elapsed=time.perf_counter()-start
            if result["status"]!=status or (samples is not None and result.get("samples")!=samples):
                raise RuntimeError(f"workload contract failed: {name}: {result}")
            reps.append({"seconds":elapsed,**result})
        median=statistics.median(r["seconds"] for r in reps)
        rows.append({"workload":name,"records":reps,"median_seconds":median,
                     "target_seconds":limit,"target_met":None if limit is None else median<=limit})
    print(json.dumps({"revision":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
                      "platform":platform.platform(),"python":platform.python_version(),
                      "logical_cpus":os.cpu_count(),"processor":platform.processor(),
                      "blas_threads":{k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")},
                      "warmups":2,"repetitions":5,"hosted_ci":bool(os.environ.get("GITHUB_ACTIONS")),
                      "rows":rows},indent=2))


if __name__=="__main__":
    main()
