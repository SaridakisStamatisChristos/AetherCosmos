import math

import numpy as np
from scipy.optimize import brentq

from .errors import ValidationError
from .math3d import norm, oriented, rx, rz


def orbital_elements(relative_r_m,relative_v_m_s,mu_m3_s2):
    r,v=np.asarray(relative_r_m,dtype=float),np.asarray(relative_v_m_s,dtype=float)
    mu=float(mu_m3_s2)
    if r.shape!=(3,) or v.shape!=(3,) or not np.isfinite(r).all() or not np.isfinite(v).all() or not math.isfinite(mu) or mu<=0:
        raise ValidationError("orbit","domain","finite 3-vectors and positive mu required")
    radius=norm(r)
    if radius<=0:
        raise ValidationError("orbit","singularity","zero radius")
    speed=norm(v)
    h=np.cross(r,v)
    hn=norm(h)
    energy=speed**2/2-mu/radius
    evec=np.cross(v,h)/mu-r/radius
    e=norm(evec)
    p=hn**2/mu
    scale=speed**2/2+mu/radius
    near=abs(energy)/scale<=1e-10
    classification="near-parabolic" if near and energy!=0 else ("parabolic" if energy==0 else ("elliptic" if energy<0 else "hyperbolic"))
    a=None if energy==0 else -mu/(2*energy)
    result={"classification":classification,"energy_m2_s2":energy,"eccentricity":e,
            "eccentricity_vector":evec.tolist(),"angular_momentum_m2_s":h.tolist(),"p_m":p,
            "a_m":a,"q_m":p/(1+e),"Q_m":p/(1-e) if e<1 and energy<0 else None,
            "period_s":2*math.pi*math.sqrt(a**3/mu) if a is not None and a>0 else None,
            "inclination_rad":None,"raan_rad":None,"arg_periapsis_rad":None,
            "true_anomaly_rad":None,"argument_latitude_rad":None,"true_longitude_rad":None,
            "longitude_periapsis_rad":None,"undefined":{}}
    def undef(*keys,reason):
        result["undefined"].update({key:reason for key in keys})
    if result["Q_m"] is None:
        undef("Q_m",reason="unbound or degenerate orbit")
    if a is None:
        undef("a_m",reason="zero specific energy")
    if result["period_s"] is None:
        undef("period_s",reason="unbound orbit")
    if hn<=1e-12*radius*max(speed,math.sqrt(mu/radius)):
        undef("inclination_rad","raan_rad","arg_periapsis_rad","true_anomaly_rad",
              "argument_latitude_rad","true_longitude_rad","longitude_periapsis_rad",
              reason="radial or near radial state")
        return result
    n=np.cross([0.,0.,1.],h)
    nn=norm(n)
    result["inclination_rad"]=math.atan2(math.hypot(h[0],h[1]),h[2])
    circular=e<=1e-10
    equatorial=nn<=1e-10*hn
    if not equatorial:
        result["raan_rad"]=float(math.atan2(n[1],n[0])%(2*math.pi))
    else:
        undef("raan_rad",reason="equatorial plane")
    if circular:
        undef("arg_periapsis_rad","true_anomaly_rad","longitude_periapsis_rad",reason="circular orbit")
        if equatorial:
            result["true_longitude_rad"]=float(math.atan2(r[1],r[0])%(2*math.pi))
            undef("argument_latitude_rad",reason="equatorial plane")
        else:
            result["argument_latitude_rad"]=oriented(n,r,h)
            undef("true_longitude_rad",reason="use argument of latitude")
    else:
        result["true_anomaly_rad"]=oriented(evec,r,h)
        undef("argument_latitude_rad","true_longitude_rad",reason="eccentric orbit")
        if equatorial:
            result["longitude_periapsis_rad"]=float(math.atan2(evec[1],evec[0])%(2*math.pi))
            undef("arg_periapsis_rad",reason="equatorial plane; inertial longitude supplied")
        else:
            result["arg_periapsis_rad"]=oriented(n,evec,h)
            undef("longitude_periapsis_rad",reason="use RAAN and argument of periapsis")
    return result


