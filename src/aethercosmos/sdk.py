from pathlib import Path
import os
import tempfile

from .bundle import save_bundle
from .errors import ValidationError
from .integrators import simulate_dynamics
from .models import validate_project


def simulate(project,on_progress=None,cancel_token=None):
    p=validate_project(project)
    if p.data["mode"]=="dynamics":
        return simulate_dynamics(p,on_progress,cancel_token)
    from .astronomy import simulate_astronomy
    return simulate_astronomy(p,on_progress,cancel_token)


def export_run(run,destination,formats=("csv","npz")):
    requested=set(formats)
    if not requested or not requested<={"csv","npz","json","svg","png"}:
        raise ValidationError("formats","unsupported","choose csv,npz,json,svg,png")
    if not requested&{"svg","png"}:
        return save_bundle(run,destination)
    from .render import export_figure
    target=Path(destination)
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cosmos-export-",dir=target.parent) as tmp:
        stage=save_bundle(run,Path(tmp)/"bundle")
        for fmt in sorted(requested&{"svg","png"}):
            export_figure(run,stage/f"figure.{fmt}")
        if target.exists():
            raise FileExistsError(target)
        os.rename(stage,target)
    return target
