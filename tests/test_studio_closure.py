import os
import time

from PySide6.QtWidgets import QApplication
from aethercosmos.studio import Studio
from aethercosmos.experiments import build_experiment


def test_window_lifecycle_and_stale_results():
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    app=QApplication.instance() or QApplication([])
    p=build_experiment("circular-orbit",{"steps":32})
    for i in range(20):
        w=Studio(p)
        w.show()
        app.processEvents()
        if i==0:
            w.request_run()
            new=build_experiment("inclined-orbit",{"steps":32})
            w.set_project(new)
            w.request_run()
            deadline=time.monotonic()+15
            while w.future is not None and time.monotonic()<deadline:
                app.processEvents()
                w.poll()
                time.sleep(.005)
            assert w.active is not None
            assert w.active.project.physics_hash==new.physics_hash
            for index in (0,16,32):
                w.slider.setValue(index)
                assert w.viewport.index==index
            w.editor.setPlainText("{")
            assert not w.run_button.isEnabled()
            assert w.active is None
            w.set_project(new)
        w.close()
        app.processEvents()
        assert not w.poll_timer.isActive()
        assert not w.play_timer.isActive()
        w.deleteLater()
        app.processEvents()
