from dataclasses import dataclass
import itertools
import math

import numpy as np

from .elements import elements_to_state
from .errors import ValidationError
from .models import number, integer, validate_project
from .units import G, AU


@dataclass(frozen=True)
class Experiment:
    id: str
    question: str
    relationship: str
    limitations: str
    defaults: dict


def _e(id,question,relationship,defaults,limitations="Idealized isolated Newtonian point masses; terminal contact, no perturbations."):
    return Experiment(id,question,relationship,limitations,defaults)


BASE={"radius_m":1e7,"mass_kg":1e24,"eccentricity":0.,"inclination_deg":0.,
      "speed_factor":1.,"steps":512,"periods":1,"solver":"dop853","rtol":1e-10}
CATALOG={
    "circular-orbit":_e("circular-orbit","How does radius affect period?","T proportional to radius^1.5",BASE),
    "eccentric-orbit":_e("eccentric-orbit","How does eccentricity change orbital speed?","Equal swept areas in equal times",{**BASE,"eccentricity":.6}),
    "escape-speed":_e("escape-speed","When does an orbit become unbound?","Escape/circular speed = sqrt(2)",{**BASE,"speed_factor":1.5}),
    "inclined-orbit":_e("inclined-orbit","How does an orbit tilt in 3D?","Inclination changes orientation, not Kepler period",{**BASE,"inclination_deg":45.}),
    "binary-star":_e("binary-star","Where is the barycenter of unequal bodies?","COM remains inertial",{**BASE,"radius_m":1e10,"mass_kg":2e30,"mass_ratio":.3333333333333333}),
    "test-particle":_e("test-particle","Does a massless tracer recoil on its source?","No backreaction",{**BASE,"mass_ratio":.1}),
    "planetary-system":_e("planetary-system","How do idealized planets interact?","Short-horizon period ordering",{**BASE,"radius_m":AU,"mass_kg":1.98847e30,"planet_count":3}),
    "step-convergence":_e("step-convergence","How does step size affect trajectory error?","Smooth Verlet global order two",{**BASE,"solver":"verlet","steps":128}),
    "barycentric-translation":_e("barycentric-translation","Does uniform translation change relative motion?","Galilean invariance",{**BASE,"mass_ratio":.25,"offset_m":1e6,"boost_m_s":100.}),
    "planet-positions":_e("planet-positions","Where are modeled planetary positions?","Same-epoch geometric vectors","", "Approximate builtin ephemeris; not an observation."),
    "earth-moon":_e("earth-moon","How does Earth–Moon separation vary?","Geometric relative vector","", "Approximate builtin ephemeris; not an N-body integration."),
    "sun-horizon":_e("sun-horizon","How does the Sun move across the local horizon?","Altitude varies with site and time","", "Light-travel-aware, no refraction; requires covered IERS data."),
    "planet-sky":_e("planet-sky","How does planetary apparent direction change?","Observer-dependent coordinates","", "Approximate builtin positions and local geometric horizon.")
}
for key in ("planet-positions","earth-moon","sun-horizon","planet-sky"):
    e=CATALOG[key]
    CATALOG[key]=Experiment(e.id,e.question,e.relationship,e.limitations,
       {"epoch":"2025-01-01T00:00:00","duration_s":86400.,"samples":49,
        **({"lat_deg":35.,"lon_deg":24.,"height_m":0.} if key in {"sun-horizon","planet-sky"} else {})})


def list_experiments():
    return tuple(CATALOG)


def experiment_info(id):
    if id not in CATALOG:
        raise ValidationError("experiment","unknown",str(id))
    e=CATALOG[id]
    return {"id":e.id,"question":e.question,"relationship":e.relationship,
            "limitations":e.limitations,"parameters":dict(e.defaults)}


def _body(id,m,r,v,radius=0.):
    return {"id":id,"name":id,"mass_kg":float(m),"radius_m":float(radius),
            "position_m":np.asarray(r,dtype=float).tolist(),
            "velocity_m_s":np.asarray(v,dtype=float).tolist()}


