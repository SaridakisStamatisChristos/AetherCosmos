import numpy as np

from .errors import ValidationError


def norm(v):
    x = np.asarray(v,dtype=np.float64)
    scale = np.max(np.abs(x))
    return float(scale*np.linalg.norm(x/scale)) if scale else 0.0


def normalized(v):
    n = norm(v)
    if not np.isfinite(n) or n == 0:
        raise ValidationError("vector","degenerate","cannot normalize")
    return np.asarray(v,dtype=np.float64)/n


def rz(angle):
    c,s = np.cos(angle),np.sin(angle)
    return np.array([[c,-s,0],[s,c,0],[0,0,1.]])


def rx(angle):
    c,s = np.cos(angle),np.sin(angle)
    return np.array([[1.,0,0],[0,c,-s],[0,s,c]])


def angle_difference(a,b):
    return (a-b+np.pi)%(2*np.pi)-np.pi


def oriented(a,b,normal):
    return float(np.arctan2(np.dot(np.cross(a,b),normalized(normal)),np.dot(a,b))%(2*np.pi))


def circular_state(mu,radius,t):
    n = np.sqrt(mu/radius**3)
    c,s = np.cos(n*t),np.sin(n*t)
    return radius*np.array([c,s,0.]), radius*n*np.array([-s,c,0.])
