"""Offline astronomy. No implicit remote kernel or Earth-orientation acquisition."""
from contextlib import contextmanager
from dataclasses import dataclass
from importlib.metadata import version
import hashlib
import threading
import warnings

import numpy as np

from .errors import MissingCapability, ValidationError
from .models import Epoch, Frame, number, validate_project
from .result import RunResult, readonly,report_progress,ProgressCallbackError

TARGETS=("sun","moon","mercury","venus","earth","mars","jupiter","saturn","uranus","neptune",
         "earth-moon-barycenter")
_LOCK=threading.RLock()


def _dependencies():
    try:
        from astropy import units as u
        from astropy.time import Time, TimeDelta
        from astropy.utils import iers
        from astropy.utils import data
    except ImportError as exc:
        raise MissingCapability("install the astronomy extra") from exc
    iers.conf.auto_download=False
    iers.conf.iers_degraded_accuracy="error"
    data.conf.allow_internet=False
    return u,Time,TimeDelta,iers


def parse_epoch(epoch):
    u,Time,_,iers=_dependencies()
    e=epoch if isinstance(epoch,Epoch) else Epoch.parse(epoch)
    if e.kind!="astronomical":
        raise ValidationError("epoch","kind","astronomical epoch required")
    try:
        if e.iso is not None:
            t=Time(e.iso,format="isot",scale=e.scale)
        else:
            t=Time(e.jd1,e.jd2,format="jd",scale=e.scale)
        if e.scale=="ut1":
            with _earth_orientation(t) as _:
                t=t.utc
        if not np.all(np.isfinite(t.jd)):
            raise ValueError("nonfinite epoch")
        return t
    except (ValueError,iers.IERSRangeError) as exc:
        raise ValidationError("epoch","time",str(exc)) from exc


@contextmanager
def _earth_orientation(times):
    u,_,_,iers=_dependencies()
    table=iers.IERS_B.open(iers.IERS_B_FILE)
    lo,hi=map(float,(table["MJD"][0].to_value(u.day),table["MJD"][-1].to_value(u.day)))
    with _LOCK,iers.earth_orientation_table.set(table):
        if np.any(times.utc.mjd<lo) or np.any(times.utc.mjd>=hi):
            raise ValidationError("epoch","iers_coverage",f"final IERS-B data covers MJD [{lo},{hi})")
        with open(iers.IERS_B_FILE,"rb") as f:
            data_hash=hashlib.file_digest(f,"sha256").hexdigest()
        yield {"iers_source":"bundled IERS-B final Earth orientation","iers_version":version("astropy-iers-data"),
               "iers_mjd_min":lo,"iers_mjd_max_exclusive":hi,"iers_sha256":data_hash,
               "iers_degraded":False}


def _time_vector(epochs):
    _,Time,_,_=_dependencies()
    if isinstance(epochs,Time):
        t=epochs
    else:
        if isinstance(epochs,(dict,Epoch)):
            epochs=[epochs]
        if not 1<=len(epochs)<=10000:
            raise ValidationError("epochs","size","1..10000 epochs required")
        ts=[parse_epoch(e).tdb for e in epochs]
        t=Time([x.jd1 for x in ts],[x.jd2 for x in ts],format="jd",scale="tdb")
    if t.isscalar:
        t=t.reshape((1,))
    if t.ndim!=1 or not 1<=len(t)<=10000:
        raise ValidationError("epochs","shape","bounded one-dimensional epoch vector required")
    if np.any(t.tdb.jyear<1900) or np.any(t.tdb.jyear>=2100):
        raise ValidationError("epochs","coverage","builtin model restricted to 1900–2099")
    return t


def _targets(targets):
    if isinstance(targets,str):
        targets=[targets]
    result=tuple(targets)
    if not 1<=len(result)<=16 or len(set(result))!=len(result) or not set(result)<=set(TARGETS):
        raise ValidationError("targets","unsupported","unique supported builtin target names required")
    return result


def _metadata():
    return {"provider":"astropy-builtin","astropy_version":version("astropy"),
            "pyerfa_version":version("pyerfa"),"iers_data_version":version("astropy-iers-data"),
            "model_validity":"Restricted application domain 1900–2099; approximate, not flight-grade.",
            "time_scale":"tdb","source_url":"https://docs.astropy.org/en/stable/coordinates/solarsystem.html"}


