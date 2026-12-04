from dataclasses import dataclass
import hashlib
from functools import lru_cache
from importlib.resources import files
import json
from typing import Any

import numpy as np

from .errors import ValidationError
from .units import G, number


@lru_cache(maxsize=1)
def project_validator():
    from jsonschema import Draft202012Validator
    schema=json.loads(files("aethercosmos").joinpath("data/project-v1.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema)


def strict_loads(data: str, max_bytes: int = 2_000_000) -> Any:
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValidationError(k, "duplicate", "duplicate JSON key")
            result[k] = v
        return result

    def invalid(x):
        raise ValidationError("$", "finite", f"invalid constant {x}")

    def finite_float(value):
        x=float(value)
        if not np.isfinite(x):
            raise ValidationError('
        raise ValidationError("$", "budget", "JSON too large")
    try:
        return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid,parse_float=finite_float)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, ValidationError):
            raise
        raise ValidationError("$", "json", str(exc)) from exc


def canonical(obj) -> bytes:
    try:
        return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode("utf-8")
    except (ValueError, TypeError, RecursionError) as exc:
        raise ValidationError("$", "json", str(exc)) from exc


def digest(obj) -> str:
    return hashlib.sha256(canonical(obj)).hexdigest()


def vector(x, path, bound):
    if not isinstance(x, (list, tuple)) or len(x) != 3:
        raise ValidationError(path, "shape", "expected 3 components")
    return tuple(number(v, path, -bound, bound) for v in x)


def integer(x, path, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValidationError(path, "range", f"expected integer {low}..{high}")
    return x


def string(x, path):
    if not isinstance(x, str) or not x.strip() or len(x) > 256:
        raise ValidationError(path, "string", "expected nonempty bounded string")
    return x


@dataclass(frozen=True)
class Epoch:
    kind: str
    label: str | None = None
    scale: str | None = None
    iso: str | None = None
    jd1: float | None = None
    jd2: float | None = None

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw, dict):
            raise ValidationError("epoch", "type", "expected object")
        if raw.get("kind") == "synthetic":
            return cls("synthetic", label=string(raw.get("label"), "epoch.label"))
        if raw.get("kind") != "astronomical" or raw.get("scale") not in {"utc","tai","tt","tdb","ut1"}:
            raise ValidationError("epoch", "scale", "invalid epoch or time scale")
        if "iso" in raw and not ({"jd1","jd2"} & raw.keys()):
            return cls("astronomical", scale=raw["scale"], iso=string(raw["iso"], "epoch.iso"))
        if "iso" not in raw and {"jd1","jd2"} <= raw.keys():
            return cls("astronomical", scale=raw["scale"],
                       jd1=number(raw["jd1"],"epoch.jd1"), jd2=number(raw["jd2"],"epoch.jd2"))
        raise ValidationError("epoch", "format", "choose ISO or two-part JD")


@dataclass(frozen=True)
class Frame:
    axes: str
    origin: str
    handedness: str = "right"
    position_type: str = "geometric"

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw, dict) or raw.get("handedness") != "right":
            raise ValidationError("frame", "handedness", "right-handed frame required")
        axes = string(raw.get("axes"), "frame.axes")
        origin = string(raw.get("origin"), "frame.origin")
        position_type = raw.get("position_type")
        if position_type not in {"geometric", "apparent"}:
            raise ValidationError("frame.position_type", "type", "explicit position type required")
        return cls(axes, origin, "right", position_type)

    def require_compatible(self, other):
        if self != other:
            raise ValidationError("frame", "mismatch", "incompatible coordinate descriptors")


@dataclass(frozen=True)
class Body:
    id: str
    name: str
    mass_kg: float
    radius_m: float
    position_m: tuple[float, float, float]
    velocity_m_s: tuple[float, float, float]

    @classmethod
    def parse(cls, raw, gravity):
        if not isinstance(raw, dict):
            raise ValidationError("body", "type", "expected object")
        name = string(raw.get("id"), "body.id")
        mass = raw.get("mass_kg")
        if "mu_m3_s2" in raw:
            derived = number(raw["mu_m3_s2"], "body.mu", 0) / gravity
            if mass is not None and not np.isclose(number(mass, "body.mass", 0), derived,
                                                   rtol=1e-12, atol=0):
                raise ValidationError("body.mass", "mu", "mass inconsistent with mu")
            mass = derived
        mass=number(mass,"body.mass",0,1e42)
        if raw.get("role","massive" if mass>0 else "test_particle") != ("massive" if mass>0 else "test_particle"):
            raise ValidationError("body.role","mass","role inconsistent with mass")
        return cls(name, string(raw.get("name"), "body.name"),
                   mass,
                   number(raw.get("radius_m"), "body.radius", 0, 1e20),
                   vector(raw.get("position_m"), "body.position", 1e20),
                   vector(raw.get("velocity_m_s"), "body.velocity", 1e9))


