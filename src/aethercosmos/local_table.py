"""Explicit geometric ephemeris table import; no extrapolation."""
import csv
from dataclasses import dataclass

import numpy as np

from .bundle import sha
from .errors import ValidationError
from .models import Epoch, Frame, strict_loads, validate_project
from .result import readonly
from .storage import checked_path
from .units import convert, G


@dataclass(frozen=True)
class LocalTable:
    time_s: np.ndarray
    position_m: np.ndarray
    velocity_m_s: np.ndarray | None
    target: str
    epoch: Epoch
    frame: Frame
    source: str
    source_sha256: str

    def interpolate(self,times):
        t=np.asarray(times,dtype=float)
        if t.ndim!=1 or not np.isfinite(t).all() or np.any(t<self.time_s[0]) or np.any(t>self.time_s[-1]):
            raise ValidationError("table","extent","no extrapolation; finite times required")
        def interp(a):
            return readonly(np.column_stack([np.interp(t,self.time_s,a[:,k]) for k in range(3)]))
        return interp(self.position_m),interp(self.velocity_m_s) if self.velocity_m_s is not None else None


def load_table(csv_path,sidecar_path):
    p,s=checked_path(csv_path),checked_path(sidecar_path)
    if p.is_symlink() or s.is_symlink() or p.stat().st_size>64_000_000 or s.stat().st_size>2_000_000:
        raise ValidationError("table","budget","unsafe table path or size")
    raw=strict_loads(s.read_text(encoding="utf-8"))
    checksum=sha(p)
    if not isinstance(raw,dict) or raw.get("schema_version")!=1 or raw.get("sha256")!=checksum:
        raise ValidationError("table","checksum","schema or checksum mismatch")
    epoch=Epoch.parse(raw.get("epoch"))
    frame=Frame.parse(raw.get("frame"))
    if epoch.kind!="astronomical" or frame.position_type!="geometric" or frame.axes!="ICRS":
        raise ValidationError("table","frame","astronomical geometric ICRS table required")
    units=raw.get("units",{})
    if not isinstance(units,dict) or frame.origin not in {"ssb","sun","earth"}:
        raise ValidationError("table","descriptor","explicit supported origin and units required")
    ids=raw.get("target")
    source=raw.get("source")
    if not isinstance(ids,str) or not ids or not isinstance(source,str) or not source:
        raise ValidationError("table","source","target and source required")
    with p.open(encoding="utf-8",newline="") as f:
        reader=csv.reader(f)
        header=next(reader,None)
        base=["time","x","y","z"]
        if header not in (base,base+["vx","vy","vz"]):
            raise ValidationError("table","header","expected time,x,y,z[,vx,vy,vz]")
        rows=[]
        for row in reader:
            if len(row)!=len(header) or len(rows)>=100000:
                raise ValidationError("table","size","row length or limit")
            try:
                rows.append([float(x) for x in row])
            except ValueError as exc:
                raise ValidationError("table","number","non-numeric row") from exc
    a=np.asarray(rows,dtype=float)
    if a.ndim!=2 or len(a)<2 or not np.isfinite(a).all() or np.any(np.diff(a[:,0])<=0):
        raise ValidationError("table","order","finite increasing samples required")
    for j,key in enumerate(["time","position","position","position","velocity","velocity","velocity"][:a.shape[1]]):
        target={"time":"s","position":"m","velocity":"m/s"}[key]
        factor=convert(1,units.get(key),target)
        with np.errstate(over="ignore",under="ignore",invalid="ignore"):
            before=a[:,j].copy()
            a[:,j]*=factor
        if not np.isfinite(a[:,j]).all() or np.any((before!=0)&(a[:,j]==0)):
            raise ValidationError("table","conversion","unit conversion loses finite magnitude")
    if np.any(np.diff(a[:,0])<=0):
        raise ValidationError("table","order","converted times must increase")
    return LocalTable(readonly(a[:,0]),readonly(a[:,1:4]),readonly(a[:,4:7]) if a.shape[1]==7 else None,
                      ids,epoch,frame,source,checksum)


def initial_project(table,elapsed_s,*,source_mass_kg,target_mass_kg,solver):
    if table.velocity_m_s is None:
        raise ValidationError("table","velocity","model initialization requires velocity")
    if table.frame.origin not in {"sun","earth"}:
        raise ValidationError("table","origin","source-centered table required")
    r,v=table.interpolate([elapsed_s])
    from dataclasses import asdict
    from .astronomy import parse_epoch, _dependencies
    _,_,TimeDelta,_=_dependencies()
    epoch=parse_epoch(table.epoch).tdb+TimeDelta(elapsed_s,format="sec",scale="tdb")
    return validate_project({"schema_version":1,"project_id":"derived-"+table.target,"title":"Derived simulated model",
        "mode":"dynamics","model":{"kind":"newtonian_point_mass","G":G},
        "epoch":{"kind":"astronomical","scale":"tdb","jd1":float(epoch.jd1),"jd2":float(epoch.jd2)},
        "frame":asdict(table.frame),"solver":solver,
        "bodies":[{"id":"source","name":table.frame.origin,"mass_kg":source_mass_kg,"radius_m":0,
                  "position_m":[0,0,0],"velocity_m_s":[0,0,0]},
                  {"id":"target","name":table.target,"mass_kg":target_mass_kg,"radius_m":0,
                  "position_m":r[0].tolist(),"velocity_m_s":v[0].tolist()}],
        "provenance":{"origin":"derived-dynamics-not-ephemeris","parent_sha256":table.source_sha256,
                      "source":table.source,"interpolation":"linear samples"}})
