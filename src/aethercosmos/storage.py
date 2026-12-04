import os
from pathlib import Path
import tempfile

from .errors import ValidationError
from .models import Project, canonical, strict_loads, validate_project


def checked_path(path):
    p=Path(path)
    if ".." in p.parts or any(q.is_symlink() for q in (p,*p.parents)):
        raise ValidationError("path","unsafe","symlink or traversal path")
    return p


def load_project(path):
    p = checked_path(path)
    if p.is_symlink() or p.suffix.lower() != '.json' or '..' in p.parts:
        raise ValidationError('project','path','regular JSON path without traversal required')
    if p.stat().st_size>2_000_000:
        raise ValidationError("project","budget","file too large")
    return validate_project(strict_loads(p.read_text(encoding="utf-8")))


def atomic_write(path, data: bytes):
    p = checked_path(path)
    if p.is_symlink() or '..' in p.parts:
        raise ValidationError('output','path','symlink or traversal destination')
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp = tempfile.mkstemp(prefix=".aether-",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def save_project(project: Project,path):
    if Path(path).suffix.lower() != '.json':
        raise ValidationError('project','extension','JSON project required')
    atomic_write(path,canonical(validate_project(project).data)+b"\n")