@dataclass(frozen=True)
class SolverConfig:
    kind: str
    duration_s: float
    sample_s: float
    step_s: float
    steps_per_sample: int
    min_separation_m: float
    max_steps: int
    rtol: float
    atol_position_m: float
    atol_velocity_m_s: float
    max_step_s: float

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw, dict):
            raise ValidationError("solver", "type", "expected object")
        kind = raw.get("kind")
        if kind not in {"verlet","dop853","inertial"}:
            raise ValidationError("solver.kind","unsupported","unknown solver")
        d = number(raw.get("duration_s"),"duration_s",1e-15,1e16)
        step = number(raw.get("step_s", d/100), "step_s", 1e-15)
        k = integer(raw.get("steps_per_sample",1),"steps_per_sample",1,1000000)
        if kind == "verlet":
            if {"rtol","atol_position_m","atol_velocity_m_s","max_step_s","sample_s"} & raw.keys():
                raise ValidationError("solver","options","adaptive options with Verlet")
            sample = step*k
        else:
            if {"step_s","steps_per_sample"} & raw.keys():
                raise ValidationError("solver","options","fixed-step options with adaptive/inertial")
            sample = number(raw.get("sample_s", d/100),"sample_s",1e-15)
        ratio = d/sample
        if not np.isfinite(ratio) or ratio > 1000000 or ratio < 1 or abs(ratio-round(ratio)) > 1e-8:
            raise ValidationError("solver.duration_s","grid","duration must align with sample grid")
        return cls(kind,d,sample,step,k,number(raw.get("min_separation_m",1),"min_separation_m",1e-12),
                   integer(raw.get("max_steps",100000),"max_steps",1,10000000),
                   number(raw.get("rtol",1e-10),"rtol",1e-13,1e-3),
                   number(raw.get("atol_position_m",1e-3),"atol_position_m",1e-15),
                   number(raw.get("atol_velocity_m_s",1e-9),"atol_velocity_m_s",1e-15),
                   number(raw.get("max_step_s",sample),"max_step_s",1e-15))


