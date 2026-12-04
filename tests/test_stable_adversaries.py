import math

import numpy as np
import pytest

from aethercosmos import validate_project,simulate
from aethercosmos.astronomy import parse_epoch
from aethercosmos.errors import ValidationError
from aethercosmos.elements import orbital_elements
from aethercosmos.experiments import build_experiment,run_experiment
from aethercosmos.integrators import scan_contact_segment
from aethercosmos.result import RunResult
from aethercosmos.scene import angular_plot_degrees
from aethercosmos.interchange import export_exchange,load_exchange
import json


def test_schema_and_run_metadata_boundaries():
    p=build_experiment("circular-orbit",{"steps":32})
    for key,value in (("id","primary"),("position_m",[1,2]),("mass_kg",-1)):
        raw=p.data
        raw["bodies"][1][key]=value
        with pytest.raises(ValidationError):
            validate_project(raw)
    raw=p.data
    raw["bodies"][0]["mass_kg"]=0
    with pytest.raises(ValidationError):
        validate_project(raw)
    raw=p.data
    raw["solver"]["sample_s"]*=1.01
    with pytest.raises(ValidationError):
        validate_project(raw)
    r=simulate(p)
    rr=simulate(p)
    assert r.content_hash==rr.content_hash
    for meta in ([],{"invalid":float("nan")}):
        with pytest.raises(ValidationError):
            RunResult.create(p,r.body_ids,r.time_s,r.position_m,r.velocity_m_s,"completed",metadata=meta)
    assert not r.position_m.flags.writeable
    with pytest.raises(ValueError):
        r.position_m.setflags(write=True)


def test_near_escape_and_unsupported_ut1():
    r=[1.,0.,0.]
    v=[0.,math.sqrt(2)*(1+1e-12),0.]
    assert orbital_elements(r,v,1.)["classification"]=="near-parabolic"
    with pytest.raises(ValidationError):
        parse_epoch({"kind":"astronomical","scale":"ut1","iso":"2099-01-01T00:00:00"})


def test_adaptive_segment_ambiguity_is_interval_not_root():
    # An independently defined straight line crosses a tiny circle between
    # the 17 scan times; both scan endpoints are outside it.
    def dense(t):
        return np.array([0.,0.,0.,t-.03125,0.,0.,0.,0.,0.,1.,0.,0.])
    roots,uncertain=scan_contact_segment(dense,0.,1.,2,[(0,1,.005)])
    assert not roots
    assert uncertain==[(0.,.0625,0,1)]
    # Another radius creates a transverse bracket at an analytic entry time.
    def incoming(t):
        return np.array([0.,0.,0.,1.-t,0.,0.,0.,0.,0.,-1.,0.,0.])
    roots,uncertain=scan_contact_segment(incoming,0.,1.,2,[(0,1,.4)])
    assert not uncertain
    assert roots[0][0]==pytest.approx(.6,abs=1e-12)


def test_angle_wrap_and_nulls():
    a=[math.radians(359),math.radians(1),math.radians(2),None,math.radians(359),math.radians(1)]
    np.testing.assert_allclose(angular_plot_degrees(a),[359,np.nan,2,np.nan,359,np.nan],atol=1e-12)
    np.testing.assert_allclose(angular_plot_degrees(a,unwrap=True),[359,361,362,np.nan,359,361],atol=1e-12)


def test_unknown_exchange_schema_rejected(tmp_path):
    p=export_exchange(run_experiment("circular-orbit",{"steps":32}),tmp_path/"exchange")
    f=p/"exchange.json"
    d=json.loads(f.read_text())
    d["schema"]="aether.trajectory.v999"
    f.write_text(json.dumps(d))
    with pytest.raises(ValidationError):
        load_exchange(p)
