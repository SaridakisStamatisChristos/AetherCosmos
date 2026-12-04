import hashlib
import json

import numpy as np
import pytest

from aethercosmos.local_table import load_table,initial_project
from aethercosmos.errors import ValidationError


def test_table(tmp_path):
    csv=tmp_path/"table.csv"
    csv.write_text("time,x,y,z,vx,vy,vz\n0,1,2,3,1,0,0\n3,4,2,3,1,0,0\n7,8,2,3,1,0,0\n")
    side=tmp_path/"table.json"
    side.write_text(json.dumps({"schema_version":1,"sha256":hashlib.sha256(csv.read_bytes()).hexdigest(),
      "target":"synthetic","source":"analytic linear fixture",
      "epoch":{"kind":"astronomical","scale":"tdb","iso":"2025-01-01T00:00:00"},
      "frame":{"axes":"ICRS","origin":"sun","handedness":"right","position_type":"geometric"},
      "units":{"time":"s","position":"km","velocity":"km/s"}}))
    t=load_table(csv,side)
    r,v=t.interpolate([1.5,5])
    np.testing.assert_allclose(r[:,0],[2500,6000])
    np.testing.assert_allclose(v[:,0],1000)
    with pytest.raises(ValidationError):
        t.interpolate([8])
    project=initial_project(t,1.5,source_mass_kg=1e18,target_mass_kg=0,
        solver={"kind":"dop853","duration_s":10,"sample_s":1,"min_separation_m":1})
    assert project.bodies[1].position_m[0]==2500
    assert project.data["provenance"]["origin"]=="derived-dynamics-not-ephemeris"