@dataclass(frozen=True)
class Project:
    _canonical: bytes
    bodies: tuple[Body, ...]
    epoch: Epoch
    frame: Frame
    solver: SolverConfig | None
    gravity: float
    physics_hash: str
    presentation_hash: str

    @property
    def data(self):
        return strict_loads(self._canonical.decode("utf-8"))

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw,dict) or type(raw.get("schema_version")) is not int or raw["schema_version"] != 1:
            raise ValidationError("schema_version","version","expected version 1")
        err=next(project_validator().iter_errors(raw),None)
        if err is not None:
            raise ValidationError(".".join(map(str,err.absolute_path)) or "$","schema",err.message[:600])
        string(raw.get("project_id"),"project_id")
        string(raw.get("title"),"title")
        mode = raw.get("mode")
        epoch = Epoch.parse(raw.get("epoch"))
        frame = Frame.parse(raw.get("frame"))
        gravity = G
        bodies = ()
        solver = None
        if mode == "dynamics":
            model = raw.get("model")
            if not isinstance(model, dict) or model.get("kind") not in {"newtonian_point_mass","inertial"}:
                raise ValidationError("model","kind","invalid dynamics model")
            if frame.axes not in {"MODEL_INERTIAL","ICRS"} or frame.position_type != "geometric":
                raise ValidationError("frame","dynamics","inertial geometric frame required")
            gravity = number(model.get("G",G),"model.G",1e-30,1e-5)
            b = raw.get("bodies")
            if not isinstance(b,list) or not 1 <= len(b) <= 256:
                raise ValidationError("bodies","size","1..256 bodies")
            bodies = tuple(sorted((Body.parse(x,gravity) for x in b),key=lambda x:x.id))
            if len({x.id for x in bodies}) != len(bodies):
                raise ValidationError("bodies","duplicate","duplicate body IDs")
            solver = SolverConfig.parse(raw.get("solver"))
            if (solver.kind == "inertial") != (model["kind"] == "inertial"):
                raise ValidationError("solver","model","incompatible model and solver")
            if solver.kind != "inertial" and not any(x.mass_kg>0 for x in bodies):
                raise ValidationError("bodies","source","gravity requires positive mass")
            output = raw.get("output",{})
            if not isinstance(output,dict):
                raise ValidationError("output","type","expected object")
            samples = round(solver.duration_s/solver.sample_s)+1
            if samples > integer(output.get("max_samples",100000),"max_samples",1,1000000):
                raise ValidationError("output","budget","sample budget exceeded")
            if samples*len(bodies)*6*8*3 > integer(output.get("max_bytes",268435456),"max_bytes",1024,536870912):
                raise ValidationError("output","budget","memory budget exceeded")
            raw = {**raw,"bodies":sorted(b,key=lambda x:x["id"])}
        elif mode in {"ephemeris","observation"}:
            if epoch.kind != "astronomical" or any(k in raw for k in ("bodies","solver","model")):
                raise ValidationError("mode","fields","astronomy requires astronomical epoch and no dynamics fields")
            targets = raw.get("targets")
            if not isinstance(targets,list) or not 1 <= len(targets)<=16:
                raise ValidationError("targets","size","1..16 targets")
            if len(set(string(x,"target") for x in targets)) != len(targets):
                raise ValidationError("targets","duplicate","duplicate targets")
            times = raw.get("times_s")
            if not isinstance(times,list) or not 1<=len(times)<=10000:
                raise ValidationError("times_s","size","1..10000 sample times")
            output=raw.get("output",{})
            if len(times)>integer(output.get("max_samples",100000),"max_samples",1,1000000) or len(times)*len(targets)*256>integer(output.get("max_bytes",268435456),"max_bytes",1024,536870912):
                raise ValidationError("output","budget","astronomy output budget exceeded")
            t = [number(x,"times_s",-1e12,1e12) for x in times]
            if any(y<=x for x,y in zip(t,t[1:])):
                raise ValidationError("times_s","order","times must increase")
            if raw.get("provider") != "builtin":
                raise ValidationError("provider","unsupported","builtin provider required")
            if mode=="ephemeris" and (frame.axes!="ICRS" or frame.origin not in {"ssb","sun","earth"} or frame.position_type!="geometric"):
                raise ValidationError("frame","ephemeris","geometric ICRS origin required")
            if mode=="observation" and (frame.axes!="GCRS" or frame.origin!="observer" or frame.position_type!="apparent"):
                raise ValidationError("frame","observation","observer-dependent GCRS required")
            if mode=="observation" and not isinstance(raw.get("observer"),dict):
                raise ValidationError("observer","required","site required")
        else:
            raise ValidationError("mode","unsupported","unknown project mode")
        payload = canonical(raw)
        if len(payload)>2_000_000:
            raise ValidationError("$","budget","project too large")
        physics = {k:v for k,v in raw.items() if k not in {"view","title"}}
        return cls(payload,bodies,epoch,frame,solver,gravity,digest(physics),digest(raw))


def validate_project(raw):
    return Project.parse(raw.data if isinstance(raw,Project) else raw)
,'finite','nonfinite numeric literal')
        return x

    if len(data.encode("utf-8")) > max_bytes:
        raise ValidationError("$", "budget", "JSON too large")
    try:
        return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, ValidationError):
            raise
        raise ValidationError("$", "json", str(exc)) from exc


def canonical(obj) -> bytes:
    try:
        return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode("utf-8")
    except (ValueError, TypeError, RecursionError) as exc:
        raise ValidationError("$", "json", str(exc)) from exc


def digest(obj) -> str:
    return hashlib.sha256(canonical(obj)).hexdigest()


def vector(x, path, bound):
    if not isinstance(x, (list, tuple)) or len(x) != 3:
        raise ValidationError(path, "shape", "expected 3 components")
    return tuple(number(v, path, -bound, bound) for v in x)


def integer(x, path, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValidationError(path, "range", f"expected integer {low}..{high}")
    return x


def string(x, path):
    if not isinstance(x, str) or not x.strip() or len(x) > 256:
        raise ValidationError(path, "string", "expected nonempty bounded string")
    return x


@dataclass(frozen=True)
class Epoch:
    kind: str
    label: str | None = None
    scale: str | None = None
    iso: str | None = None
    jd1: float | None = None
    jd2: float | None = None

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw, dict):
            raise ValidationError("epoch", "type", "expected object")
        if raw.get("kind") == "synthetic":
            return cls("synthetic", label=string(raw.get("label"), "epoch.label"))
        if raw.get("kind") != "astronomical" or raw.get("scale") not in {"utc","tai","tt","tdb","ut1"}:
            raise ValidationError("epoch", "scale", "invalid epoch or time scale")
        if "iso" in raw and not ({"jd1","jd2"} & raw.keys()):
            return cls("astronomical", scale=raw["scale"], iso=string(raw["iso"], "epoch.iso"))
        if "iso" not in raw and {"jd1","jd2"} <= raw.keys():
            return cls("astronomical", scale=raw["scale"],
                       jd1=number(raw["jd1"],"epoch.jd1"), jd2=number(raw["jd2"],"epoch.jd2"))
        raise ValidationError("epoch", "format", "choose ISO or two-part JD")