@dataclass(frozen=True)
class EphemerisResult:
    targets: tuple[str,...]
    epochs_tdb_jd1: np.ndarray
    epochs_tdb_jd2: np.ndarray
    position_m: np.ndarray
    velocity_m_s: np.ndarray
    frame: Frame
    provenance: dict


def query_ephemeris(targets,epochs,center="ssb",provider="builtin"):
    if provider!="builtin":
        raise ValidationError("provider","unsupported","only local builtin provider admitted")
    u,_,_,_=_dependencies()
    from astropy.coordinates import get_body_barycentric_posvel
    ids=_targets(targets)
    t=_time_vector(epochs)
    if center not in {"ssb","sun","earth"}:
        raise ValidationError("center","unsupported","choose ssb, sun or earth")
    with _LOCK:
        if center=="ssb":
            rp=rv=np.zeros((len(t),3))
        else:
            cp,cv=get_body_barycentric_posvel(center,t,ephemeris="builtin")
            rp=cp.xyz.to_value(u.m).T
            rv=cv.xyz.to_value(u.m/u.s).T
        positions=[]
        velocities=[]
        for target in ids:
            if target==center:
                positions.append(np.zeros_like(rp))
                velocities.append(np.zeros_like(rv))
            else:
                p,v=get_body_barycentric_posvel(target,t,ephemeris="builtin")
                positions.append(p.xyz.to_value(u.m).T-rp)
                velocities.append(v.xyz.to_value(u.m/u.s).T-rv)
    return EphemerisResult(ids,readonly(t.tdb.jd1),readonly(t.tdb.jd2),
               readonly(np.stack(positions,axis=1)),readonly(np.stack(velocities,axis=1)),
               Frame("ICRS",center),{**_metadata(),"position_type":"geometric","center":center})


@dataclass(frozen=True)
class Observer:
    lat_deg: float
    lon_deg: float
    height_m: float

    @classmethod
    def parse(cls,obj):
        if isinstance(obj,cls):
            obj={"lat_deg":obj.lat_deg,"lon_deg":obj.lon_deg,"height_m":obj.height_m}
        if not isinstance(obj,dict):
            raise ValidationError("observer","type","observer object required")
        return cls(number(obj.get("lat_deg"),"observer.latitude",-90,90),
                   number(obj.get("lon_deg"),"observer.longitude",-180,180),
                   number(obj.get("height_m",0),"observer.height",-1000,100000))


@dataclass(frozen=True)
class SkyResult:
    targets: tuple[str,...]
    position_m: np.ndarray
    ra_rad: np.ndarray
    dec_rad: np.ndarray
    altitude_rad: np.ndarray
    azimuth_rad: np.ndarray
    azimuth_defined: np.ndarray
    provenance: dict


def observe_sky(targets,epochs,observer,refraction=False):
    if refraction is not False:
        raise ValidationError("refraction","unsupported","initial release uses zero pressure")
    u,_,_,_=_dependencies()
    from astropy.coordinates import EarthLocation,AltAz,get_body
    site=Observer.parse(observer)
    ids=_targets(targets)
    if "earth" in ids or "earth-moon-barycenter" in ids:
        raise ValidationError("targets","observer","Earth/EMB excluded from local sky")
    t=_time_vector(epochs)
    loc=EarthLocation.from_geodetic(site.lon_deg*u.deg,site.lat_deg*u.deg,site.height_m*u.m)
    arr=[[] for _ in range(6)]
    with _earth_orientation(t) as quality:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            for target in ids:
                apparent=get_body(target,t,loc,ephemeris="builtin")
                horizon=apparent.transform_to(AltAz(obstime=t,location=loc,pressure=0*u.hPa))
                altitude=horizon.alt.to_value(u.rad)
                azimuth=horizon.az.to_value(u.rad)%(2*np.pi)
                defined=np.abs(np.cos(altitude))>1e-12
                for bucket,value in zip(arr,(apparent.cartesian.xyz.to_value(u.m).T,
                        apparent.ra.to_value(u.rad)%(2*np.pi),apparent.dec.to_value(u.rad),
                        altitude,np.where(defined,azimuth,0.),defined)):
                    bucket.append(value)
        meta={**_metadata(),**quality,"observer":{"lat_deg":site.lat_deg,"lon_deg":site.lon_deg,
              "height_m":site.height_m,"datum":"WGS84"},
              "equatorial_frame":"observer-dependent GCRS apparent",
              "horizon_frame":"AltAz; azimuth east from north; zero pressure",
              "position_type":"apparent; light travel time accounted by Astropy",
              "warnings":[str(w.message) for w in caught]}
    p,ra,dec,alt,az,defined=(readonly(np.stack(x,axis=1)) for x in arr)
    return SkyResult(ids,p,ra,dec,alt,az,defined,meta)


