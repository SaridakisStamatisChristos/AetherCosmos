"""Pinned NASA/JPL data; no network or same-provider expected values."""
import json
from pathlib import Path

import numpy as np
import pytest

from aethercosmos.astronomy import query_ephemeris,observe_sky
from aethercosmos.units import AU

FIXTURE=json.loads((Path(__file__).parent/"fixtures/horizons-2025-01-01.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("record",FIXTURE["references"],ids=lambda r:r["target"])
def test_horizons_reference(record):
    name=record["target"]
    ref=np.array(record["reference"])
    if name in {"mars","jupiter"}:
        epoch={"kind":"astronomical","scale":"tdb","iso":"2025-01-01T00:00:00"}
        actual=query_ephemeris([name],[epoch],"ssb").position_m[0,0]/AU
        error=float(np.linalg.norm(actual-ref))
        assert record["threshold"]==.01
    else:
        epoch={"kind":"astronomical","scale":"utc","iso":FIXTURE["sky_epoch_utc"]}
        sky=observe_sky([name],[epoch],FIXTURE["site"])
        az,alt=sky.azimuth_rad[0,0],sky.altitude_rad[0,0]
        ea,el=np.radians(ref)
        error=float(np.degrees(np.arccos(np.clip(np.sin(alt)*np.sin(el)+
                 np.cos(alt)*np.cos(el)*np.cos(az-ea),-1,1))))
        assert record["threshold"]==1.
    print(f"HORIZONS {name}: {error:.12g} {record['unit']} limit={record['threshold']}")
    assert error<=record["threshold"]
