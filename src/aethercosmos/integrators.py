import math
import time

import numpy as np
from scipy.integrate import DOP853
from scipy.optimize import brentq

from .errors import ValidationError
from .forces import accelerations, diagnostics, Singularity
from .result import RunResult,report_progress
from .models import validate_project


def contact_pairs(m,radii,minimum):
    return [(i,j,max(float(radii[i]+radii[j]),minimum)) for i in range(len(m))
            for j in range(i+1,len(m)) if m[i]>0 or m[j]>0]


def compile_contacts(pairs):
    if not pairs:
        return None
    raw=np.asarray(pairs,dtype=float)
    return raw[:,0].astype(int),raw[:,1].astype(int),raw[:,2]


def swept_contacts_compiled(r0,r1,compiled):
    if compiled is None:
        return []
    i,j,limit=compiled
    a=r0[j]-r0[i]
    d=(r1[j]-r1[i])-a
    dd=np.einsum("ij,ij->i",d,d)
    u=np.clip(np.divide(-np.einsum("ij,ij->i",a,d),dd,out=np.zeros_like(dd),where=dd!=0),0,1)
    closest=a+u[:,None]*d
    hits=np.einsum("ij,ij->i",closest,closest)<=limit*limit
    return list(zip(i[hits].tolist(),j[hits].tolist()))


def swept_contacts(r0,r1,pairs):
    if len(pairs)>4:
        return swept_contacts_compiled(r0,r1,compile_contacts(pairs))
    hits=[]
    for i,j,limit in pairs:
        a=r0[j]-r0[i]
        d=(r1[j]-r1[i])-a
        dd=float(d@d)
        u=float(np.clip(-(a@d)/dd,0,1)) if dd else 0.
        if np.linalg.norm(a+u*d)<=limit:
            hits.append((i,j))
    return hits


def scan_contact_segment(dense,left,right,n,pairs):
    """Classify transverse roots vs conservative chord ambiguity on one accepted segment.

    A chord candidate without a bracket is an interval, never an exact root.
    Sampling cannot prove absence of all grazing events.
    """
    scan=np.linspace(left,right,17)
    states=[dense(t)[:3*n].reshape(n,3) for t in scan]
    roots=[]
    uncertain=[]
    for i,j,limit in pairs:
        def guard(t):
            q=dense(t)[:3*n].reshape(n,3)
            return float(np.linalg.norm(q[j]-q[i])-limit)
        g=[float(np.linalg.norm(q[j]-q[i])-limit) for q in states]
        for k in range(len(scan)-1):
            if g[k]>0 and g[k+1]<=0:
                tol=max(np.nextafter(0.,1.),4*np.finfo(float).eps*max(abs(left),abs(right)))
                root=brentq(guard,scan[k],scan[k+1],xtol=tol,rtol=1e-14)
                roots.append((root,i,j))
                break
            if g[k]<=0 or swept_contacts(states[k],states[k+1],[(i,j,limit)]):
                uncertain.append((float(scan[k]),float(scan[k+1]),i,j))
                break
    return roots,uncertain


def verlet_step(r,v,a,h,force):
    """Signed internal step for a position-only acceleration function."""
    vh=v+.5*h*a
    rn=r+h*vh
    an=force(rn)
    return rn,vh+.5*h*an,an