def geometric_horizon(hour_angle,declination,latitude):
    """Pure spherical geometric oracle path, no refraction or precession."""
    H,d,p=map(float,(hour_angle,declination,latitude))
    if not np.isfinite([H,d,p]).all() or abs(d)>np.pi/2 or abs(p)>np.pi/2:
        raise ValidationError("horizon","domain","invalid angular coordinates")
    east=-np.cos(d)*np.sin(H)
    north=np.sin(d)*np.cos(p)-np.cos(d)*np.cos(H)*np.sin(p)
    up=np.sin(p)*np.sin(d)+np.cos(p)*np.cos(d)*np.cos(H)
    alt=float(np.arctan2(up,np.hypot(east,north)))
    az=None if np.hypot(east,north)<1e-12 else float(np.arctan2(east,north)%(2*np.pi))
    return az,alt


def simulate_astronomy(project,on_progress=None,cancel_token=None):
    p=validate_project(project)
    raw=p.data
    mode=raw["mode"]
    if mode not in {"ephemeris","observation"}:
        raise ValidationError("mode","astronomy","astronomy project required")
    _,_,TimeDelta,_=_dependencies()
    t=np.asarray(raw["times_s"],dtype=float)
    ids=_targets(raw["targets"])
    if cancel_token is not None and cancel_token.cancelled:
        return RunResult.create(p,ids,[],np.empty((0,len(ids),3)),None,"cancelled")
    times=parse_epoch(p.epoch).tdb+TimeDelta(t,format="sec",scale="tdb")
    positions=[]
    velocities=[]
    rows=[]
    done=[]
    meta={}
    status="completed"
    for start in range(0,len(t),64):
        if cancel_token is not None and cancel_token.cancelled:
            status="cancelled"
            break
        end=min(start+64,len(t))
        if mode=="ephemeris":
            q=query_ephemeris(ids,times[start:end],p.frame.origin)
            p.frame.require_compatible(q.frame)
            positions.append(q.position_m)
            velocities.append(q.velocity_m_s)
            meta=q.provenance
        else:
            p.frame.require_compatible(Frame("GCRS","observer",position_type="apparent"))
            q=observe_sky(ids,times[start:end],raw["observer"])
            positions.append(q.position_m)
            meta=q.provenance
            for k,elapsed in enumerate(t[start:end]):
                for j,target in enumerate(ids):
                    defined=bool(q.azimuth_defined[k,j])
                    rows.append({"time_s":float(elapsed),"body_id":target,
                        "ra_rad":float(q.ra_rad[k,j]),"dec_rad":float(q.dec_rad[k,j]),
                        "altitude_rad":float(q.altitude_rad[k,j]),
                        "azimuth_rad":float(q.azimuth_rad[k,j]) if defined else None,
                        "azimuth_undefined_reason":None if defined else "zenith/nadir"})
        done.extend(t[start:end])
        try:
            report_progress(on_progress,end/len(t))
        except ProgressCallbackError as exc:
            status='failed'
            meta={**meta,'termination_reason':str(exc)}
            break
    return RunResult.create(p,ids,done,np.concatenate(positions) if positions else np.empty((0,len(ids),3)),
           np.concatenate(velocities) if velocities else None,status,metadata=meta,diagnostics=rows,
           warnings=meta.get("warnings",[]))
