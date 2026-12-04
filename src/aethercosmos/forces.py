import numpy as np

from .errors import ValidationError


class Singularity(RuntimeError):
    pass


def accelerations(r,masses,G):
    r=np.asarray(r,dtype=np.float64)
    m=np.asarray(masses,dtype=np.float64)
    if m.ndim!=1 or not 1<=m.size<=256 or not np.isfinite(G) or G<=0:
        raise ValidationError("force","domain","positive finite G and 1..256 masses required")
    if r.shape!=(len(m),3) or not np.isfinite(r).all() or not np.isfinite(m).all() or np.any(m<0):
        raise ValidationError("force","domain","invalid position/mass array")
    a=np.zeros_like(r)
    massive=np.flatnonzero(m>0)
    # Massive pair reduction does not depend on zero-mass particle count or ordering.
    for k,i in enumerate(massive):
        j=massive[k+1:]
        d=r[j]-r[i]
        s=np.einsum("ij,ij->i",d,d)
        if np.any(s<=0):
            raise Singularity("coincident massive bodies")
        w=G*d/(s*np.sqrt(s))[:,None]
        a[i]+=np.sum(w*m[j,None],axis=0)
        a[j]-=w*m[i]
    for i in np.flatnonzero(m==0):
        d=r[massive]-r[i]
        s=np.einsum("ij,ij->i",d,d)
        if np.any(s<=0):
            raise Singularity("test particle coincides with source")
        a[i]=np.sum(G*d*m[massive,None]/(s*np.sqrt(s))[:,None],axis=0)
    if not np.isfinite(a).all():
        raise Singularity("nonfinite gravitational acceleration")
    return a


def diagnostics(r,v,m,G):
    massive=np.flatnonzero(m>0)
    if len(massive)==0:
        return {}
    rr,vv,mm=r[massive],v[massive],m[massive]
    K=float(np.sum(.5*mm*np.einsum("ij,ij->i",vv,vv)))
    U=0.
    for k,i in enumerate(massive):
        j=massive[k+1:]
        d=np.linalg.norm(r[j]-r[i],axis=1)
        if np.any(d==0):
            raise Singularity("undefined potential")
        U-=float(np.sum(G*m[i]*m[j]/d))
    P=np.sum(mm[:,None]*vv,axis=0)
    L=np.sum(mm[:,None]*np.cross(rr,vv),axis=0)
    R=np.sum(mm[:,None]*rr,axis=0)/np.sum(mm)
    return {"kinetic_J":K,"potential_J":float(U),"energy_J":float(K+U),
            **{f"momentum_{k}":float(x) for k,x in zip("xyz",P)},
            **{f"angular_momentum_{k}":float(x) for k,x in zip("xyz",L)},
            **{f"com_{k}_m":float(x) for k,x in zip("xyz",R)}}