def elements_to_state(p_m,eccentricity,inclination_rad,raan_rad,arg_periapsis_rad,true_anomaly_rad,mu_m3_s2):
    p,e,i,o,w,nu,mu=map(float,(p_m,eccentricity,inclination_rad,raan_rad,arg_periapsis_rad,true_anomaly_rad,mu_m3_s2))
    if not all(map(math.isfinite,(p,e,i,o,w,nu,mu))) or p<=0 or e<0 or mu<=0 or not 0<=i<=math.pi:
        raise ValidationError("elements","domain","invalid conic elements")
    d=1+e*math.cos(nu)
    if d<=0:
        raise ValidationError("true_anomaly","branch","nonphysical conic branch")
    rot=rz(o)@rx(i)@rz(w)
    r=rot@(p/d*np.array([math.cos(nu),math.sin(nu),0.]))
    v=rot@(math.sqrt(mu/p)*np.array([-math.sin(nu),e+math.cos(nu),0.]))
    if not np.isfinite(r).all() or not np.isfinite(v).all():
        raise ValidationError("elements","finite","nonfinite result")
    return r,v


def elliptic_anomaly(mean,e):
    if not math.isfinite(mean) or not 0<=e<1 or abs(mean)>1e8:
        raise ValidationError("mean_anomaly","domain","outside resolvable elliptic domain")
    m=math.remainder(mean,2*math.pi)
    if e==0 or m==0:
        return m
    return brentq(lambda x:x-e*math.sin(x)-m,-math.pi,math.pi,xtol=5e-15,rtol=1e-15)


def hyperbolic_anomaly(mean,e):
    if not math.isfinite(mean) or not math.isfinite(e) or not 1<e<=1e6 or abs(mean)>1e8:
        raise ValidationError("mean_anomaly","domain","outside hyperbolic domain")
    if mean==0:
        return 0.
    m=abs(mean)
    hi=max(1.,math.asinh(m/e)+2.)
    root=brentq(lambda x:e*math.sinh(x)-x-m,0.,hi,xtol=5e-15,rtol=1e-15)
    return math.copysign(root,mean)


def barker_anomaly(elapsed,p,mu):
    if p<=0 or mu<=0 or not all(map(math.isfinite,(elapsed,p,mu))):
        raise ValidationError("barker","domain","positive p and mu required")
    # Solve D+D^3/3 = 2 t sqrt(mu/p^3) via hyperbolic identity.
    b=2*elapsed*math.sqrt(mu/p**3)
    return 2*math.sinh(math.asinh(1.5*b)/3)


def analytic_ellipse(a,e,mu,elapsed,mean0=0.,inclination=0.,raan=0.,arg_periapsis=0.):
    if not 0<=e<1 or a<=0 or mu<=0:
        raise ValidationError("ellipse","domain","bound orbit required")
    E=elliptic_anomaly(mean0+math.sqrt(mu/a**3)*elapsed,e)
    nu=2*math.atan2(math.sqrt(1+e)*math.sin(E/2),math.sqrt(1-e)*math.cos(E/2))
    return elements_to_state(a*(1-e*e),e,inclination,raan,arg_periapsis,nu,mu)


def conic_curve(p,e,mu,*,max_radius=None,samples=512,inclination=0.,raan=0.,arg_periapsis=0.):
    if type(samples) is not int or not 2<=samples<=100000 or p<=0 or e<0:
        raise ValidationError("curve","domain","invalid sample or conic")
    if e<1:
        bound=math.pi
    else:
        if max_radius is None or not math.isfinite(max_radius) or max_radius<=p/(1+e):
            raise ValidationError("curve","extent","open conic requires finite maximum radius")
        bound=math.acos((p/max_radius-1)/e)
    return np.array([elements_to_state(p,e,inclination,raan,arg_periapsis,float(nu),mu)[0]
                     for nu in np.linspace(-bound,bound,samples)])
