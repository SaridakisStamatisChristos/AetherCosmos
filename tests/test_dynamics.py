import math
from pathlib import Path

import numpy as np
import pytest

from aethercosmos import (load_project, validate_project, simulate, orbital_elements,
                         elements_to_state, CancelToken)
from aethercosmos.bundle import save_bundle, load_bundle
from aethercosmos.elements import elliptic_anomaly, hyperbolic_anomaly, barker_anomaly, analytic_ellipse
from aethercosmos.errors import ValidationError
from aethercosmos.forces import accelerations

EXAMPLE=Path("examples/projects/circular.json")


def project(kind="dop853",steps=256,periods=1):
    p=load_project(EXAMPLE).data
    # SI realization of nondimensional mu=1 with L=10000 m, T=100 s.
    L,T=10000.,100.
    mu=L**3/T**2
    p["bodies"][0].update(mass_kg=mu/p["model"]["G"],radius_m=0.)
    p["bodies"][1].update(position_m=[L,0,0],velocity_m_s=[0,L/T,0])
    duration=2*math.pi*T*periods
    if kind=="verlet":
        p["solver"]={"kind":kind,"step_s":2*math.pi*T/steps,"steps_per_sample":1,
                     "duration_s":duration,"max_steps":steps*periods+10,"min_separation_m":.01}
    else:
        p["solver"]={"kind":kind,"sample_s":duration/steps,"duration_s":duration,
                     "max_steps":10000,"min_separation_m":.01,"rtol":1e-10,
                     "atol_position_m":L*1e-12,"atol_velocity_m_s":L/T*1e-12}
    return p,L,T


def test_adaptive_oracle():
    p,L,T=project()
    run=simulate(p)
    assert run.status=="completed",run.metadata
    phase=run.time_s/T
    expected=np.stack([np.cos(phase),np.sin(phase),np.zeros_like(phase)],axis=1)
    np.testing.assert_allclose(run.position_m[:,1]/L,expected,atol=1e-8,rtol=0)
    assert not run.position_m.flags.writeable


def test_verlet_order():
    errors=[]
    for n in (128,256,512):
        p,L,T=project("verlet",n)
        run=simulate(p)
        assert run.status=="completed"
        errors.append(np.linalg.norm(run.position_m[-1,1]/L-[1,0,0]))
    assert all(1.8<math.log2(x/y)<2.2 for x,y in zip(errors,errors[1:]))


def test_massless_nonbackreaction():
    p,L,T=project("verlet",128)
    p["bodies"][1]["mass_kg"]=p["bodies"][0]["mass_kg"]/3
    a=simulate(p)
    p["bodies"].append({"id":"test","name":"test","mass_kg":0,"radius_m":0,
                        "position_m":[2*L,0,0],"velocity_m_s":[0,L/T/2,0]})
    b=simulate(p)
    np.testing.assert_array_equal(a.position_m,b.position_m[:len(a.time_s),:2])


def test_scalar_force():
    rng=np.random.default_rng(42)
    r=rng.normal(size=(12,3))
    m=rng.uniform(.1,2,size=12)
    m[2]=0
    expected=[]
    for i in range(len(m)):
        expected.append(sum((m[j]*(r[j]-r[i])/np.linalg.norm(r[j]-r[i])**3
                            for j in range(len(m)) if i!=j),np.zeros(3)))
    np.testing.assert_allclose(accelerations(r,m,1.),expected,rtol=2e-13,atol=2e-13)


def test_elements_roundtrip():
    rng=np.random.default_rng(7)
    for _ in range(100):
        p,e,i,o,w,nu=3.,rng.uniform(.01,.9),rng.uniform(.05,3.09),*rng.uniform(0,2*math.pi,3)
        r,v=elements_to_state(p,e,i,o,w,nu,1.)
        el=orbital_elements(r,v,1.)
        rr,vv=elements_to_state(el["p_m"],el["eccentricity"],el["inclination_rad"],
            el["raan_rad"],el["arg_periapsis_rad"],el["true_anomaly_rad"],1.)
        np.testing.assert_allclose(rr,r,rtol=1e-10,atol=1e-10)
        np.testing.assert_allclose(vv,v,rtol=1e-10,atol=1e-10)


@pytest.mark.parametrize("e",[0,.5,.99,.999999])
def test_elliptic_residual(e):
    for m in np.linspace(-20,20,101):
        E=elliptic_anomaly(float(m),e)
        assert abs(E-e*math.sin(E)-math.remainder(m,2*math.pi))<1e-12


def test_open_conics():
    for e in (1.0001,1.5,3):
        for m in (-100,-1,0,1,100):
            H=hyperbolic_anomaly(m,e)
            assert abs(e*math.sinh(H)-H-m)<1e-11*max(1,abs(m))
    D=barker_anomaly(2.,3.,1.)
    assert .5*math.sqrt(27)*(D+D**3/3)==pytest.approx(2,rel=1e-12)
    r,v=analytic_ellipse(3,.6,1,2*math.pi*math.sqrt(27))
    assert r[0]==pytest.approx(1.2,abs=1e-12)


def test_bundle_cancel_and_tamper(tmp_path):
    p,_,_=project("verlet",32)
    token=CancelToken()
    token.cancel()
    assert simulate(p,cancel_token=token).status=="cancelled"
    r=simulate(p)
    path=save_bundle(r,tmp_path/"Ω run")
    rr=load_bundle(path)
    assert rr.content_hash==r.content_hash
    np.testing.assert_array_equal(rr.position_m,r.position_m)
    with pytest.raises(FileExistsError):
        save_bundle(r,path)
    (path/"events.json").write_text("[] ")
    with pytest.raises(ValidationError):
        load_bundle(path)
