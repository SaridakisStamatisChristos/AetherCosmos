"""Stable acceptance properties; independent algebraic references, no production oracle."""
import math

import numpy as np
import pytest

from aethercosmos import simulate,CancelToken
from aethercosmos.elements import analytic_ellipse,orbital_elements,elements_to_state
from aethercosmos.errors import ValidationError
from aethercosmos.experiments import build_experiment,sweep,run_experiment
from aethercosmos.forces import diagnostics,accelerations
from aethercosmos.math3d import rx,rz,circular_state,normalized


def test_rotation_inverse_and_analytic_circle():
    rng=np.random.default_rng(197)
    for yaw,pitch,phase in rng.uniform(-math.pi,math.pi,size=(30,3)):
        R=rx(pitch)@rz(yaw)
        v=rng.normal(size=3)
        np.testing.assert_allclose(R.T@(R@v),v,rtol=0,atol=1e-12)
        r,u=circular_state(1.,1.,phase)
        np.testing.assert_allclose(r,[math.cos(phase),math.sin(phase),0.],atol=1e-12,rtol=0)
        np.testing.assert_allclose(u,[-math.sin(phase),math.cos(phase),0.],atol=1e-12,rtol=0)
    np.testing.assert_array_equal(np.cross([1,0,0],[0,1,0]),[0,0,1])
    with pytest.raises(ValidationError):
        normalized([0,0,0])


def test_elliptic_backward_and_multiple_revolutions():
    a,e,mu=3.,.6,1.
    period=2*math.pi*math.sqrt(a**3/mu)
    for turns in (-11,-1,0,1,13):
        r,v=analytic_ellipse(a,e,mu,(turns+.25)*period,e)
        # mean anomaly is pi/2+e here; E solves E-e sin E=M.
        # independent bracket bisection, not the production anomaly solver
        mean=math.pi/2+e
        lo,hi=0.,math.pi
        for _ in range(100):
            mid=(lo+hi)/2
            if mid-e*math.sin(mid)<mean:
                lo=mid
            else:
                hi=mid
        E=(lo+hi)/2
        expected=a*np.array([math.cos(E)-e,math.sqrt(1-e*e)*math.sin(E),0])
        expected_v=math.sqrt(mu/a)*np.array([-math.sin(E),math.sqrt(1-e*e)*math.cos(E),0])/(1-e*math.cos(E))
        np.testing.assert_allclose(r,expected,rtol=0,atol=1e-10)
        np.testing.assert_allclose(v,expected_v,rtol=0,atol=1e-10)


def test_adaptive_tolerance_and_endpoint_velocity():
    errors=[]
    for tol in (1e-4,1e-7,1e-10):
        p=build_experiment("eccentric-orbit",{"rtol":tol,"steps":32}).data
        p["solver"]["max_step_s"]=p["solver"]["duration_s"]
        r=simulate(p)
        assert r.status=="completed",r.metadata
        rr=r.position_m[:,1]-r.position_m[:,0]
        vv=r.velocity_m_s[:,1]-r.velocity_m_s[:,0]
        errors.append(np.linalg.norm(rr[-1]-rr[0])/1e7+np.linalg.norm(vv[-1]-vv[0])/np.linalg.norm(vv[0]))
        np.testing.assert_array_equal(r.time_s,np.linspace(0,p["solver"]["duration_s"],33))
    assert errors[0]>errors[1]>errors[2],errors
    assert errors[-1]<1e-7
    r=run_experiment("circular-orbit",{"steps":128})
    np.testing.assert_allclose(r.velocity_m_s[-1],r.velocity_m_s[0],rtol=0,atol=np.linalg.norm(r.velocity_m_s[0])*1e-8)


