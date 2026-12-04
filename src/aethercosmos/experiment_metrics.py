"""Measured teaching results; never use preset promises as measured values."""
import math

import numpy as np

from .elements import orbital_elements,elliptic_anomaly
from .experiments import swept_area


def measured_summary(run):
    result={"status":run.status,"samples":len(run.time_s)}
    if not len(run.time_s):
        return result
    result["elapsed_s"]=float(run.time_s[-1]-run.time_s[0])
    mode=run.project.data["mode"]
    if mode=="observation":
        rows=run.diagnostics
        for target in run.body_ids:
            a=[x["altitude_rad"] for x in rows if x["body_id"]==target]
            if a:
                result[target]={"min_altitude_deg":math.degrees(min(a)),"max_altitude_deg":math.degrees(max(a)),
                                "sampled_horizon_crossings":sum((a[i]>=0)!=(a[i-1]>=0) for i in range(1,len(a))),
                                "crossings_are_sampled_not_root_solved":True}
        return result
    if mode=="ephemeris":
        result["source"]=run.metadata.get("provider")
        result["distances_m"]={id:{"min":float(d.min()),"max":float(d.max())} for id,d in
            zip(run.body_ids,np.linalg.norm(run.position_m,axis=-1).T)}
        return result
    if len(run.body_ids)<2 or run.velocity_m_s is None:
        return result
    rr=run.position_m[:,1]-run.position_m[:,0]
    vv=run.velocity_m_s[:,1]-run.velocity_m_s[:,0]
    mu=run.project.gravity*(run.project.bodies[0].mass_kg+run.project.bodies[1].mass_kg)
    if mu<=0 or np.linalg.norm(rr[0])<=0:
        return result
    e=orbital_elements(rr[0],vv[0],mu)
    result["initial_osculating_elements"]=e
    result["sampled_relative_distance_m"]={"min":float(np.linalg.norm(rr,axis=1).min()),
                                         "max":float(np.linalg.norm(rr,axis=1).max())}
    result["relative_closure_error_m"]=float(np.linalg.norm(rr[-1]-rr[0]))
    # Bound interactive summary work. Retain all data for scientific export.
    count=len(run.time_s) if len(run.body_ids)==2 else min(len(run.time_s),256)
    indices=np.linspace(0,len(run.time_s)-1,count,dtype=int)
    subset=run.position_m[indices]
    minimum=math.inf
    for i in range(len(run.body_ids)-1):
        distances=np.linalg.norm(subset[:,i+1:]-subset[:,i:i+1],axis=2)
        minimum=min(minimum,float(distances.min()))
    result["min_sampled_pair_separation_m"]=minimum
    result["separation_summary_samples"]=count
    result["separation_summary_is_decimated"]=count<len(run.time_s)
    if len(run.body_ids)!=2 or run.project.solver.kind=="inertial":
        result["comparison_note"]="Osculating elements are instantaneous; no two-body analytic truth for this model."
        return result
    h=np.cross(rr[0],vv[0])
    hn=np.linalg.norm(h)
    exact=.5*hn*result["elapsed_s"]
    sampled=float(swept_area(rr).sum()) if len(rr)>1 else 0.
    result["analytic_swept_area_m2"]=float(exact)
    result["sampled_triangle_area_m2"]=sampled
    radius=float(np.linalg.norm(rr[0]))
    circular=math.sqrt(mu/radius)
    escape=math.sqrt(2*mu/radius)
    result["initial_circular_speed_m_s"]=circular
    result["initial_escape_speed_m_s"]=escape
    result["initial_escape_to_circular_speed_ratio"]=escape/circular
    result["measured_initial_relative_speed_m_s"]=float(np.linalg.norm(vv[0]))
    a,ec=e["a_m"],e["eccentricity"]
    if a is not None and a>0 and 0<=ec<1 and hn>0:
        axis=np.asarray(e["eccentricity_vector"])/ec if ec>1e-10 else rr[0]/np.linalg.norm(rr[0])
        normal=h/hn
        other=np.cross(normal,axis)
        beta=math.sqrt(1-ec*ec)
        E0=math.atan2(float(rr[0]@other)/(a*beta),float(rr[0]@axis)/a+ec)
        M=E0-ec*math.sin(E0)+math.sqrt(mu/a**3)*result["elapsed_s"]
        if abs(M)<=1e8:
            E=elliptic_anomaly(M,ec)
            analytic=a*((math.cos(E)-ec)*axis+beta*math.sin(E)*other)
            result["analytic_endpoint_position_error_m"]=float(np.linalg.norm(rr[-1]-analytic))
    return result
