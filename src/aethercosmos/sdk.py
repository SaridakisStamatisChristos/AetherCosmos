from pathlib import Path
import os
import tempfile
from typing import Any,Callable,Iterable

from .bundle import save_bundle,check_cancel
from .storage import checked_path
from .errors import ValidationError
from .integrators import simulate_dynamics
from .models import Project,validate_project
from .result import RunResult,CancelToken


def simulate(project: Project | dict[str,Any],on_progress: Callable[[float],None] | None=None,
             cancel_token: CancelToken | None=None) -> RunResult:
    p=validate_project(project)
    if p.data["mode"]=="dynamics":
        return simulate_dynamics(p,on_progress,cancel_token)
    from .astronomy import simulate_astronomy
    return simulate_astronomy(p,on_progress,cancel_token)


def export_run(run: RunResult,destination: str | Path,formats: Iterable[str]=("csv","npz"), *,
               cancel_token: CancelToken | None=None) -> Path:
    check_cancel(cancel_token)
    requested=set(formats)
    if not requested or not requested<={"csv","npz","json","svg","png"}:
        raise ValidationError("formats","unsupported","choose csv,npz,json,svg,png")
    if not requested&{"svg","png"}:
        return save_bundle(run,destination,cancel_token=cancel_token)
    from .render import export_figure
    target=checked_path(destination)
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cosmos-export-",dir=target.parent) as tmp:
        stage=save_bundle(run,Path(tmp)/"bundle",cancel_token=cancel_token)
        for fmt in sorted(requested&{"svg","png"}):
            check_cancel(cancel_token)
            export_figure(run,stage/f"figure.{fmt}")
        check_cancel(cancel_token)
        if target.exists():
            raise FileExistsError(target)
        os.rename(stage,target)
    return target
