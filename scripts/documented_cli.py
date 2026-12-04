"""Exercise documented public commands using actual subprocesses and Unicode paths."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    with tempfile.TemporaryDirectory(prefix="Ω cosmos CLI ") as tmp:
        base=Path(tmp)
        def run(*args,code=0):
            p=subprocess.run([sys.executable,"-m","aethercosmos.cli",*map(str,args)],
                             capture_output=True,timeout=90)
            if p.returncode!=code:
                raise RuntimeError(f"{args}: exit {p.returncode}, {p.stderr!r}")
            return json.loads(p.stdout) if p.stdout.strip() else None
        assert run("doctor","--json")["qualification"]=="unverified"
        assert "physics_hash" in run("validate","examples/projects/circular.json")
        assert "circular-orbit" in run("experiments","list")
        bundle=base/"Ω orbit"
        r=run("experiment","inclined-orbit","--set","steps=32","--out",bundle)
        assert r["status"]=="completed"
        assert run("inspect",bundle,"--json")["run_hash"]==r["hash"]
        run("export",bundle,"--format","csv,npz,svg,png","--out",base/"figures")
        assert (base/"figures"/"figure.svg").is_file()
        report=run("render",bundle,"--mp4",base/"movie.mp4","--width","640","--height","360","--fps","6","--seconds","2")
        assert report["frames"]==12
        run("exchange",bundle,"--out",base/"exchange")
        assert (base/"exchange"/"exchange.json").is_file()
        assert run("ephemeris","--target","mars","--epoch","2025-01-01T00:00:00","--scale","utc","--center","sun","--out",base/"mars")["status"]=="completed"
        assert run("sky","--target","moon","--epoch","2025-01-01T00:00:00","--scale","utc","--lat","35","--lon","24","--height","0","--out",base/"moon")["status"]=="completed"
        assert run("sweep","circular-orbit","--grid",'{"radius_m":[10000000,20000000],"steps":[32]}',"--out",base/"sweep.json")["completed"]==2
        bad=base/"bad.json"
        bad.write_text('{"schema_version":999}')
        run("validate",bad,code=2)
    print("Documented CLI workflows completed; actual artifacts and exit codes verified.")


if __name__=="__main__":
    main()
