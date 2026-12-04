"""Collect observed qualification artifacts; fail closed on stable release promotion."""
import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import xml.etree.ElementTree as ET


SPEC_PATH="docs/AetherCosmos-Master-Implementation-Handoff.md"
SPEC_BLOB="4e49f0fb1b1ed5137f2bd49da3b3cbc82ffaed62"
REQUIRED={"junit.xml","qualification.json","decoded-frame-checks.json","viewport-timing.json",
          "licenses.json","installed.txt","wheelhouse.json","tested-revision.txt"}
REQUIRED|={f"studio-{name}-scale-{scale}.png"
           for name in ("inclined-orbit","binary-star","step-convergence","sun-horizon")
           for scale in ("1","1.5")}


def git(*args):
    return subprocess.check_output(["git",*args],text=True).strip()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def collect(root,revision):
    if (root/"tested-revision.txt").read_text(encoding="utf-8").strip()!=revision:
        raise ValueError("stale qualification revision")
    if git("rev-parse","HEAD:"+SPEC_PATH)!=SPEC_BLOB or subprocess.run(["git","diff","--quiet","HEAD","--",SPEC_PATH]).returncode!=0:
        raise ValueError("master specification modified")
    missing=REQUIRED-{p.name for p in root.iterdir() if p.is_file()}
    if missing:
        raise ValueError(f"missing artifacts: {sorted(missing)}")
    tests=ET.parse(root/"junit.xml").findall(".//testcase")
    if not tests or any(c.find("failure") is not None or c.find("error") is not None or
                        c.find("skipped") is not None for c in tests):
        raise ValueError("test evidence incomplete or failed")
    names=[f"{c.attrib.get('classname')}.{c.attrib.get('name')}" for c in tests]
    if len(set(names))!=len(names):
        raise ValueError("duplicate test identities")
    media=read(root/"qualification.json")
    if (media["frames"],media["width"],media["height"])!=(360,1920,1080) or abs(media["duration_s"]-12)>=1/30:
        raise ValueError("video evidence differs from contract")
    checks=read(root/"decoded-frame-checks.json")
    if [x["frame"] for x in checks]!=[0,180,359] or any(x["median_marker_color_error"]>=x["threshold"] for x in checks):
        raise ValueError("decoded-frame evidence failed")
    timing=read(root/"viewport-timing.json")
    if timing["body_count"]!=16 or timing["trail_limit"]!=2000 or len(timing["frame_ms"])!=60 or max(timing["actual_vertices"])!=2000 or min(timing["actual_vertices"])<1984:
        raise ValueError("viewport workload drift")
    return {"schema":1,"checkout_revision":revision,"head_revision":os.environ.get("AETHER_HEAD_SHA",revision),
            "spec_blob":SPEC_BLOB,"version":version("aethercosmos"),
            "host":platform.platform(),"python":platform.python_version(),
            "run_id":os.environ.get("GITHUB_RUN_ID"),"tests":names,"test_count":len(names),
            "media":media,"viewport":timing,
            "artifacts":{name:digest(root/name) for name in sorted(REQUIRED)},
            "status":"CI_OBSERVED_NOT_ATOMIC_SIGNOFF"}


def validate_signoff(ledger,signoff,revision,artifact_root=None):
    """Manual independent review is a separate evidence input; no inferred PASS."""
    if signoff.get("revision")!=revision or signoff.get("spec_blob")!=SPEC_BLOB:
        raise ValueError("stale signoff or specification")
    expected={a["id"] for g in ledger["groups"] for a in g["acceptance_atoms"]}
    rows=signoff.get("atoms",[])
    ids=[a.get("id") for a in rows]
    if len(ids)!=len(set(ids)) or set(ids)!=expected:
        raise ValueError("missing, duplicate or unexpected atomic requirements")
    def verify_evidence(e):
        if e.get("revision")!=revision or not e.get("observation"):
            return False
        checksum=e.get("artifact_sha256")
        if not isinstance(checksum,str) or len(checksum)!=64 or any(c not in "0123456789abcdef" for c in checksum):
            return False
        if artifact_root is not None:
            path=Path(e.get("artifact",""))
            if path.is_absolute() or ".." in path.parts or not path.parts:
                return False
            root=Path(artifact_root).resolve()
            target=(root/path).resolve()
            if not target.is_relative_to(root) or not target.is_file() or digest(target)!=checksum:
                return False
        return True
    for a in rows:
        if a.get("status")!="VERIFIED" or not a.get("reviewer") or not a.get("evidence"):
            raise ValueError(f"unverified requirement {a.get('id')}")
        if not all(verify_evidence(e) for e in a["evidence"]):
            raise ValueError(f"stale or absent evidence {a.get('id')}")
    if not signoff.get("reference_desktop_report") or not signoff.get("independent_review_report"):
        raise ValueError("missing reference desktop or independent review")
    if artifact_root is not None:
        for name in ("reference_desktop_report","independent_review_report"):
            entry=signoff[name]
            if not isinstance(entry,dict) or not verify_evidence(entry):
                raise ValueError(f"invalid or missing actual {name}")
    return True


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,default=Path("qualification"))
    parser.add_argument("--signoff",type=Path)
    parser.add_argument("--artifact-root",type=Path)
    args=parser.parse_args()
    revision=git("rev-parse","HEAD")
    if args.signoff:
        if args.artifact_root is None:
            parser.error("--signoff requires --artifact-root with actual reviewed evidence bytes")
        validate_signoff(read(Path("evidence/stable/contracts.json")),read(args.signoff),revision,args.artifact_root)
        print("Atomic signoff structurally complete; inspect actual evidence before release.")
    else:
        report=collect(args.root,revision)
        (args.root/"stable-evidence.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        print(json.dumps({"revision":revision,"test_count":report["test_count"],"status":report["status"]}))


if __name__=="__main__":
    main()
