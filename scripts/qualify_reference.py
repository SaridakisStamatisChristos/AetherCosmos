"""Run the actual native desktop and CPU qualification on an operator's reference PC.

Operator hardware details are explicitly labeled declarations; measured timings
and Qt platform are observed. Nothing is uploaded or merged automatically.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--cpu",required=True)
    parser.add_argument("--physical-cores",type=int,required=True)
    parser.add_argument("--ram-gib",type=float,required=True)
    parser.add_argument("--power-policy",required=True)
    parser.add_argument("--display",required=True,help="resolution, refresh rate and desktop scaling")
    args=parser.parse_args()
    if args.physical_cores<1 or args.ram_gib<=0:
        parser.error("positive reference hardware dimensions required")
    if os.environ.get("GITHUB_ACTIONS"):
        parser.error("reference qualification must be run on the actual desktop, not hosted CI")
    root=args.out.resolve()
    root.mkdir(parents=True,exist_ok=False)
    env=dict(os.environ,AETHER_QUALIFICATION_DIR=str(root),OPENBLAS_NUM_THREADS="1",
             OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
    env.pop("QT_QPA_PLATFORM",None)
    revision=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    if subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],text=True).strip():
        raise RuntimeError("tracked files differ from qualification revision")
    commands=[]
    def execute(module,filename,*argv,extra=None):
        cmd=[sys.executable,"-m",module,*argv]
        with (root/filename).open("w",encoding="utf-8") as log:
            p=subprocess.run(cmd,env={**env,**(extra or {})},stdout=log,stderr=subprocess.STDOUT,
                             timeout=1800)
        commands.append({"module":module,"argv":argv,"log":filename,"returncode":p.returncode})
        if p.returncode:
            raise RuntimeError(f"qualification failed: {filename}")
    execute("pytest","pytest.log","-q","--junitxml="+str(root/"junit.xml"),
            extra={"QT_QPA_PLATFORM":"offscreen"})
    for scale in ("1","1.5"):
        execute("scripts.qualify_ui",f"desktop-{scale}.log",extra={"QT_SCALE_FACTOR":scale})
    timing=json.loads((root/"viewport-timing.json").read_text(encoding="utf-8"))
    if timing["qt_platform"] in {"offscreen","minimal"} or timing["hosted_runner_not_reference_laptop"]:
        raise RuntimeError("no native desktop qualification observed")
    execute("benchmarks.run","nbody.json","--bodies","2","8","32","128","256","--warmups","2","--repetitions","5")
    execute("benchmarks.scene","scene.json")
    execute("benchmarks.reference_workloads","reference-workloads.json")
    execute("scripts.verify_offline","offline.log")
    artifacts={}
    for path in sorted(root.iterdir()):
        if path.is_file():
            with path.open("rb") as f:
                artifacts[path.name]=hashlib.file_digest(f,"sha256").hexdigest()
    report={"revision":revision,"platform":platform.platform(),"python":platform.python_version(),
            "logical_cpus":os.cpu_count(),"operator_declared_hardware":{"cpu":args.cpu,
            "physical_cores":args.physical_cores,"ram_gib":args.ram_gib,"power_policy":args.power_policy,
            "display":args.display},"commands":commands,"artifact_sha256":artifacts,
            "viewport_target_met":timing["median_fps"]>=30 and timing["p95_ms"]<=50,
            "ui_latency_target_met":timing["full_update_p95_ms"]<=100,
            "status":"MEASURED_AWAITING_INDEPENDENT_VISUAL_REVIEW"}
    (root/"reference-desktop-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