@dataclass(frozen=True)
class Frame:
    axes: str
    origin: str
    handedness: str = "right"
    position_type: str = "geometric"

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw, dict) or raw.get("handedness") != "right":
            raise ValidationError("frame", "handedness", "right-handed frame required")
        axes = string(raw.get("axes"), "frame.axes")
        origin = string(raw.get("origin"), "frame.origin")
        position_type = raw.get("position_type")
        if position_type not in {"geometric", "apparent"}:
            raise ValidationError("frame.position_type", "type", "explicit position type required")
        return cls(axes, origin, "right", position_type)

    def require_compatible(self, other):
        if self != other:
            raise ValidationError("frame", "mismatch", "incompatible coordinate descriptors")


@dataclass(frozen=True)
class Body:
    id: str
    name: str
    mass_kg: float
    radius_m: float
    position_m: tuple[float, float, float]
    velocity_m_s: tuple[float, float, float]

    @classmethod
    def parse(cls, raw, gravity):
        if not isinstance(raw, dict):
            raise ValidationError("body", "type", "expected object")
        name = string(raw.get("id"), "body.id")
        mass = raw.get("mass_kg")
        if "mu_m3_s2" in raw:
            derived = number(raw["mu_m3_s2"], "body.mu", 0) / gravity
            if mass is not None and not np.isclose(number(mass, "body.mass", 0), derived,
                                                   rtol=1e-12, atol=0):
                raise ValidationError("body.mass", "mu", "mass inconsistent with mu")
            mass = derived
        return cls(name, string(raw.get("name"), "body.name"),
                   number(mass, "body.mass", 0, 1e42),
                   number(raw.get("radius_m"), "body.radius", 0, 1e20),
                   vector(raw.get("position_m"), "body.position", 1e20),
                   vector(raw.get("velocity_m_s"), "body.velocity", 1e9))


@dataclass(frozen=True)
class SolverConfig:
    kind: str
    duration_s: float
    sample_s: float
    step_s: float
    steps_per_sample: int
    min_separation_m: float
    max_steps: int
    rtol: float
    atol_position_m: float
    atol_velocity_m_s: float
    max_step_s: float

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw, dict):
            raise ValidationError("solver", "type", "expected object")
        kind = raw.get("kind")
        if kind not in {"verlet","dop853","inertial"}:
            raise ValidationError("solver.kind","unsupported","unknown solver")
        d = number(raw.get("duration_s"),"duration_s",1e-15,1e16)
        step = number(raw.get("step_s", d/100), "step_s", 1e-15)
        k = integer(raw.get("steps_per_sample",1),"steps_per_sample",1,1000000)
        if kind == "verlet":
            if {"rtol","atol_position_m","atol_velocity_m_s","max_step_s","sample_s"} & raw.keys():
                raise ValidationError("solver","options","adaptive options with Verlet")
            sample = step*k
        else:
            if {"step_s","steps_per_sample"} & raw.keys():
                raise ValidationError("solver","options","fixed-step options with adaptive/inertial")
            sample = number(raw.get("sample_s", d/100),"sample_s",1e-15)
        ratio = d/sample
        if not np.isfinite(ratio) or ratio > 1000000 or ratio < 1 or abs(ratio-round(ratio)) > 1e-8:
            raise ValidationError("solver.duration_s","grid","duration must align with sample grid")
        return cls(kind,d,sample,step,k,number(raw.get("min_separation_m",1),"min_separation_m",1e-12),
                   integer(raw.get("max_steps",100000),"max_steps",1,10000000),
                   number(raw.get("rtol",1e-10),"rtol",1e-13,1e-3),
                   number(raw.get("atol_position_m",1e-3),"atol_position_m",1e-15),
                   number(raw.get("atol_velocity_m_s",1e-9),"atol_velocity_m_s",1e-15),
                   number(raw.get("max_step_s",sample),"max_step_s",1e-15))


