import json
import hashlib

import numpy as np
import pytest

from aethercosmos import CancelToken,load_project,save_project
from aethercosmos.bundle import save_bundle,load_bundle
from aethercosmos.errors import ValidationError
from aethercosmos.experiments import run_experiment
from aethercosmos.interchange import export_exchange,load_exchange


def rehash(root,name):
    manifest=root/"manifest.json"
    data=json.loads(manifest.read_text(encoding="utf-8"))
    data["files"][name]=hashlib.sha256((root/name).read_bytes()).hexdigest()
    manifest.write_text(json.dumps(data),encoding="utf-8")
    keys=sorted(set(data["files"])|{"manifest.json"})
    (root/"checksums.sha256").write_text("".join(
        f"{hashlib.sha256((root/key).read_bytes()).hexdigest()}  {key}\n" for key in keys),encoding="utf-8")


def test_cancelled_staged_bundle_does_not_publish(tmp_path,monkeypatch):
    run=run_experiment("circular-orbit",{"steps":32})
    existing=save_bundle(run,tmp_path/"original")
    token=CancelToken()
    from aethercosmos import bundle
    original=bundle.trajectory_csv
    def cancel_after_csv(*args,**kwargs):
        original(*args,**kwargs)
        token.cancel()
    monkeypatch.setattr(bundle,"trajectory_csv",cancel_after_csv)
    with pytest.raises(InterruptedError):
        save_bundle(run,tmp_path/"new",cancel_token=token)
    assert list(tmp_path.iterdir())==[existing]
    assert load_bundle(existing).content_hash==run.content_hash


def test_exchange_atomic_failure(tmp_path,monkeypatch):
    run=run_experiment("circular-orbit",{"steps":32})
    def fail(*args):
        raise PermissionError("locked")
    monkeypatch.setattr("aethercosmos.interchange.atomic_write",fail)
    with pytest.raises(PermissionError):
        export_exchange(run,tmp_path/"new")
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("experiment",["circular-orbit","planet-positions","sun-horizon"])
def test_independent_npz_and_csv_sidecars(experiment,tmp_path):
    run=run_experiment(experiment,{"steps":32} if experiment=="circular-orbit" else {"samples":3})
    root=export_exchange(run,tmp_path/"Ω exchange")
    with np.load(root/"states.npz",allow_pickle=False) as data:
        np.testing.assert_array_equal(data["time_s"],run.time_s)
        np.testing.assert_array_equal(data["position_m"],run.position_m)
        assert tuple(data["body_ids"])==run.body_ids
    assert load_exchange(root).content_hash==run.content_hash
    side=root/"trajectory.csv.json"
    raw=json.loads(side.read_text(encoding="utf-8"))
    raw["units"]["position"]="km"
    side.write_text(json.dumps(raw),encoding="utf-8")
    rehash(root,"trajectory.csv.json")
    with pytest.raises(ValidationError,match="sidecar"):
        load_bundle(root)


def test_archive_rejects_rehashed_object_dtype(tmp_path):
    root=save_bundle(run_experiment("circular-orbit",{"steps":32}),tmp_path/"run")
    np.savez(root/"states.npz",body_ids=np.array(["primary","secondary"],dtype=object),
             time_s=np.zeros(1),position_m=np.zeros((1,2,3)))
    rehash(root,"states.npz")
    with pytest.raises(ValidationError,match="unsafe NPY"):
        load_bundle(root)


def test_project_invalid_save_preserves_previous(tmp_path):
    p=load_project("examples/projects/circular.json")
    dest=tmp_path/"project.json"
    save_project(p,dest)
    before=dest.read_bytes()
    raw=p.data
    raw["schema_version"]=999
    with pytest.raises(ValidationError):
        save_project(raw,dest)
    assert dest.read_bytes()==before
    with pytest.raises(ValidationError):
        load_project(tmp_path/"../project.json")
