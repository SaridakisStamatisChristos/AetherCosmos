import json
import hashlib

import numpy as np
import pytest

from aethercosmos import validate_project,simulate,CancelToken,export_run
from aethercosmos.models import strict_loads
from aethercosmos.errors import ValidationError
from aethercosmos.experiments import build_experiment,run_experiment
from aethercosmos.bundle import save_bundle,load_bundle
from aethercosmos.local_table import load_table


@pytest.mark.parametrize("epoch",["2025-02-30T00:00:00","2025-01-01T25:00:00","not-a-date"])
def test_invalid_epoch_at_project_boundary(epoch):
    raw=build_experiment("sun-horizon").data
    raw["epoch"]["iso"]=epoch
    with pytest.raises(ValidationError):
        validate_project(raw)


def test_underflow_and_invalid_target():
    with pytest.raises(ValidationError):
        strict_loads('{"x":1e-999}')
    raw=build_experiment("planet-positions").data
    raw["targets"]=["pluto"]
    with pytest.raises(ValidationError):
        validate_project(raw)


@pytest.mark.parametrize("name",["circular-orbit","sun-horizon"])
def test_callback_failure_is_not_completed(name):
    p=build_experiment(name,{"steps":32} if name=="circular-orbit" else {"samples":3})
    def fail(_):
        raise KeyError("consumer stopped")
    result=simulate(p,on_progress=fail)
    assert result.status=="failed"
    assert "progress callback failed" in result.metadata["termination_reason"]
    assert np.isfinite(result.position_m).all()


def test_sdk_export_cancellation(tmp_path):
    r=run_experiment("circular-orbit",{"steps":32})
    token=CancelToken()
    token.cancel()
    with pytest.raises(InterruptedError):
        export_run(r,tmp_path/"cancel",["csv","svg"],cancel_token=token)
    assert not list(tmp_path.iterdir())


def test_diagnostic_csv_rehash_does_not_hide_tampering(tmp_path):
    r=run_experiment("circular-orbit",{"steps":32})
    root=save_bundle(r,tmp_path/"run")
    path=root/"diagnostics.csv"
    lines=path.read_text().splitlines()
    fields=lines[1].split(",")
    fields[0]="12345"
    lines[1]=",".join(fields)
    path.write_text("\n".join(lines)+"\n")
    manifest=root/"manifest.json"
    data=json.loads(manifest.read_text())
    data["files"]["diagnostics.csv"]=hashlib.sha256(path.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(data))
    (root/"checksums.sha256").write_text("".join(
        f"{hashlib.sha256((root/key).read_bytes()).hexdigest()}  {key}\n"
        for key in sorted(set(data["files"])|{"manifest.json"})))
    with pytest.raises(ValidationError,match="diagnostic table disagrees"):
        load_bundle(root)


@pytest.mark.parametrize("content",["time,x,y,z\n0,1,2,3\n0,2,2,3\n",
                                    "time,x,y,z\n0,1e308,2,3\n1,2,2,3\n",
                                    "wrong,x,y,z\n0,1,2,3\n1,2,2,3\n"])
def test_malformed_local_table(content,tmp_path):
    path=tmp_path/"table.csv"
    path.write_text(content)
    side=tmp_path/"table.json"
    side.write_text(json.dumps({"schema_version":1,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
      "target":"fixture","source":"analytic","epoch":{"kind":"astronomical","scale":"tdb","iso":"2025-01-01T00:00:00"},
      "frame":{"axes":"ICRS","origin":"sun","handedness":"right","position_type":"geometric"},
      "units":{"time":"s","position":"km"}}))
    with pytest.raises(ValidationError):
        load_table(path,side)
