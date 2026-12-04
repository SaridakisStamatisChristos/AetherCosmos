import csv
import json
import math

import numpy as np
import pytest

from aethercosmos import simulate,load_project,save_project,CancelToken
from aethercosmos.bundle import save_bundle,load_bundle,sha
from aethercosmos.errors import ValidationError
from aethercosmos.experiments import build_experiment,run_experiment,sweep,list_experiments
from aethercosmos.forces import accelerations
from aethercosmos.integrators import verlet_step,swept_contacts
from aethercosmos.units import convert
from aethercosmos.cli import main


def test_atomic_fault(tmp_path,monkeypatch):
    p=load_project("examples/projects/circular.json")
    path=tmp_path/"space Ω.json"
    save_project(p,path)
    original=path.read_bytes()
    def fail(*args):
        raise PermissionError("locked target")
    monkeypatch.setattr("aethercosmos.storage.os.replace",fail)
    with pytest.raises(PermissionError):
        save_project(p,path)
    assert path.read_bytes()==original
    assert list(tmp_path.iterdir())==[path]


def test_units_roundtrip():
    for value in (1e-200,1.,1e150):
        assert convert(convert(value,"rad","deg"),"deg","rad")==pytest.approx(value,rel=2e-15,abs=0)
    with pytest.raises(ValidationError):
        convert(5e-324,"m","AU")


def test_reversible_verlet():
    def force(x):
        return -x/np.linalg.norm(x)**3
    r=np.array([1.,0.,0.])
    v=np.array([0.,1.,0.])
    a=force(r)
    for h in [.01]*100+[-.01]*100:
        r,v,a=verlet_step(r,v,a,h,force)
    np.testing.assert_allclose(r,[1,0,0],atol=1e-10,rtol=0)
    np.testing.assert_allclose(v,[0,1,0],atol=1e-10,rtol=0)


def test_massless_long_run():
    r=run_experiment("circular-orbit",{"solver":"verlet","steps":1024,"periods":20})
    assert r.status=="completed",r.metadata
    assert max(x["secondary_energy_scaled_error"] for x in r.diagnostics)<=2e-5
    assert max(x["secondary_angular_momentum_scaled_error"] for x in r.diagnostics)<=1e-10


@pytest.mark.parametrize("n",[2,8,16,32])
def test_force_oracle_sizes(n):
    rng=np.random.default_rng(42+n)
    r=rng.normal(size=(n,3))
    m=rng.uniform(.1,2,size=n)
    actual=accelerations(r,m,1.)
    expected=np.array([sum((m[j]*(r[j]-r[i])/np.linalg.norm(r[j]-r[i])**3
        for j in range(n) if i!=j),np.zeros(3)) for i in range(n)])
    scale=max(np.linalg.norm(expected,axis=1))
    assert np.max(np.linalg.norm(actual-expected,axis=1))/scale<=2e-13
    f=actual*m[:,None]
    assert np.linalg.norm(f.sum(axis=0))/np.sum(np.linalg.norm(f,axis=1))<=1e-14


def test_translation_and_permutation():
    opts={"solver":"verlet","steps":512,"offset_m":0.,"boost_m_s":0.}
    p=build_experiment("barycentric-translation",opts).data
    a=simulate(p)
    p["bodies"].reverse()
    b=simulate(p)
    assert a.content_hash==b.content_hash
    c=run_experiment("barycentric-translation",{**opts,"offset_m":1e6,"boost_m_s":100.})
    assert a.status==b.status==c.status=="completed"
    np.testing.assert_allclose((a.position_m[:,1]-a.position_m[:,0])/1e7,
        (c.position_m[:,1]-c.position_m[:,0])/1e7,atol=1e-9,rtol=0)


def test_crossing_guard():
    r0=np.array([[0.,0,0],[-2,0,0],[2,0,0]])
    r1=np.array([[0.,0,0],[2,0,0],[-2,0,0]])
    assert swept_contacts(r0,r1,[(0,1,.1),(0,2,.1)])==[(0,1),(0,2)]


def test_sweep_cli(tmp_path):
    p=tmp_path/"sweep.json"
    assert main(["sweep","circular-orbit","--grid",'{"radius_m":[10000000,20000000],"steps":[32]}',"--out",str(p)])==0
    rows=json.loads(p.read_text())["rows"]
    assert len(rows)==2
    assert math.log(rows[1]["duration_s"]/rows[0]["duration_s"])/math.log(2)==pytest.approx(1.5,abs=.01)
    token=CancelToken()
    token.cancel()
    assert all(r["status"]=="cancelled" for r in sweep("circular-orbit",{"steps":[32,64]},cancel_token=token))


@pytest.mark.parametrize("name",list_experiments())
def test_gallery_all(name):
    overrides={"samples":5} if name in {"planet-positions","earth-moon","sun-horizon","planet-sky"} else {"steps":64}
    r=run_experiment(name,overrides)
    assert r.status=="completed",r.metadata
    assert len(r.time_s)>1


@pytest.mark.parametrize("name",["circular-orbit","planet-positions","sun-horizon"])
def test_csv_independent_and_rehashed_corruption(name,tmp_path):
    run=run_experiment(name,{"steps":32} if name=="circular-orbit" else {"samples":5})
    root=save_bundle(run,tmp_path/"run")
    with (root/"trajectory.csv").open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==len(run.time_s)*len(run.body_ids)
    np.testing.assert_array_equal([float(x["x_m"]) for x in rows],run.position_m[:,:,0].ravel())
    assert load_bundle(root).content_hash==run.content_hash
    path=root/"trajectory.csv"
    lines=path.read_text().splitlines()
    fields=lines[1].split(",")
    fields[2]=str(float(fields[2])+1e5)
    lines[1]=",".join(fields)
    path.write_text("\n".join(lines)+"\n")
    manifest=root/"manifest.json"
    m=json.loads(manifest.read_text())
    m["files"]["trajectory.csv"]=sha(path)
    manifest.write_text(json.dumps(m))
    with pytest.raises(ValidationError):
        load_bundle(root)
