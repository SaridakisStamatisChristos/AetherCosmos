import math

import numpy as np
import pytest

from aethercosmos import validate_project,simulate
from aethercosmos.errors import ValidationError
from aethercosmos.experiments import build_experiment,run_experiment
from aethercosmos.models import strict_loads
from aethercosmos.elements import orbital_elements,elements_to_state
from aethercosmos.math3d import nondimensional_state,scaled_residual
from aethercosmos.experiment_metrics import measured_summary
from aethercosmos.interchange import export_exchange,load_exchange
from aethercosmos.render import render_video,VideoConfig
from aethercosmos.result import CancelToken


def test_nonfinite_json_role_and_astro_budget():
    with pytest.raises(ValidationError):
        strict_loads('{"x":1e999}')
    raw=build_experiment("circular-orbit").data
    raw["bodies"][0]["role"]="test_particle"
    with pytest.raises(ValidationError):
        validate_project(raw)
    raw=build_experiment("sun-horizon").data
    raw["output"]["max_samples"]=1
    with pytest.raises(ValidationError):
        validate_project(raw)


def test_scaling_and_singular_elements():
    r,v=nondimensional_state([1e7,0,0],[0,1000,0],1e7,1e4)
    assert scaled_residual(r,[1,0,0],1)==0
    assert scaled_residual(v,[0,1,0],1)==0
    radial=orbital_elements([1,0,0],[.5,0,0],1)
    assert radial["inclination_rad"] is None
    circ=orbital_elements([1,0,0],[0,-1,0],1)
    assert circ["raan_rad"] is None
    r,v=elements_to_state(1,1.5,.2,.3,.4,.5,1)
    e=orbital_elements(r,v,1)
    assert e["a_m"]<0 and e["Q_m"] is None and e["period_s"] is None
    with pytest.raises(ValidationError):
        elements_to_state(1,1.5,0,0,0,math.pi,1)


def test_analytic_area_and_endpoint():
    errors=[]
    for n in (64,128,256):
        r=run_experiment("eccentric-orbit",{"steps":n})
        m=measured_summary(r)
        assert r.status=="completed"
        assert m["analytic_endpoint_position_error_m"]/1e7<1e-7
        errors.append(abs(m["analytic_swept_area_m2"]-m["sampled_triangle_area_m2"]))
    assert errors[0]>errors[1]>errors[2]


def test_inertial_and_budget():
    p=build_experiment("circular-orbit").data
    p["model"]["kind"]="inertial"
    p["solver"]={"kind":"inertial","duration_s":100,"sample_s":10}
    r=simulate(p)
    assert r.status=="completed"
    np.testing.assert_array_equal(r.position_m,r.position_m[0]+r.time_s[:,None,None]*r.velocity_m_s[0])
    p["solver"]["max_steps"]=1
    assert simulate(p).status=="budget_exceeded"


def test_exchange_frame_and_video_cancel(tmp_path):
    r=run_experiment("circular-orbit",{"steps":32})
    out=export_exchange(r,tmp_path/"exchange")
    with pytest.raises(ValidationError):
        load_exchange(out,{"axes":"ICRS","origin":"sun","handedness":"right","position_type":"geometric"})
    token=CancelToken()
    token.cancel()
    dest=tmp_path/"cancelled.mp4"
    with pytest.raises(InterruptedError):
        render_video(r,dest,VideoConfig(fps=2,width=640,height=360,seconds=1),cancel_token=token)
    assert not dest.exists()