def simulate_dynamics(project,on_progress=None,cancel_token=None):
    p=validate_project(project)
    s=p.solver
    if s is None:
        raise ValidationError("mode","dynamics","dynamics project required")
    ids=tuple(b.id for b in p.bodies)
    m=np.array([b.mass_kg for b in p.bodies])
    radii=np.array([b.radius_m for b in p.bodies])
    r=np.array([b.position_m for b in p.bodies])
    v=np.array([b.velocity_m_s for b in p.bodies])
    n=len(m)
    pairs=contact_pairs(m,radii,s.min_separation_m) if s.kind!="inertial" else []
    compiled=compile_contacts(pairs)
    if swept_contacts(r,r,pairs):
        raise ValidationError("bodies","initial_contact","initial contact/overlap")
    grid=np.linspace(0,s.duration_s,round(s.duration_s/s.sample_s)+1)
    times=[]
    positions=[]
    velocities=[]
    rows=[]
    events=[]
    warnings=[]
    start=time.monotonic()
    steps=0
    nfev=0
    status="completed"
    reason="requested endpoint"
    initial=None
    tracer_initial={}

    def append(t,r,v):
        nonlocal initial
        if not np.isfinite(r).all() or not np.isfinite(v).all():
            raise Singularity("nonfinite state")
        if s.kind!="inertial":
            row=diagnostics(r,v,m,p.gravity)
            if initial is None:
                initial=(t,row)
            t0,d0=initial
            row["energy_scaled_error"]=abs(row["energy_J"]-d0["energy_J"])/max(
                abs(d0["energy_J"]),d0["kinetic_J"]+abs(d0["potential_J"]),1e-300)
            com=np.array([row[f"com_{k}_m"] for k in "xyz"])
            expected=np.array([d0[f"com_{k}_m"] for k in "xyz"])+(t-t0)*np.array(
                [d0[f"momentum_{k}"] for k in "xyz"])/m.sum()
            row["com_residual_m"]=float(np.linalg.norm(com-expected))
            for name in ("momentum","angular_momentum"):
                current=np.array([row[f"{name}_{k}"] for k in "xyz"])
                original=np.array([d0[f"{name}_{k}"] for k in "xyz"])
                # Scale by total unsigned individual contributions, not a nearly zero sum.
                if name=="momentum":
                    contributions=m[:,None]*v
                else:
                    contributions=m[:,None]*np.cross(r,v)
                scale=max(float(np.linalg.norm(contributions,axis=1).sum()),float(np.linalg.norm(original)),1e-300)
                row[f"{name}_scaled_error"]=float(np.linalg.norm(current-original)/scale)
            for j in np.flatnonzero(m==0):
                src=np.flatnonzero(m>0)
                if len(src)==1:
                    i=src[0]
                    rr=r[j]-r[i]
                    vv=v[j]-v[i]
                    potential=p.gravity*m[i]/np.linalg.norm(rr)
                    kinetic=float(vv@vv)/2
                    h=np.cross(rr,vv)
                    e=kinetic-potential
                    if j not in tracer_initial:
                        tracer_initial[j]=(e,h,max(kinetic+potential,1e-300),max(np.linalg.norm(h),np.linalg.norm(rr)*np.linalg.norm(vv),1e-300))
                    e0,h0,scale,hscale=tracer_initial[j]
                    row[f"{ids[j]}_specific_energy_m2_s2"]=float(e)
                    row[f"{ids[j]}_energy_scaled_error"]=float(abs(e-e0)/scale)
                    row[f"{ids[j]}_angular_momentum_scaled_error"]=float(
                        np.linalg.norm(h-h0)/hscale)
            rows.append({"time_s":float(t),**row})
        times.append(float(t))
        positions.append(r.copy())
        velocities.append(v.copy())

    def check():
        if cancel_token is not None and cancel_token.cancelled:
            return "cancelled","cancel requested"
        if steps>=s.max_steps or nfev>=max(100,50*s.max_steps) or time.monotonic()-start>120:
            return "budget_exceeded","step/evaluation/wall-time budget"
        return None

    def progress(t):
        report_progress(on_progress,min(1.,float(t/s.duration_s)))

    def accel(x):
        nonlocal nfev
        nfev+=1
        return accelerations(x,m,p.gravity)

    if np.max(np.linalg.norm(v,axis=1))>0.01*299792458:
        warnings.append("Newtonian model at potentially relativistic speed")
    try:
        if cancel_token is not None and cancel_token.cancelled:
            status,reason="cancelled","cancelled before start"
        else:
            append(0.,r,v)
            if s.kind=="inertial":
                for t in grid[1:]:
                    stop=check()
                    if stop:
                        status,reason=stop
                        break
                    steps+=1
                    append(t,r+v*t,v)
                    progress(t)
            elif s.kind=="verlet":
                a=accel(r)
                for i,j,_ in pairs:
                    distance=np.linalg.norm(r[j]-r[i])
                    if (s.step_s*np.linalg.norm(v[j]-v[i])/distance>.1 or
                        s.step_s**2*np.linalg.norm(a[j]-a[i])/distance>.01):
                        warnings.append('Initial fixed step is large relative to pair motion; refine and compare convergence')
                        break
                total=(len(grid)-1)*s.steps_per_sample
                for k in range(1,total+1):
                    stop=check()
                    if stop:
                        status,reason=stop
                        break
                    vh=v+.5*s.step_s*a
                    rn=r+s.step_s*vh
                    hit=swept_contacts_compiled(r,rn,compiled) if len(pairs)>4 else swept_contacts(r,rn,pairs)
                    if hit:
                        status,reason="event_stopped","POTENTIAL_CONTACT_UNRESOLVED"
                        events.extend({"kind":reason,"time_lower_s":(k-1)*s.step_s,
                            "time_upper_s":k*s.step_s,"body_ids":[ids[i],ids[j]]} for i,j in hit)
                        break
                    r,v,a=verlet_step(r,v,a,s.step_s,accel)
                    steps+=1
                    if k%s.steps_per_sample==0:
                        t=grid[k//s.steps_per_sample]
                        append(t,r,v)
                        progress(t)
            else:
                def rhs(t,y):
                    return np.concatenate((y[3*n:],accel(y[:3*n].reshape(n,3)).ravel()))
                atol=np.concatenate((np.full(3*n,s.atol_position_m),np.full(3*n,s.atol_velocity_m_s)))
                solver=DOP853(rhs,0.,np.concatenate((r.ravel(),v.ravel())),s.duration_s,
                              rtol=s.rtol,atol=atol,max_step=s.max_step_s)
                cursor=1
                while solver.status=="running":
                    stop=check()
                    if stop:
                        status,reason=stop
                        break
                    left=solver.t
                    solver.step()
                    steps+=1
                    if solver.status=="failed":
                        status,reason="failed","adaptive solver failed"
                        break
                    right=solver.t
                    if right<=left:
                        status,reason="failed","adaptive solver made no time progress"
                        break
                    dense=solver.dense_output()
                    roots,uncertain=scan_contact_segment(dense,left,right,n,pairs)
                    terminal=min([x[0] for x in roots]+[x[0] for x in uncertain],default=math.inf)
                    while cursor<len(grid) and grid[cursor]<min(right,terminal):
                        y=dense(grid[cursor])
                        append(grid[cursor],y[:3*n].reshape(n,3),y[3*n:].reshape(n,3))
                        cursor+=1
                    if math.isfinite(terminal):
                        status="event_stopped"
                        reason="POTENTIAL_CONTACT_UNRESOLVED" if any(x[0]==terminal for x in uncertain) else "CONTACT"
                        tolerance=max(1e-12,abs(terminal)*1e-9)
                        for lo,hi,i,j in sorted(uncertain):
                            if abs(lo-terminal)<=tolerance:
                                events.append({"kind":"POTENTIAL_CONTACT_UNRESOLVED",
                                               "time_lower_s":lo,"time_upper_s":hi,"body_ids":[ids[i],ids[j]]})
                        for t,i,j in sorted(roots):
                            if abs(t-terminal)<=tolerance:
                                events.append({"kind":"CONTACT","time_s":float(t),"body_ids":[ids[i],ids[j]]})
                        events.sort(key=lambda e:(e.get("time_s",e.get("time_lower_s")),e["body_ids"]))
                        if reason=="CONTACT" and terminal>times[-1]:
                            y=dense(terminal)
                            append(terminal,y[:3*n].reshape(n,3),y[3*n:].reshape(n,3))
                        break
                    while cursor<len(grid) and grid[cursor]<=right:
                        y=dense(grid[cursor])
                        append(grid[cursor],y[:3*n].reshape(n,3),y[3*n:].reshape(n,3))
                        cursor+=1
                    progress(right)
    except (Singularity,FloatingPointError,ValueError,RuntimeError) as exc:
        status,reason="failed",str(exc)
    if status=="completed" and (not times or times[-1]!=s.duration_s):
        status,reason="failed","incomplete sample extent"
    return RunResult.create(p,ids,times,np.asarray(positions).reshape(-1,n,3),
        np.asarray(velocities).reshape(-1,n,3),status,
        metadata={"solver":s.kind,"accepted_steps":steps,"force_evaluations":nfev,
                  "termination_reason":reason,"wall_seconds":time.monotonic()-start,
                  "requested_duration_s":s.duration_s},events=events,diagnostics=rows,warnings=warnings)
