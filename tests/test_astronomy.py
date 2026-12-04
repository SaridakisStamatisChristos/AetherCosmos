import math
import socket

import numpy as np
import pytest

from aethercosmos.astronomy import parse_epoch, query_ephemeris, observe_sky, geometric_horizon
from aethercosmos.experiments import run_experiment
from aethercosmos.errors import ValidationError
from aethercosmos.bundle import save_bundle,load_bundle

EPOCH={"kind":"astronomical","scale":"utc","iso":"2025-01-01T00:00:00"}


def test_leap_second():
    a=parse_epoch({"kind":"astronomical","scale":"utc","iso":"2016-12-31T23:59:59"})
    b=parse_epoch({"kind":"astronomical","scale":"utc","iso":"2017-01-01T00:00:00"})
    assert (b.tai-a.tai).sec==pytest.approx(2,abs=1e-9)
    assert (a.tai.utc-a).sec==pytest.approx(0,abs=1e-6)


def test_builtin_offline(monkeypatch):
    def deny(*args,**kwargs):
        raise AssertionError("network forbidden")
    monkeypatch.setattr(socket.socket,"connect",deny)
    monkeypatch.setattr(socket,"getaddrinfo",deny)
    b=query_ephemeris(["mars","sun","earth"],[EPOCH],"ssb")
    s=query_ephemeris(["mars","sun","earth"],[EPOCH],"sun")
    assert np.array_equal(s.position_m[:,1],np.zeros((1,3)))
    np.testing.assert_allclose(s.position_m,b.position_m-b.position_m[:,1:2],rtol=1e-12,atol=1e-4)
    q=observe_sky(["sun","moon"],[EPOCH],{"lat_deg":35,"lon_deg":24,"height_m":0})
    assert np.all(np.abs(q.altitude_rad)<=np.pi/2)
    assert np.all((q.azimuth_rad>=0)&(q.azimuth_rad<2*np.pi))
    assert q.provenance["iers_degraded"] is False


def test_spherical_altitude():
    assert geometric_horizon(0,0,0)==(None,pytest.approx(math.pi/2))
    for H in [-2,-1,.1,.8,2.1]:
        a=geometric_horizon(H,.2,.6)[1]
        expect=math.asin(math.sin(.6)*math.sin(.2)+math.cos(.6)*math.cos(.2)*math.cos(H))
        assert a==pytest.approx(expect,abs=1e-10)


def test_unsupported():
    with pytest.raises(ValidationError):
        query_ephemeris(["pluto"],[EPOCH])
    with pytest.raises(ValidationError):
        observe_sky(["sun"],[EPOCH],{"lat_deg":91,"lon_deg":0})
    with pytest.raises(ValidationError):
        observe_sky(["sun"],[{"kind":"astronomical","scale":"utc","iso":"2099-01-01T00:00:00"}],
                    {"lat_deg":35,"lon_deg":24})


@pytest.mark.parametrize("name",["planet-positions","earth-moon","sun-horizon","planet-sky"])
def test_astronomy_presets(name,tmp_path):
    r=run_experiment(name,{"samples":5})
    assert r.status=="completed"
    assert len(r.time_s)==5
    rr=load_bundle(save_bundle(r,tmp_path/name))
    assert rr.content_hash==r.content_hash
    assert rr.metadata["provider"]=="astropy-builtin"