def build_experiment(id,overrides=None):
    info=experiment_info(id)
    values=info["parameters"]
    if overrides:
        if not isinstance(overrides,dict) or not set(overrides)<=set(values):
            raise ValidationError("overrides","unknown","unsupported parameter")
        values.update(overrides)
    raw={"schema_version":1,"project_id":id,"title":info["question"],
         "output":{"max_samples":100000,"max_bytes":268435456},
         "view":{"projection":"orthographic","trails":True},
         "provenance":{"origin":"synthetic-experiment","experiment":id,"parameters":values,
                       "relationship":info["relationship"],"limitations":info["limitations"]}}
    if id in {"planet-positions","earth-moon","sun-horizon","planet-sky"}:
        sky=id in {"sun-horizon","planet-sky"}
        duration=number(values["duration_s"],"duration_s",1,31557600)
        samples=integer(values["samples"],"samples",2,10000)
        raw.update(mode="observation" if sky else "ephemeris",
          epoch={"kind":"astronomical","scale":"utc","iso":values["epoch"]},
          frame={"axes":"GCRS" if sky else "ICRS",
                 "origin":"observer" if sky else ("earth" if id=="earth-moon" else "sun"),
                 "handedness":"right","position_type":"apparent" if sky else "geometric"},
          provider="builtin",targets={"planet-positions":["mercury","venus","earth","mars","jupiter","saturn"],
          "earth-moon":["moon"],"sun-horizon":["sun"],"planet-sky":["mars","jupiter"]}[id],
          times_s=np.linspace(0,duration,samples).tolist())
        raw["provenance"]["origin"]="builtin-ephemeris-experiment"
        if sky:
            raw["observer"]={k:values[k] for k in ("lat_deg","lon_deg","height_m")}
        return validate_project(raw)
    radius=number(values["radius_m"],"radius_m",1,1e15)
    mass=number(values["mass_kg"],"mass_kg",1,1e36)
    eccentricity=number(values["eccentricity"],"eccentricity",0,.999999)
    inclination=math.radians(number(values["inclination_deg"],"inclination_deg",0,180))
    factor=number(values["speed_factor"],"speed_factor",0,10)
    steps=integer(values["steps"],"steps",16,16384)
    periods=integer(values["periods"],"periods",1,100)
    ratio=number(values.get("mass_ratio",0.),"mass_ratio",0,1)
    if id=="test-particle":
        ratio=0.
    mu=G*mass*(1+ratio)
    p=radius*(1-eccentricity**2)
    r,v=elements_to_state(p,eccentricity,inclination,0,0,0,mu)
    v*=factor
    duration=2*math.pi*math.sqrt(radius**3/mu)*periods
    primary_r=-ratio*r/(1+ratio)
    primary_v=-ratio*v/(1+ratio)
    bodies=[_body("primary",mass,primary_r,primary_v),
            _body("secondary",mass*ratio,r/(1+ratio),v/(1+ratio))]
    if id=="test-particle":
        bodies[1]["id"]=bodies[1]["name"]="tracer"
        bodies.append(_body("companion",.1*mass,[-2*radius,0,0],[0,-math.sqrt(G*mass/(2*radius)),0]))
    if id=="planetary-system":
        bodies=[_body("star",mass,[0,0,0],[0,0,0])]
        count=integer(values["planet_count"],"planet_count",1,8)
        for k in range(count):
            a=radius*(.6+.7*k)
            phase=2*math.pi*k/count
            rr=a*np.array([math.cos(phase),math.sin(phase),0.])
            vv=math.sqrt(G*mass/a)*np.array([-math.sin(phase),math.cos(phase),0.])
            bodies.append(_body(f"planet-{k+1}",mass*(3e-6 if k<3 else 1e-4),rr,vv))
        mm=np.array([b["mass_kg"] for b in bodies])
        center=np.average([b["position_m"] for b in bodies],axis=0,weights=mm)
        drift=np.average([b["velocity_m_s"] for b in bodies],axis=0,weights=mm)
        for b in bodies:
            b["position_m"]=(np.array(b["position_m"])-center).tolist()
            b["velocity_m_s"]=(np.array(b["velocity_m_s"])-drift).tolist()
    if id=="barycentric-translation":
        for b in bodies:
            b["position_m"][0]+=number(values["offset_m"],"offset_m",-1e15,1e15)
            b["velocity_m_s"][1]+=number(values["boost_m_s"],"boost_m_s",-1e6,1e6)
    kind=values["solver"]
    solver={"kind":kind,"duration_s":duration,"max_steps":max(10000,steps*periods+1),
            "min_separation_m":max(radius*1e-12,1e-9)}
    if kind=="verlet":
        solver.update(step_s=duration/(steps*periods),steps_per_sample=1)
    elif kind=="dop853":
        solver.update(sample_s=duration/(steps*periods),rtol=number(values["rtol"],"rtol",1e-13,1e-3),
                      atol_position_m=radius*1e-12,atol_velocity_m_s=math.sqrt(mu/radius)*1e-12)
    else:
        raise ValidationError("solver","kind","choose dop853 or verlet")
    raw.update(mode="dynamics",model={"kind":"newtonian_point_mass","G":G},
      frame={"axes":"MODEL_INERTIAL","origin":"model-origin","handedness":"right","position_type":"geometric"},
      epoch={"kind":"synthetic","label":"t=0"},bodies=bodies,solver=solver)
    return validate_project(raw)


