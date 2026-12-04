from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import threading
import uuid

import numpy as np

from .errors import ValidationError
from .models import Project, canonical


class ProgressCallbackError(RuntimeError):
    pass


def report_progress(callback,value):
    if callback is not None:
        try:
            callback(float(value))
        except Exception as exc:
            raise ProgressCallbackError(f'progress callback failed: {exc}') from exc


class CancelToken:
    def __init__(self):
        self._event = threading.Event()

    def cancel(self):
        self._event.set()

    @property
    def cancelled(self):
        return self._event.is_set()


def readonly(x, shape=None):
    a = np.asarray(x, dtype="<f8")
    if shape is not None and a.shape != shape:
        raise ValidationError("result", "shape", f"expected {shape}, got {a.shape}")
    if not np.all(np.isfinite(a)):
        raise ValidationError("result", "finite", "nonfinite array")
    # Back by immutable bytes; setflags(write=True) cannot defeat this.
    return np.frombuffer(a.tobytes(order="C"), dtype="<f8").reshape(a.shape)


@dataclass(frozen=True)
class RunResult:
    project: Project
    body_ids: tuple[str, ...]
    time_s: np.ndarray
    position_m: np.ndarray
    velocity_m_s: np.ndarray | None
    status: str
    run_id: str
    _metadata: bytes
    _events: bytes
    _diagnostics: bytes
    _warnings: bytes
    content_hash: str

    @property
    def metadata(self):
        import json
        return json.loads(self._metadata)

    @property
    def events(self):
        import json
        return json.loads(self._events)

    @property
    def diagnostics(self):
        import json
        return json.loads(self._diagnostics)

    @property
    def warnings(self):
        import json
        return json.loads(self._warnings)

    @classmethod
    def create(cls, project, ids, times, positions, velocities, status, *,
               metadata=None, events=(), diagnostics=(), warnings=(), run_id=None):
        if status not in {"completed","event_stopped","cancelled","failed","budget_exceeded"}:
            raise ValidationError("status","enum","unknown run status")
        ids=tuple(ids)
        if not ids or len(set(ids))!=len(ids) or any(not isinstance(i,str) for i in ids):
            raise ValidationError("body_ids","identity","unique string IDs required")
        raw=project.data
        expected_ids=tuple(b.id for b in project.bodies) if raw["mode"]=="dynamics" else tuple(raw["targets"])
        if ids!=expected_ids:
            raise ValidationError("body_ids","identity","result IDs differ from project")
        t=readonly(times)
        if t.ndim!=1 or np.any(np.diff(t)<=0):
            raise ValidationError("time_s","order","expected strictly increasing vector")
        p=readonly(positions,(len(t),len(ids),3))
        v=readonly(velocities,p.shape) if velocities is not None else None
        if len(t) and raw["mode"]=="dynamics" and v is None:
            raise ValidationError("velocity","required","dynamics requires velocity")
        if raw["mode"]=="observation" and v is not None:
            raise ValidationError("velocity","mode","observation does not supply velocity")
        if project.solver is not None:
            grid=np.linspace(0,project.solver.duration_s,round(project.solver.duration_s/project.solver.sample_s)+1)
        else:
            grid=np.asarray(raw['times_s'],dtype=float)
        if status=='completed' and not np.array_equal(t,grid):
            raise ValidationError('time_s','grid','completed result must match full requested grid')
        if status!='completed' and len(t):
            prefix=t[:-1] if status=='event_stopped' else t
            if len(prefix)>len(grid) or not np.array_equal(prefix,grid[:len(prefix)]) or t[-1]>grid[-1]:
                raise ValidationError('time_s','grid','invalid partial result grid')
        if run_id is not None and (not isinstance(run_id,str) or not run_id.strip() or len(run_id)>256):
            raise ValidationError("run_id","identity","bounded nonempty string required")
        if any(not isinstance(x,(list,tuple)) for x in (events,diagnostics,warnings)):
            raise ValidationError("result","metadata","events, diagnostics and warnings must be sequences")
        if any(not isinstance(x,dict) for x in (*events,*diagnostics)) or any(not isinstance(x,str) for x in warnings):
            raise ValidationError("result","metadata","invalid event, diagnostic or warning record")
        if metadata is not None and not isinstance(metadata,dict):
            raise ValidationError('metadata','type','object required')
        if status=="completed":
            expected=project.solver.duration_s if project.solver else project.data["times_s"][-1]
            expected_start=0. if project.solver else raw["times_s"][0]
            if not len(t) or t[0]!=expected_start or t[-1]!=expected:
                raise ValidationError("time_s","extent","completed run must reach requested endpoint")
        meta=dict(metadata or {})
        meta["audit_utc"]=meta.get("audit_utc",datetime.now(timezone.utc).isoformat())
        ev,di,wa=map(canonical,(list(events),list(diagnostics),list(warnings)))
        h=hashlib.sha256(canonical({"physics_hash":project.physics_hash,"ids":ids,"status":status}))
        stable_meta={k:v for k,v in meta.items() if k not in {"audit_utc","wall_seconds","started_utc","finished_utc"}}
        h.update(canonical(stable_meta))
        for x in (t,p,v):
            if x is not None:
                h.update(x.tobytes())
        for x in (ev,di,wa):
            h.update(x)
        return cls(project,ids,t,p,v,status,run_id or str(uuid.uuid4()),canonical(meta),
                   ev,di,wa,h.hexdigest())
