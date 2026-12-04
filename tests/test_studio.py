import os
import time

from PySide6.QtWidgets import QApplication
from aethercosmos.studio import Studio
from aethercosmos.experiments import build_experiment
from aethercosmos.storage import load_project,save_project


def test_studio_run_and_edit(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    app=QApplication.instance() or QApplication([])
    p=build_experiment("circular-orbit",{"steps":32})
    window=Studio(p)
    window.show()
    app.processEvents()
    assert window.current_project().physics_hash==p.physics_hash
    window.form_fields["mass_kg"].setText("2e24")
    window.apply_body()
    assert window.current_project().physics_hash!=p.physics_hash
    window.editor.undo()
    assert window.current_project().physics_hash==p.physics_hash
    path=tmp_path/"Ω project.json"
    save_project(window.current_project(),path)
    assert load_project(path).physics_hash==p.physics_hash
    window.request_run()
    deadline=time.monotonic()+15
    while window.future is not None and time.monotonic()<deadline:
        app.processEvents()
        window.poll()
        time.sleep(.01)
    assert window.active is not None
    assert window.active.status=="completed"
    window.slider.setValue(16)
    assert window.viewport.index==16
    window.grab().save(str(tmp_path/"studio.png"))
    assert (tmp_path/"studio.png").stat().st_size>10000
    window.saved_text=window.editor.toPlainText()
    window.close()
    app.processEvents()
