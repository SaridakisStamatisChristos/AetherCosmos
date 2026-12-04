"""Pure CPU camera and shared numerical render scene."""
from dataclasses import dataclass
import math

import numpy as np

from .errors import ValidationError
from .forces import accelerations
from .math3d import rx,rz

PALETTE=("#56b4e9","#e69f00","#009e73","#cc79a7","#f0e442","#d55e00",
         "#0072b2","#a9b6cc","#e5a1a1","#9ad4a5")


@dataclass(frozen=True)
class Camera:
    yaw: float=0.4
    pitch: float=0.6
    zoom: float=1.
    projection: str="orthographic"
    pan_x: float=0.
    pan_y: float=0.

    def __post_init__(self):
        if not all(map(math.isfinite,(self.yaw,self.pitch,self.zoom,self.pan_x,self.pan_y))):
            raise ValidationError("camera","finite","nonfinite camera")
        if not .01<=self.zoom<=100 or self.projection not in {"orthographic","perspective"}:
            raise ValidationError("camera","domain","invalid zoom/projection")

    def basis(self):
        return rx(self.pitch)@rz(self.yaw)


def reference_positions(run,reference="inertial"):
    r=run.position_m
    if reference=="inertial":
        return r
    if reference=="barycenter":
        if run.project.data["mode"]!="dynamics":
            raise ValidationError("reference","mode","barycenter requires dynamics")
        masses=np.array([b.mass_kg for b in run.project.bodies])
        if not masses.sum()>0:
            raise ValidationError("reference","mass","positive total mass required")
        return r-np.average(r,axis=1,weights=masses)[:,None,:]
    if reference not in run.body_ids:
        raise ValidationError("reference","id","unknown body")
    return r-r[:,run.body_ids.index(reference):run.body_ids.index(reference)+1,:]


def fit_scene(r):
    if not r.size:
        return np.zeros(3),1.
    low=np.min(r,axis=(0,1))
    high=np.max(r,axis=(0,1))
    center=low+(high-low)/2
    radius=float(np.max(np.linalg.norm(r-center,axis=-1)))
    return center,max(radius,1e-12)


def project_points(points,camera,center,radius,width,height):
    q=np.asarray(points,dtype=float)
    center=np.asarray(center,dtype=float)
    if q.shape[-1:]!=(3,) or center.shape!=(3,) or not np.isfinite(q).all() or not np.isfinite(center).all() or not math.isfinite(radius) or radius<=0 or width<=0 or height<=0:
        raise ValidationError("projection","domain","invalid scene extent")
    view=((q-center)/radius)@camera.basis().T
    scale=.42*min(width,height)*camera.zoom
    visible=np.ones(view.shape[:-1],dtype=bool)
    if camera.projection=="perspective":
        distance=3.0-view[...,2]
        visible=distance>.05
        factor=np.divide(3.,distance,out=np.zeros_like(distance),where=visible)
        xy=view[...,:2]*factor[...,None]
    else:
        xy=view[...,:2]
    pixel=np.empty_like(xy)
    pixel[...,0]=width/2+camera.pan_x+scale*xy[...,0]
    pixel[...,1]=height/2+camera.pan_y-scale*xy[...,1]
    return pixel,view[...,2],visible


def interpolate_state(run,elapsed):
    if not len(run.time_s) or not math.isfinite(elapsed) or not run.time_s[0]<=elapsed<=run.time_s[-1]:
        raise ValidationError("timeline","extent","cursor outside result")
    i=int(np.searchsorted(run.time_s,elapsed,side="left"))
    if i==0 or run.time_s[i]==elapsed:
        return run.position_m[i],None if run.velocity_m_s is None else run.velocity_m_s[i],False
    j=i-1
    w=(elapsed-run.time_s[j])/(run.time_s[i]-run.time_s[j])
    r=(1-w)*run.position_m[j]+w*run.position_m[i]
    v=None if run.velocity_m_s is None else (1-w)*run.velocity_m_s[j]+w*run.velocity_m_s[i]
    return r,v,True


@dataclass(frozen=True)
class SceneGeometry:
    run: object
    reference: str
    positions: np.ndarray
    center: np.ndarray
    radius: float


