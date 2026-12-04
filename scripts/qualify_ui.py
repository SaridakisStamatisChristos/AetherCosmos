"""Actual offscreen desktop evidence, with explicit scale set by caller."""
import json
import os
import platform
from pathlib import Path
import statistics
import time

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QRawFont
from aethercosmos.experiments import run_experiment
from aethercosmos.studio import Studio
from aethercosmos import simulate
from benchmarks.run import workload


def main():
    out=Path(os.environ.get("AETHER_QUALIFICATION_DIR","qualification"))
    out.mkdir(exist_ok=True)
    app=QApplication.instance() or QApplication([])
    scale=os.environ.get("QT_SCALE_FACTOR","1")
    for name in ("inclined-orbit","binary-star","step-convergence","sun-horizon"):
        run=run_experiment(name,{"samples":25} if name=="sun-horizon" else {"steps":128})
        assert run.status=="completed",run.metadata
        w=Studio(run.project)
        w.resize(1280,720)
        w.show()
        w.show_run(run)
        w.slider.setValue(len(run.time_s)//2)
        app.processEvents()
        font=QRawFont.fromFont(w.run_button.font())
        glyphs=font.glyphIndexesForString('Run 0123 Ω')
        assert font.isValid() and all(glyphs) and len(set(glyphs))>=8
        assert font.alphaMapForGlyph(glyphs[0]).width()>0
        for control in (w.run_button,w.cancel_button,w.play_button,w.slider,w.projection,w.reference):
            assert control.isVisible() and control.width()>0 and control.height()>0
            assert w.rect().contains(control.mapTo(w,control.rect().center()))
        assert w.grab().save(str(out/f"studio-{name}-scale-{scale}.png"))
        w.close()
        app.processEvents()
    if scale=="1":
        p=workload(16,42)
        p["solver"].update(steps_per_sample=8)
        run=simulate(p)
        assert run.status=="completed",run.metadata
        w=Studio(run.project)
        w.resize(1280,720)
        w.show()
        w.show_run(run)
        app.processEvents()
        values=[]
        full_updates=[]
        vertices=[]
        # Exercise 16 bodies and full 2,000-vertex trail budget near trajectory end.
        for i in range(60):
            update_start=time.perf_counter()
            w.slider.setValue(len(run.time_s)-1-i%3)
            t=time.perf_counter()
            w.viewport.repaint()
            w.viewport.grab()
            app.processEvents()
            values.append((time.perf_counter()-t)*1000)
            full_updates.append((time.perf_counter()-update_start)*1000)
            vertices.append(w.viewport.scene['trail_vertices'])
        median=statistics.median(values)
        assert max(vertices)==2000 and min(vertices)>=1984,vertices
        report={"body_count":16,"samples":len(run.time_s),"trail_limit":2000,"frame_ms":values,
                "actual_vertices":vertices,"full_update_ms":full_updates,
                "full_update_median_ms":statistics.median(full_updates),
                "full_update_p95_ms":sorted(full_updates)[56],
                "platform":platform.platform(),"logical_cpus":os.cpu_count(),
                "qt_platform":app.platformName(),
                "median_ms":median,"median_fps":1000/median,"p95_ms":sorted(values)[56],
                "target_fps":30,"target_p95_ms":50,"hosted_runner_not_reference_laptop":bool(os.environ.get("GITHUB_ACTIONS")) or app.platformName()=="offscreen"}
        (out/"viewport-timing.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        print(json.dumps(report))
        w.close()
        app.processEvents()


if __name__=="__main__":
    main()