def run_experiment(id,overrides=None,seed=0,**kwargs):
    integer(seed,"seed",0,2**32-1)
    from .sdk import simulate
    return simulate(build_experiment(id,overrides),**kwargs)


def swept_area(relative_positions):
    r=np.asarray(relative_positions,dtype=float)
    if r.ndim!=2 or r.shape[1]!=3 or len(r)<2 or not np.isfinite(r).all():
        raise ValidationError("area","shape","finite relative positions required")
    return .5*np.linalg.norm(np.cross(r[:-1],r[1:]),axis=1)


def sweep(id,grid,*,seed=0,cancel_token=None):
    integer(seed,"seed",0,2**32-1)
    if not isinstance(grid,dict) or not grid or not set(grid)<=set(experiment_info(id)["parameters"]):
        raise ValidationError("grid","keys","invalid sweep parameters")
    keys=sorted(grid)
    if any(not isinstance(grid[k],(list,tuple)) or not grid[k] for k in keys):
        raise ValidationError("grid","values","nonempty value lists required")
    if math.prod(len(grid[k]) for k in keys)>256:
        raise ValidationError("grid","budget","at most 256 runs")
    rows=[]
    sample_budget=0
    for index,values in enumerate(itertools.product(*(grid[k] for k in keys))):
        overrides=dict(zip(keys,values))
        row={"parameters":overrides,"row_index":index,"seed":seed}
        if cancel_token is not None and cancel_token.cancelled:
            row.update(status="cancelled",error="cancel requested before row")
        else:
            try:
                project=build_experiment(id,overrides)
                samples=round(project.solver.duration_s/project.solver.sample_s)+1 if project.solver else len(project.data["times_s"])
                sample_budget+=samples
                if sample_budget>2_000_000:
                    row.update(status="budget_exceeded",error="aggregate sweep sample budget")
                    rows.append(row)
                    continue
                from .sdk import simulate
                run=simulate(project,cancel_token=cancel_token)
                row.update(status=run.status,input_hash=run.project.physics_hash,
                           run_hash=run.content_hash,sample_count=len(run.time_s))
                if run.status!="completed":
                    row["error"]=run.metadata.get("termination_reason",run.status)
                energy=[d["energy_scaled_error"] for d in run.diagnostics if "energy_scaled_error" in d]
                tracer=[v for d in run.diagnostics for k,v in d.items() if k.endswith("_energy_scaled_error")]
                energy.extend(tracer)
                if energy:
                    row["max_energy_scaled_error"]=max(energy)
                if run.project.data["mode"]=="dynamics" and len(run.time_s):
                    row["duration_s"]=float(run.time_s[-1])
                    if len(run.body_ids)==2:
                        rel=run.position_m[:,1]-run.position_m[:,0]
                        row["relative_closure_error_m"]=float(np.linalg.norm(rel[-1]-rel[0]))
            except (ValidationError,ValueError,RuntimeError) as exc:
                row.update(status="failed",error=str(exc))
        rows.append(row)
    return rows
