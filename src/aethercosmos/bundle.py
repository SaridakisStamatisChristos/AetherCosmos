import csv
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import zipfile

import numpy as np

from .errors import ValidationError
from .models import canonical, strict_loads, validate_project
from .result import RunResult
from .storage import checked_path


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def write_json(path, obj):
    Path(path).write_bytes(canonical(obj)+b"\n")


def check_cancel(token):
    if token is not None and token.cancelled:
        raise InterruptedError('bundle export cancelled')


def trajectory_csv(run,path,cancel_token=None):
    with Path(path).open("w",encoding="utf-8",newline="") as stream:
        writer=csv.writer(stream)
        header=["time_s","body_id","x_m","y_m","z_m"]
        if run.velocity_m_s is not None:
            header+=["vx_m_s","vy_m_s","vz_m_s"]
        writer.writerow(header)
        for k,t in enumerate(run.time_s):
            check_cancel(cancel_token)
            for j,body in enumerate(run.body_ids):
                row=[float(t),body,*map(float,run.position_m[k,j])]
                if run.velocity_m_s is not None:
                    row+=map(float,run.velocity_m_s[k,j])
                writer.writerow(row)


def save_bundle(run: RunResult, destination, *, cancel_token=None):
    check_cancel(cancel_token)
    target=checked_path(destination)
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".cosmos-",dir=target.parent))
    try:
        write_json(stage/"project.json",run.project.data)
        arrays={"time_s":run.time_s,"position_m":run.position_m,
                "body_ids":np.array(run.body_ids,dtype=str)}
        if run.velocity_m_s is not None:
            arrays["velocity_m_s"]=run.velocity_m_s
        np.savez(stage/"states.npz",**arrays)
        trajectory_csv(run,stage/"trajectory.csv",cancel_token)
        check_cancel(cancel_token)
        write_json(stage/"trajectory.csv.json",{"schema_version":1,
                   "frame":run.project.data["frame"],"epoch":run.project.data["epoch"],
                   "units":{"time":"s","position":"m","velocity":"m/s"},
                   "status":run.status,"content_hash":run.content_hash})
        write_json(stage/"events.json",run.events)
        write_json(stage/"warnings.json",run.warnings)
        write_json(stage/"metrics.json",run.metadata)
        with (stage/"diagnostics.csv").open("w",encoding="utf-8",newline="") as f:
            rows=run.diagnostics
            if rows:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        write_json(stage/"diagnostics.json",run.diagnostics)
        hashes={x.name:sha(x) for x in sorted(stage.iterdir())}
        write_json(stage/"manifest.json",{"schema_version":1,"run_id":run.run_id,
            "status":run.status,"physics_hash":run.project.physics_hash,
            "content_hash":run.content_hash,"body_ids":list(run.body_ids),
            "frame":run.project.data["frame"],"epoch":run.project.data["epoch"],
            "shape":list(run.position_m.shape),"files":hashes})
        (stage/"checksums.sha256").write_text("".join(f"{sha(x)}  {x.name}\n"
            for x in sorted(stage.iterdir())),encoding="utf-8")
        load_bundle(stage)
        check_cancel(cancel_token)
        if target.exists():
            raise FileExistsError(target)
        os.rename(stage,target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return target


def read_json(path, limit=32_000_000):
    p=Path(path)
    if p.is_symlink() or p.stat().st_size>limit:
        raise ValidationError(str(p),"budget","symlink or excessive file")
    # strict_loads has 2MB public input cap; diagnostics use bounded rows separately.
    return strict_loads(p.read_text(encoding="utf-8"),max_bytes=limit)


def load_bundle(path):
    root=checked_path(path)
    if root.is_symlink() or '..' in root.parts:
        raise ValidationError('bundle','path','unsafe root')
    manifest=read_json(root/"manifest.json")
    if not isinstance(manifest,dict):
        raise ValidationError('manifest','type','expected object')
    if manifest.get("schema_version")!=1 or not {"physics_hash","content_hash","shape","body_ids","status","run_id"}<=manifest.keys():
        raise ValidationError("manifest","version","unsupported schema")
    required={"project.json","states.npz","trajectory.csv","trajectory.csv.json",
              "events.json","warnings.json","metrics.json","diagnostics.csv","diagnostics.json"}
    hashes=manifest.get("files",{})
    if not isinstance(hashes,dict) or set(hashes)!=required or any(not isinstance(v,str) or len(v)!=64 for v in hashes.values()):
        raise ValidationError("manifest","files","unexpected or missing files")
    total=0
    for name,value in hashes.items():
        p=root/name
        if p.is_symlink() or not p.is_file():
            raise ValidationError(name,"path","not a regular local file")
        total+=p.stat().st_size
        if total>536870912 or sha(p)!=value:
            raise ValidationError(name,"checksum","size or checksum mismatch")
    checksum_file=root/"checksums.sha256"
    if checksum_file.is_symlink() or checksum_file.stat().st_size>8192:
        raise ValidationError("checksums","path","invalid checksum sidecar")
    expected="".join(f"{sha(root/name)}  {name}\n" for name in sorted(required|{"manifest.json"}))
    if checksum_file.read_text(encoding="utf-8")!=expected:
        raise ValidationError("checksums","identity","checksum sidecar disagrees with archive")
    project=validate_project(read_json(root/"project.json"))
    if manifest.get("frame")!=project.data["frame"] or manifest.get("epoch")!=project.data["epoch"]:
        raise ValidationError("manifest","frame","frame/epoch mismatch")
    if project.physics_hash!=manifest["physics_hash"]:
        raise ValidationError("manifest","hash","project identity mismatch")
    with zipfile.ZipFile(root/"states.npz") as z:
        if len(z.infolist()) not in {3,4} or sum(x.file_size for x in z.infolist())>268435456:
            raise ValidationError("states","budget","invalid NPZ archive size")
        names=[x.filename for x in z.infolist()]
        if not {"time_s.npy","position_m.npy","body_ids.npy"}<=set(names) or len(set(names))!=len(names) or not set(names)<={"time_s.npy","position_m.npy",
                "velocity_m_s.npy","body_ids.npy"}:
            raise ValidationError("states","keys","invalid archive members")
        # Inspect headers before allocating arrays.
        for member in names:
            with z.open(member) as f:
                version=np.lib.format.read_magic(f)
                if version==(1,0):
                    shape,_,dtype=np.lib.format.read_array_header_1_0(f)
                elif version==(2,0):
                    shape,_,dtype=np.lib.format.read_array_header_2_0(f)
                else:
                    raise ValidationError("states","dtype","unsupported NPY version")
                import math
                if dtype.hasobject or math.prod(shape)*dtype.itemsize>268435456:
                    raise ValidationError("states","budget","unsafe NPY header")
    with np.load(root/"states.npz",allow_pickle=False) as a:
        if a["body_ids"].dtype.kind!="U" or a["body_ids"].ndim!=1:
            raise ValidationError("states","ids","invalid body ID dtype")
        for key in ("time_s","position_m","velocity_m_s"):
            if key in a and a[key].dtype!=np.dtype("<f8"):
                raise ValidationError("states","dtype","expected little endian float64")
        run=RunResult.create(project,tuple(a["body_ids"].tolist()),a["time_s"],a["position_m"],
              a["velocity_m_s"] if "velocity_m_s" in a else None,manifest["status"],
              metadata=read_json(root/"metrics.json"),events=read_json(root/"events.json"),
              diagnostics=read_json(root/"diagnostics.json"),warnings=read_json(root/"warnings.json"),
              run_id=manifest["run_id"])
    side=read_json(root/"trajectory.csv.json")
    expected_side={"schema_version":1,"frame":project.data["frame"],"epoch":project.data["epoch"],
        "units":{"time":"s","position":"m","velocity":"m/s"},"status":run.status,"content_hash":run.content_hash}
    if side!=expected_side:
        raise ValidationError("trajectory.csv.json","identity","inconsistent sidecar")
    with (root/"trajectory.csv").open(encoding="utf-8",newline="") as stream:
        reader=csv.reader(stream)
        header=["time_s","body_id","x_m","y_m","z_m"]
        if run.velocity_m_s is not None:
            header+=["vx_m_s","vy_m_s","vz_m_s"]
        if next(reader,None)!=header:
            raise ValidationError("trajectory.csv","header","invalid columns")
        for k,t in enumerate(run.time_s):
            for j,body in enumerate(run.body_ids):
                row=next(reader,None)
                if row is None or len(row)!=len(header) or row[1]!=body:
                    raise ValidationError("trajectory.csv","shape","missing or incorrect sample")
                try:
                    values=[float(row[0]),*map(float,row[2:])]
                except ValueError as exc:
                    raise ValidationError("trajectory.csv","number","invalid value") from exc
                expected=[float(t),*run.position_m[k,j]]
                if run.velocity_m_s is not None:
                    expected+=list(run.velocity_m_s[k,j])
                if not np.array_equal(values,expected):
                    raise ValidationError("trajectory.csv","identity","CSV disagrees with states")
        if next(reader,None) is not None:
            raise ValidationError("trajectory.csv","shape","unexpected extra rows")
    # Reconcile the independently readable diagnostics table, not just its hash.
    with (root/"diagnostics.csv").open(encoding="utf-8",newline="") as stream:
        reader=csv.reader(stream)
        rows=run.diagnostics
        if rows:
            keys=list(rows[0])
            if next(reader,None)!=keys:
                raise ValidationError("diagnostics.csv","header","invalid diagnostic columns")
            for row in rows:
                expected=["" if row.get(key) is None else str(row[key]) for key in keys]
                if next(reader,None)!=expected:
                    raise ValidationError("diagnostics.csv","identity","diagnostic table disagrees with JSON")
        if next(reader,None) is not None:
            raise ValidationError("diagnostics.csv","shape","unexpected rows")
    if run.content_hash!=manifest["content_hash"] or list(run.position_m.shape)!=manifest["shape"] or list(run.body_ids)!=manifest["body_ids"]:
        raise ValidationError("manifest","identity","state identity mismatch")
    return run
