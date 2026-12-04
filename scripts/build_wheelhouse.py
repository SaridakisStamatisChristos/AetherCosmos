import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("destination",type=Path)
    parser.add_argument("--core-only",action="store_true")
    args=parser.parse_args()
    if sys.version_info[:2] not in {(3,11),(3,12)}:
        parser.error("Python 3.11/3.12 required")
    root=Path(__file__).resolve().parents[1]
    osname="win" if sys.platform=="win32" else "linux"
    lock=root/"locks"/("core.txt" if args.core_only else f"{osname}-py{sys.version_info.major}{sys.version_info.minor}.txt")
    dest=args.destination.resolve()
    dest.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,"-m","pip","download","--only-binary=:all:","-r",str(lock),"-d",str(dest)],check=True)
    manifest={"platform":platform.platform(),"python":sys.version,"lock":lock.name,
        "files":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dest.glob("*.whl"))}}
    (dest/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print(json.dumps(manifest,indent=2))


if __name__=="__main__":
    main()