def test_scalar_diagnostic_oracle():
    r=np.array([[1.,2.,3.],[-4.,1.,2.],[2.,-3.,1.]])
    v=np.array([[.3,.5,.7],[-.2,.1,.4],[1.,2.,3.]])
    m=np.array([2.,3.,5.])
    G=.7
    d=diagnostics(r,v,m,G)
    K=sum(m[i]*sum(float(x)**2 for x in v[i])/2 for i in range(3))
    U=-sum(G*m[i]*m[j]/math.dist(r[i],r[j]) for i in range(3) for j in range(i+1,3))
    assert d["energy_J"]==pytest.approx(K+U,rel=1e-12)
    for axis,k in enumerate("xyz"):
        assert d[f"momentum_{k}"]==pytest.approx(sum(m[i]*v[i,axis] for i in range(3)),rel=1e-12)
        assert d[f"com_{k}_m"]==pytest.approx(sum(m[i]*r[i,axis] for i in range(3))/sum(m),rel=1e-12)
        j,k2=(axis+1)%3,(axis+2)%3
        assert d[f"angular_momentum_{k}"]==pytest.approx(sum(m[i]*(r[i,j]*v[i,k2]-r[i,k2]*v[i,j]) for i in range(3)),rel=1e-12)
    with pytest.raises(ValidationError):
        accelerations(r,m,float("nan"))


def test_simultaneous_fixed_contact_and_cancellation():
    p=build_experiment("circular-orbit",{"solver":"verlet","steps":16}).data
    p["bodies"]=[{"id":id,"name":id,"mass_kg":mass,"radius_m":.1,
                  "position_m":[x,0,0],"velocity_m_s":[vx,0,0]}
                 for id,mass,x,vx in (("center",1.,0.,0.),("left",0.,-2.,4.),("right",0.,2.,-4.))]
    p["solver"].update(duration_s=1.,step_s=1.,steps_per_sample=1,min_separation_m=.01)
    r=simulate(p)
    assert r.status=="event_stopped"
    assert len(r.time_s)==1
    assert [e["body_ids"] for e in r.events]==[["center","left"],["center","right"]]
    token=CancelToken()
    token.cancel()
    assert simulate(p,cancel_token=token).status=="cancelled"


def test_planetary_order_and_twelve_row_sweep():
    r=run_experiment("planetary-system",{"planet_count":2,"steps":128})
    assert r.status=="completed"
    center=r.body_ids.index("star")
    a,b=(r.body_ids.index(x) for x in ("planet-1","planet-2"))
    d1=np.linalg.norm(r.position_m[:,a]-r.position_m[:,center],axis=1)
    d2=np.linalg.norm(r.position_m[:,b]-r.position_m[:,center],axis=1)
    assert np.all(d1<d2)
    assert np.max(abs(d1/d1[0]-1))<.02 and np.max(abs(d2/d2[0]-1))<.02
    grid={"radius_m":[1e7,2e7,-1],"steps":[16,24,32,48]}
    a=sweep("circular-orbit",grid,seed=17)
    b=sweep("circular-orbit",grid,seed=17)
    assert a==b
    assert len(a)==12 and [x["row_index"] for x in a]==list(range(12))
    assert sum(x["status"]=="failed" for x in a)==4
    assert all("error" in x and "run_hash" not in x for x in a if x["status"]=="failed")


def test_independent_hyperbola_and_escape_ratio():
    r,v=elements_to_state(3.,1.5,.4,.7,.2,.3,1.)
    e=orbital_elements(r,v,1.)
    assert e["a_m"]==pytest.approx(-3/(1.5**2-1),rel=1e-12)
    assert e["Q_m"] is None
    r=run_experiment("circular-orbit",{"steps":32})
    radius=np.linalg.norm(r.position_m[0,1]-r.position_m[0,0])
    mu=r.project.gravity*r.project.bodies[0].mass_kg
    circular=np.linalg.norm(r.velocity_m_s[0,1]-r.velocity_m_s[0,0])
    assert math.sqrt(2*mu/radius)/circular==pytest.approx(math.sqrt(2),rel=1e-12)
