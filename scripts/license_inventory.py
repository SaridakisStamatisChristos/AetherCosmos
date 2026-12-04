"""Inspect installed distributions and hash their actual license/notice files."""
import argparse
import hashlib
from importlib.metadata import distributions
import json
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    rows=[]
    for d in distributions():
        name=d.metadata.get("Name","unknown")
        files=[]
        for f in d.files or ():
            upper=str(f).upper()
            if "LICENSE" in upper or "COPYING" in upper or "NOTICE" in upper:
                path=d.locate_file(f)
                if path.is_file():
                    files.append({"path":str(f),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
        rows.append({"name":name,"version":d.version,"license_expression":d.metadata.get("License-Expression"),
                     "license":d.metadata.get("License"),"classifiers":d.metadata.get_all("Classifier") or [],
                     "notices":files})
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(sorted(rows,key=lambda x:x["name"].lower()),indent=2),encoding="utf-8")


if __name__=="__main__":
    main()
