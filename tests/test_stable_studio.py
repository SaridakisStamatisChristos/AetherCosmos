import os
import time
import json

import numpy as np
import pytest
from PySide6.QtWidgets import QApplication,QFileDialog

from aethercosmos.studio import Studio
from aethercosmos.experiments import build_experiment,run_experiment
from aethercosmos.bundle import load_bundle


def await_job(app,w):
    deadline=time.monotonic()+20
    while w.future is not None and time.monotonic()<deadline:
        app.processEvents()
        w.poll()
        time.sleep(.005)
    assert w.future is None


@pytest.mark.parametrize("name",["inclined-orbit","binary-star","step-convergence","sun-horizon"])
def test_four_desktop_workflows(name,tmp_path,monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    app=QApplication.instance() or QApplication([])
    p=build_experiment(name,{"samples":9} if name=="sun-horizon" else {"steps":32})
    w=Studio(p)
    w.show()
    w.request_run()
    await_job(app,w)
    assert w.active is not None and w.active.status=="completed"
    if name=="sun-horizon":
        assert w.plot_kind.currentText()=="Altitude"
        w.plot_kind.setCurrentText("Azimuth unwrapped")
        assert w.plot.listDataItems()
    else:
        w.plot_kind.setCurrentText("Energy")
        _,y=w.plot.listDataItems()[0].getData()
        np.testing.assert_array_equal(y,[r["energy_J"] for r in w.active.diagnostics])
        w.plot_kind.setCurrentText("Angular momentum error")
        assert w.plot.listDataItems()
    r=w.active
    for i in (0,len(r.time_s)//2,len(r.time_s)-1):
        w.slider.setValue(i)
        info=json.loads(w.inspector.toPlainText())
        assert info["time_s"]==r.time_s[i]
        assert info["position_m"]==r.position_m[i,0].tolist()
    original=r.content_hash
    w.reference.setCurrentText(r.body_ids[-1])
    assert w.active.content_hash==original
    dest=tmp_path/"Ω result"
    monkeypatch.setattr(QFileDialog,"getSaveFileName",lambda *a:(str(dest),""))
    w.save_run()
    await_job(app,w)
    assert load_bundle(dest).content_hash==original
    figure=tmp_path/"figure.svg"
    monkeypatch.setattr(QFileDialog,"getSaveFileName",lambda *a:(str(figure),""))
    w.save_figure()
    assert "<svg" in figure.read_text(encoding="utf-8")
    key="lat_deg" if name=="sun-horizon" else "radius_m"
    w.param_fields[key][1].setText("40" if name=="sun-horizon" else "20000000")
    w.apply_parameters()
    assert w.active is None
    w.request_run()
    await_job(app,w)
    assert w.active is not None and w.active.status=="completed"
    assert w.active.project.physics_hash!=r.project.physics_hash
    w.saved_text=w.editor.toPlainText()
    w.close()
    app.processEvents()


def test_undefined_apoapsis_plot():
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    app=QApplication.instance() or QApplication([])
    r=run_experiment("escape-speed",{"steps":32})
    w=Studio(r.project)
    w.show_run(r)
    w.plot_kind.setCurrentText("Apoapsis")
    assert "Undefined" in w.plot.plotItem.titleLabel.text
    w.close()
    app.processEvents()
