import argparse
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser()
    p.add_argument("wheelhouse",type=Path)
    root=p.parse_args().wheelhouse
    manifest=json.loads((root/"manifest.json").read_text(encoding="utf-8"))
    actual={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in root.glob("*.whl")}
    if not actual or manifest["files"]!=actual:
        raise SystemExit("wheelhouse hash or inventory mismatch")
    print(f"Verified {len(actual)} local wheels")


if __name__=="__main__":
    main()
