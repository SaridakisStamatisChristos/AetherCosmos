"""Versioned, local-only ecosystem exchange envelopes."""
from pathlib import Path
import os
import tempfile

import numpy as np

from .bundle import save_bundle,load_bundle,sha,check_cancel
from .errors import ValidationError
from .models import Frame,canonical,digest,strict_loads
from .storage import atomic_write,checked_path


def trajectory_envelope(run):
    from . import __version__
    return {"schema":"aether.trajectory.v1","producer":"aethercosmos",
        "producer_version":__version__,"run_id":run.run_id,"run_hash":run.content_hash,
        "project_hash":run.project.physics_hash,"status":run.status,
        "frame":run.project.data["frame"],"epoch":run.project.data["epoch"],
        "units":{"position":"m","velocity":"m/s","time":"s"},
        "body_ids":list(run.body_ids),"samples":len(run.time_s),
        "time_s":run.time_s.tolist(),"interpolation":"linear display only; no extrapolation",
        "event_sides":"not supported in initial release","events":run.events,
        "position_type":run.project.frame.position_type,
        "velocity_available":run.velocity_m_s is not None}


def export_exchange(run,destination,*,cancel_token=None):
    target=checked_path(destination)
    check_cancel(cancel_token)
    if target.exists():
        raise FileExistsError(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".exchange-",dir=target.parent) as tmp:
        stage=save_bundle(run,Path(tmp)/"run",cancel_token=cancel_token)
        envelope=trajectory_envelope(run)
        envelope["states_sha256"]=sha(stage/"states.npz")
        envelope["manifest_sha256"]=sha(stage/"manifest.json")
        atomic_write(stage/"exchange.json",canonical(envelope)+b"\n")
        load_exchange(stage)
        check_cancel(cancel_token)
        if target.exists():
            raise FileExistsError(target)
        os.rename(stage,target)
    return target


def load_exchange(path,expected_frame=None):
    root=Path(path)
    e=root/"exchange.json"
    if e.is_symlink() or e.stat().st_size>32_000_000:
        raise ValidationError("exchange","path","unsafe manifest")
    raw=strict_loads(e.read_text(encoding="utf-8"),max_bytes=32_000_000)
    if not isinstance(raw,dict) or raw.get("schema")!="aether.trajectory.v1" or raw.get("units")!={"position":"m","velocity":"m/s","time":"s"}:
        raise ValidationError("exchange","schema","incompatible schema or units")
    r=load_bundle(root)
    expected=trajectory_envelope(r)
    for key,value in expected.items():
        # The schema is unchanged; preserve compatibility with the earlier development producer.
        if key=="producer_version" and raw.get(key) in ("0.1.0.dev0",value):
            continue
        if raw.get(key)!=value:
            raise ValidationError("exchange."+key,"identity","inconsistent exchange envelope")
    if raw.get("states_sha256")!=sha(root/"states.npz") or raw.get("manifest_sha256")!=sha(root/"manifest.json"):
        raise ValidationError("exchange","checksum","artifact mismatch")
    if expected_frame is not None:
        frame=expected_frame if isinstance(expected_frame,Frame) else Frame.parse(expected_frame)
        frame.require_compatible(r.project.frame)
    return r


def grid_envelope(rows,experiment,seed):
    if not isinstance(rows,list) or any("status" not in row or "parameters" not in row for row in rows):
        raise ValidationError("grid","rows","status and parameters required for every row")
    out={"schema":"aether.grid.sweep.v1","experiment":experiment,"seed":seed,"rows":rows}
    out["sha256"]=digest(out)
    return out


def math_descriptor(mu,radius):
    if not np.isfinite([mu,radius]).all() or mu<=0 or radius<=0:
        raise ValidationError("formula","domain","positive mu and radius required")
    return {"schema":"aether.math.descriptor.v1","expression":"T = 2*pi*sqrt(r^3/mu)",
            "symbols":{"T":"s","r":"m","mu":"m^3/s^2"},
            "domain":"r>0, mu>0; isolated circular relative orbit",
            "parameters":{"r":float(radius),"mu":float(mu)},
            "value_s":float(2*np.pi*np.sqrt(radius**3/mu))}


def physics_initial_state(run,index=0):
    if run.project.data["mode"]!="dynamics" or run.project.frame.position_type!="geometric" or run.velocity_m_s is None:
        raise ValidationError("physics","mode","inertial dynamics state required")
    if type(index) is not int or not 0<=index<len(run.time_s):
        raise ValidationError("physics","sample","invalid index")
    return {"schema":"aether.physics.initial.v1","frame":run.project.data["frame"],
        "epoch":run.project.data["epoch"],"elapsed_s":float(run.time_s[index]),
        "units":{"position":"m","velocity":"m/s","mass":"kg","radius":"m"},
        "model":run.project.data["model"],"contact":"terminal",
        "bodies":[{"id":b.id,"mass_kg":b.mass_kg,"radius_m":b.radius_m,
          "position_m":run.position_m[index,j].tolist(),"velocity_m_s":run.velocity_m_s[index,j].tolist()}
          for j,b in enumerate(run.project.bodies)],"source_hash":run.content_hash}


def scholar_report(run):
    p=run.project.data
    return {"schema":"aether.scholar.reproducibility.v1","project":p,
            "project_hash":run.project.physics_hash,"run_hash":run.content_hash,
            "status":run.status,"model_provenance":p.get("provenance",{}),
            "solver":p.get("solver"),"metadata":run.metadata,"warnings":run.warnings,
            "command":"aethercosmos simulate project.json --out reproduced",
            "expected_vs_measured":"Model expectations are not measurements. Diagnostics are actual run outputs."}
