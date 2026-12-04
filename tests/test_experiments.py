import math

import numpy as np
import pytest

from aethercosmos import list_experiments
from aethercosmos.cli import main
from aethercosmos.experiments import build_experiment, sweep, swept_area
from aethercosmos.errors import ValidationError
from aethercosmos.bundle import load_bundle


def test_gallery():
    assert len(list_experiments())>=12
    for name in list_experiments():
        p=build_experiment(name)
        assert p.data["provenance"]["experiment"]==name


def test_period_scaling():
    a=build_experiment("circular-orbit",{"radius_m":1e7})
    b=build_experiment("circular-orbit",{"radius_m":4e7})
    assert b.solver.duration_s/a.solver.duration_s==pytest.approx(8.,rel=1e-12)


def test_cli_vertical(tmp_path):
    out=tmp_path/"orbit"
    assert main(["experiment","circular-orbit","--set","steps=32","--out",str(out)])==0
    assert main(["inspect",str(out),"--json"])==0
    assert load_bundle(out).status=="completed"


def test_sweep_failure_rows():
    rows=sweep("circular-orbit",{"radius_m":[1e7,-1,2e7],"steps":[16,24,32,40]})
    assert len(rows)==12
    assert sum(x["status"]=="failed" for x in rows)==4
    assert sum(x["status"]=="completed" for x in rows)==8


def test_areas():
    true=math.pi
    errors=[]
    for n in (33,65,129):
        t=np.linspace(0,2*math.pi,n)
        x=np.stack((np.cos(t),np.sin(t),np.zeros_like(t)),axis=1)
        errors.append(abs(sum(swept_area(x))-true))
    assert errors[0]>errors[1]>errors[2]


def test_bad_override():
    with pytest.raises(ValidationError):
        build_experiment("circular-orbit",{"steps":True})