def prepare_scene(run,reference="inertial"):
    r=reference_positions(run,reference)
    center,radius=fit_scene(r)
    if r.flags.writeable:
        r.setflags(write=False)
    center.setflags(write=False)
    return SceneGeometry(run,reference,r,center,radius)


def scene_at(run,index,camera,width,height,*,reference="inertial",trail_limit=2000,
             geometry=None,show_velocity=True,show_acceleration=True,show_trails=True):
    if not 0<=index<len(run.time_s):
        raise ValidationError("scene","index","sample outside result")
    if geometry is None:
        geometry=prepare_scene(run,reference)
    elif geometry.run is not run or geometry.reference!=reference:
        raise ValidationError("scene","identity","geometry does not match run and reference")
    r,center,radius=geometry.positions,geometry.center,geometry.radius
    pixels,depth,visible=project_points(r[index],camera,center,radius,width,height)
    if type(trail_limit) is not int or trail_limit<len(run.body_ids):
        raise ValidationError("scene","trail_limit","budget must fit at least one sample for all bodies")
    count=min(index+1,trail_limit//len(run.body_ids))
    sampled=(np.linspace(0,index,count,dtype=int) if count>1 else np.array([index])) if show_trails else np.empty(0,dtype=int)
    stride=max(1,math.ceil((index+1)/count))
    trails,_,trail_visible=project_points(r[sampled],camera,center,radius,width,height)
    axes=np.stack((center,center+[radius*.25,0,0],center+[0,radius*.25,0],center+[0,0,radius*.25]))
    axis_px,_,axis_visible=project_points(axes,camera,center,radius,width,height)
    vectors={}
    if run.velocity_m_s is not None and (show_velocity or show_acceleration):
        velocity=run.velocity_m_s[index].copy() if show_velocity else None
        acceleration=None
        if show_acceleration and run.project.solver is not None and run.project.solver.kind!="inertial":
            acceleration=accelerations(run.position_m[index],
                np.array([b.mass_kg for b in run.project.bodies]),run.project.gravity)
        for label,v in (("velocity",velocity),("acceleration",acceleration)):
            if v is None:
                continue
            if reference=="barycenter":
                m=np.array([b.mass_kg for b in run.project.bodies])
                v=v-np.average(v,axis=0,weights=m)
            elif reference!="inertial":
                v=v-v[run.body_ids.index(reference)]
            vmax=float(np.max(np.linalg.norm(v,axis=1)))
            if vmax>0:
                tips,_,valid=project_points(r[index]+v/vmax*radius*.18,camera,center,radius,width,height)
                vectors[label]=(tips,valid,vmax)
    return {"pixels":pixels,"depth":depth,"visible":visible,"trails":trails,
            "trail_visible":trail_visible,"radius_m":radius,"center":center,"axis_px":axis_px,
            "axis_visible":axis_visible,"vectors":vectors,
            "order":sorted(range(len(run.body_ids)),key=lambda i:(depth[i],run.body_ids[i])),
            "display_stride":stride,"trail_sample_indices":sampled,"trail_vertices":int(trails.shape[0]*trails.shape[1])}


def sky_rows(run,index):
    if run.project.data["mode"]!="observation":
        return []
    t=float(run.time_s[index])
    return [r for r in run.diagnostics if r["time_s"]==t]


def sky_point(azimuth,altitude,width,height):
    if azimuth is None:
        if altitude>0:
            return width/2,height/2
        return None
    scale=.42*min(width,height)
    radius=(math.pi/2-altitude)/(math.pi/2)*scale
    return width/2+radius*math.sin(azimuth),height/2-radius*math.cos(azimuth)


def angular_plot_degrees(radians,*,unwrap=False):
    """Keep unknown values as gaps; unwrap only contiguous finite segments."""
    values=np.array([np.nan if v is None else math.degrees(v) for v in radians],dtype=float)
    if unwrap:
        valid=np.flatnonzero(np.isfinite(values))
        for segment in np.split(valid,np.where(np.diff(valid)>1)[0]+1):
            if len(segment):
                values[segment]=np.degrees(np.unwrap(np.radians(values[segment])))
    else:
        values[1:][np.abs(np.diff(values))>180]=np.nan
    return values
