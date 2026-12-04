import json
from pathlib import Path

import numpy as np
import pytest

from aethercosmos import load_project, save_project, validate_project
from aethercosmos.errors import ValidationError
from aethercosmos.math3d import rx, rz, angle_difference
from aethercosmos.models import strict_loads
from aethercosmos.units import AU, convert

EXAMPLE = Path("examples/projects/circular.json")


def test_units():
    assert AU==149597870700
    assert convert(convert(123456.78,"m","km"),"km","m")==pytest.approx(123456.78,rel=2e-15)
    with pytest.raises(ValidationError):
        convert(1,"day","m")


def test_hash_and_atomic(tmp_path):
    p=load_project(EXAMPLE)
    data=p.data
    data["view"]={"zoom":2}
    assert validate_project(data).physics_hash==p.physics_hash
    data["bodies"][0]["mass_kg"]*=2
    assert validate_project(data).physics_hash!=p.physics_hash
    save_project(p,tmp_path/"Ω project.json")
    assert load_project(tmp_path/"Ω project.json").physics_hash==p.physics_hash


@pytest.mark.parametrize("text",['{"x":1,"x":2}','{"x":NaN}','{"x":Infinity}'])
def test_json_reject(text):
    with pytest.raises(ValidationError):
        strict_loads(text)


@pytest.mark.parametrize("bad",[True,-1,float("nan"),1e100])
def test_bad_mass(bad):
    p=json.loads(EXAMPLE.read_text())
    p["bodies"][0]["mass_kg"]=bad
    with pytest.raises(ValidationError):
        validate_project(p)


def test_rotations():
    for a in np.linspace(-np.pi,np.pi,19):
        for r in (rx(a),rz(a)):
            np.testing.assert_allclose(r.T@r,np.eye(3),atol=1e-13)
            assert np.linalg.det(r)==pytest.approx(1,abs=1e-13)
    assert angle_difference(0.01,2*np.pi-0.01)==pytest.approx(.02)
