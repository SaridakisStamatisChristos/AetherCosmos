import json
from pathlib import Path
import shutil

import pytest

from aethercosmos.experiments import run_experiment
from aethercosmos.render import export_figure,render_video,VideoConfig,frame_times
from aethercosmos.errors import ValidationError
from aethercosmos.interchange import export_exchange,load_exchange,physics_initial_state,math_descriptor


def test_publication_formats(tmp_path):
    r=run_experiment("inclined-orbit",{"steps":32})
    svg=export_figure(r,tmp_path/"Ω figure.svg",width=800,height=480)
    png=export_figure(r,tmp_path/"figure.png",width=800,height=480)
    assert "<svg" in svg.read_text(encoding="utf-8")
    from PIL import Image
    with Image.open(png) as p:
        assert p.size==(800,480)


def test_video_decoded(tmp_path):
    assert shutil.which("ffmpeg") and shutil.which("ffprobe"),"required FFmpeg test lane"
    r=run_experiment("inclined-orbit",{"steps":32})
    cfg=VideoConfig(fps=6,width=640,height=360,seconds=2)
    out=tmp_path/"Ω movie.mp4"
    report=render_video(r,out,cfg)
    assert report["frames"]==12
    assert report["width"]==640
    assert abs(report["duration_s"]-2)<1/6
    assert frame_times(r,12)[-1]==r.time_s[-1]
    with pytest.raises(ValidationError):
        VideoConfig(width=641,height=360).validate()


def test_exchange(tmp_path):
    r=run_experiment("binary-star",{"steps":32})
    p=export_exchange(r,tmp_path/"exchange")
    assert load_exchange(p).content_hash==r.content_hash
    initial=physics_initial_state(r)
    assert initial["bodies"][0]["position_m"]==r.position_m[0,0].tolist()
    assert math_descriptor(1,4)["value_s"]==pytest.approx(16*3.141592653589793)
    manifest=Path(p)/"exchange.json"
    raw=json.loads(manifest.read_text())
    raw["units"]["position"]="km"
    manifest.write_text(json.dumps(raw))
    with pytest.raises(ValidationError):
        load_exchange(p)
