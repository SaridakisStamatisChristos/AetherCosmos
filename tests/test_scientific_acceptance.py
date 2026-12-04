"""Independent closed-form trajectory and conservation checks in SI-scaled units."""
import math

import numpy as np
import pytest

from aethercosmos import simulate, load_project


L, T = 1e4, 100.
MU = L**3/T**2


def fixture(r, v, duration, *, kind="dop853", steps=128, fraction=0.):
    p = load_project("examples/projects/circular.json").data
    m = MU/p["model"]["G"]
    p["bodies"][0].update(mass_kg=m*(1-fraction), radius_m=0.,
                          position_m=(-fraction*L*np.asarray(r)).tolist(),
                          velocity_m_s=(-fraction*L/T*np.asarray(v)).tolist())
    p["bodies"][1].update(mass_kg=m*fraction, radius_m=0.,
                          position_m=((1-fraction)*L*np.asarray(r)).tolist(),
                          velocity_m_s=((1-fraction)*L/T*np.asarray(v)).tolist())
    duration *= T
    p["solver"] = {"kind":kind,"duration_s":duration,"max_steps":max(steps+10,10000),
                   "min_separation_m":.01}
    if kind == "dop853":
        p["solver"].update(sample_s=duration/steps,rtol=1e-11,
                           atol_position_m=L*1e-13,atol_velocity_m_s=L/T*1e-13)
    else:
        p["solver"].update(step_s=duration/steps,steps_per_sample=1)
    return p


def check_state(run, r, v, tol):
    assert run.status == "completed", run.metadata
    np.testing.assert_allclose((run.position_m[-1,1]-run.position_m[-1,0])/L,
                               r, atol=tol, rtol=0)
    np.testing.assert_allclose((run.velocity_m_s[-1,1]-run.velocity_m_s[-1,0])*T/L,
                               v, atol=tol, rtol=0)


@pytest.mark.parametrize("E",[.7,2*math.pi])
def test_eccentric_ellipse(E):
    e=.6
    q=1-e
    r=[math.cos(E)-e,math.sqrt(1-e*e)*math.sin(E),0.]
    v=np.array([-math.sin(E),math.sqrt(1-e*e)*math.cos(E),0.])/(1-e*math.cos(E))
    run=simulate(fixture([q,0,0],[0,math.sqrt((1+e)/q),0],E-e*math.sin(E)))
    check_state(run,r,v,1e-7)


def test_hyperbola():
    e,H=1.5,.9
    d=e*math.cosh(H)-1
    r=[e-math.cosh(H),math.sqrt(e*e-1)*math.sinh(H),0.]
    v=np.array([-math.sinh(H),math.sqrt(e*e-1)*math.cosh(H),0.])/d
    run=simulate(fixture([e-1,0,0],[0,math.sqrt(e*e-1)/(e-1),0],e*math.sinh(H)-H))
    check_state(run,r,v,1e-7)


def test_parabola():
    D=.8
    dt=math.sqrt(2)*(1+D*D)
    run=simulate(fixture([1,0,0],[0,math.sqrt(2),0],math.sqrt(2)*(D+D**3/3)))
    check_state(run,[1-D*D,2*D,0],[-2*D/dt,2/dt,0],1e-7)


def test_binary_conservation():
    p=fixture([1,0,0],[0,1,0],20*math.pi,kind="verlet",steps=10240,fraction=.75)
    run=simulate(p)
    assert run.status=="completed",run.metadata
    r=run.position_m/L
    v=run.velocity_m_s*T/L
    f=np.array([.25,.75])
    com=np.sum(r*f[None,:,None],axis=1)
    energy=.5*np.sum(np.sum(v*v,axis=2)*f,axis=1)-f.prod()/np.linalg.norm(r[:,1]-r[:,0],axis=1)
    angular=np.sum(np.cross(r,v)*f[None,:,None],axis=1)
    assert np.max(np.linalg.norm(com,axis=1))<1e-10
    assert np.max(np.abs((energy-energy[0])/energy[0]))<2e-5
    assert np.max(np.linalg.norm(angular-angular[0],axis=1))/np.linalg.norm(angular[0])<1e-10
    check_state(simulate(fixture([1,0,0],[0,1,0],2*math.pi,fraction=.75)),[1,0,0],[0,1,0],1e-8)


def test_radial_contact():
    # Released from rest at r=L; r=L/2 corresponds to theta=pi/4.
    theta=math.pi/4
    expected=(theta+math.sin(2*theta)/2)/math.sqrt(2)
    p=fixture([1,0,0],[0,0,0],1.)
    p["bodies"][0]["radius_m"]=L/2
    run=simulate(p)
    assert run.status=="event_stopped",run.metadata
    assert abs(run.time_s[-1]/T-expected)<1e-7
    assert abs(np.linalg.norm(run.position_m[-1,1]-run.position_m[-1,0])/L-.5)<1e-7


def test_equilateral_three_body():
    p=fixture([1,0,0],[0,1,0],2*math.pi)
    mass=math.sqrt(3)*MU/p["model"]["G"]
    bodies=[]
    expected=[]
    for i in range(3):
        a=2*math.pi*i/3
        r=[math.cos(a),math.sin(a),0.]
        v=[-math.sin(a),math.cos(a),0.]
        expected.append(r)
        bodies.append({"id":f"b{i}","name":f"b{i}","mass_kg":mass,"radius_m":0.,
                       "position_m":(L*np.array(r)).tolist(),"velocity_m_s":(L/T*np.array(v)).tolist()})
    p["bodies"]=bodies
    run=simulate(p)
    assert run.status=="completed",run.metadata
    np.testing.assert_allclose(run.position_m[-1]/L,expected,rtol=0,atol=1e-6)
