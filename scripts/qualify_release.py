"""Produce and validate real full-size scientific media and desktop evidence."""
import json
from pathlib import Path
import platform
import sys
import time

from aethercosmos.bundle import save_bundle, load_bundle
from aethercosmos.experiments import run_experiment
from aethercosmos.render import export_figure, render_video, VideoConfig


def main():
    out=Path("qualification")
    out.mkdir(exist_ok=True)
    start=time.monotonic()
    run=run_experiment("inclined-orbit",{"steps":256})
    assert run.status=="completed",run.metadata
    bundle=save_bundle(run,out/"orbit")
    assert load_bundle(bundle).content_hash==run.content_hash
    export_figure(run,out/"orbit.svg")
    export_figure(run,out/"orbit.png")
    report=render_video(run,out/"orbit.mp4",VideoConfig())
    assert report["frames"]==360
    assert report["width"]==1920 and report["height"]==1080
    assert abs(report["duration_s"]-12)<1/30
    from PySide6.QtWidgets import QApplication
    from aethercosmos.studio import Studio
    app=QApplication.instance() or QApplication([])
    window=Studio(run.project)
    window.show()
    window.show_run(run)
    window.slider.setValue(len(run.time_s)//2)
    app.processEvents()
    assert window.grab().save(str(out/"studio.png"))
    window.close()
    app.processEvents()
    report.update(platform=platform.platform(),python=sys.version,run_hash=run.content_hash,
                  elapsed_s=time.monotonic()-start)
    (out/"qualification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