@dataclass(frozen=True)
class Project:
    _canonical: bytes
    bodies: tuple[Body, ...]
    epoch: Epoch
    frame: Frame
    solver: SolverConfig | None
    gravity: float
    physics_hash: str
    presentation_hash: str

    @property
    def data(self):
        return strict_loads(self._canonical.decode("utf-8"))

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw,dict) or type(raw.get("schema_version")) is not int or raw["schema_version"] != 1:
            raise ValidationError("schema_version","version","expected version 1")
        err=next(project_validator().iter_errors(raw),None)
        if err is not None:
            raise ValidationError(".".join(map(str,err.absolute_path)) or "$","schema",err.message[:600])
        string(raw.get("project_id"),"project_id")
        string(raw.get("title"),"title")
        mode = raw.get("mode")
        epoch = Epoch.parse(raw.get("epoch"))
        frame = Frame.parse(raw.get("frame"))
        gravity = G
        bodies = ()
        solver = None
        if mode == "dynamics":
            model = raw.get("model")
            if not isinstance(model, dict) or model.get("kind") not in {"newtonian_point_mass","inertial"}:
                raise ValidationError("model","kind","invalid dynamics model")
            if frame.axes not in {"MODEL_INERTIAL","ICRS"} or frame.position_type != "geometric":
                raise ValidationError("frame","dynamics","inertial geometric frame required")
            gravity = number(model.get("G",G),"model.G",1e-30,1e-5)
            b = raw.get("bodies")
            if not isinstance(b,list) or not 1 <= len(b) <= 256:
                raise ValidationError("bodies","size","1..256 bodies")
            bodies = tuple(sorted((Body.parse(x,gravity) for x in b),key=lambda x:x.id))
            if len({x.id for x in bodies}) != len(bodies):
                raise ValidationError("bodies","duplicate","duplicate body IDs")
            solver = SolverConfig.parse(raw.get("solver"))
            if (solver.kind == "inertial") != (model["kind"] == "inertial"):
                raise ValidationError("solver","model","incompatible model and solver")
            if solver.kind != "inertial" and not any(x.mass_kg>0 for x in bodies):
                raise ValidationError("bodies","source","gravity requires positive mass")
            output = raw.get("output",{})
            if not isinstance(output,dict):
                raise ValidationError("output","type","expected object")
            samples = round(solver.duration_s/solver.sample_s)+1
            if samples > integer(output.get("max_samples",100000),"max_samples",1,1000000):
                raise ValidationError("output","budget","sample budget exceeded")
            if samples*len(bodies)*6*8*3 > integer(output.get("max_bytes",268435456),"max_bytes",1024,536870912):
                raise ValidationError("output","budget","memory budget exceeded")
            raw = {**raw,"bodies":sorted(b,key=lambda x:x["id"])}
        elif mode in {"ephemeris","observation"}:
            if epoch.kind != "astronomical" or any(k in raw for k in ("bodies","solver","model")):
                raise ValidationError("mode","fields","astronomy requires astronomical epoch and no dynamics fields")
            targets = raw.get("targets")
            if not isinstance(targets,list) or not 1 <= len(targets)<=16:
                raise ValidationError("targets","size","1..16 targets")
            if len(set(string(x,"target") for x in targets)) != len(targets):
                raise ValidationError("targets","duplicate","duplicate targets")
            times = raw.get("times_s")
            if not isinstance(times,list) or not 1<=len(times)<=10000:
                raise ValidationError("times_s","size","1..10000 sample times")
            t = [number(x,"times_s",-1e12,1e12) for x in times]
            if any(y<=x for x,y in zip(t,t[1:])):
                raise ValidationError("times_s","order","times must increase")
            if raw.get("provider") != "builtin":
                raise ValidationError("provider","unsupported","builtin provider required")
            if mode=="ephemeris" and (frame.axes!="ICRS" or frame.origin not in {"ssb","sun","earth"} or frame.position_type!="geometric"):
                raise ValidationError("frame","ephemeris","geometric ICRS origin required")
            if mode=="observation" and (frame.axes!="GCRS" or frame.origin!="observer" or frame.position_type!="apparent"):
                raise ValidationError("frame","observation","observer-dependent GCRS required")
            if mode=="observation" and not isinstance(raw.get("observer"),dict):
                raise ValidationError("observer","required","site required")
        else:
            raise ValidationError("mode","unsupported","unknown project mode")
        payload = canonical(raw)
        if len(payload)>2_000_000:
            raise ValidationError("$","budget","project too large")
        physics = {k:v for k,v in raw.items() if k not in {"view","title"}}
        return cls(payload,bodies,epoch,frame,solver,gravity,digest(physics),digest(raw))


def validate_project(raw):
    return Project.parse(raw.data if isinstance(raw,Project) else raw)
