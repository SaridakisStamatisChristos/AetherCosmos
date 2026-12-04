import numpy as np

from aethercosmos.astronomy import query_ephemeris,parse_epoch
from aethercosmos.experiments import run_experiment,sweep

EPOCH={"kind":"astronomical","scale":"tdb","iso":"2025-01-01T00:00:00"}


def test_frame_triangle_and_antisymmetry():
    earth=query_ephemeris(["sun","mars"],[EPOCH],"earth")
    sun=query_ephemeris(["earth","mars"],[EPOCH],"sun")
    for a,b in [(earth.position_m,sun.position_m),(earth.velocity_m_s,sun.velocity_m_s)]:
        scale=max(np.linalg.norm(a),np.linalg.norm(b))
        assert np.linalg.norm(a[:,0]+b[:,0])/scale<1e-12
        assert np.linalg.norm(a[:,1]-a[:,0]-b[:,1])/scale<1e-12


def test_two_part_epoch():
    t=parse_epoch(EPOCH)
    x=parse_epoch({"kind":"astronomical","scale":"tdb","jd1":float(t.jd1),"jd2":float(t.jd2)})
    assert abs((t-x).sec)<1e-6


def test_polar_day_and_astronomy_sweep():
    r=run_experiment("sun-horizon",{"epoch":"2025-06-21T00:00:00","lat_deg":85.,"samples":25})
    assert r.status=="completed"
    assert all(x["altitude_rad"]>0 for x in r.diagnostics)
    rows=sweep("sun-horizon",{"lat_deg":[0.,35.],"samples":[3]})
    assert all(x["status"]=="completed" for x in rows)
