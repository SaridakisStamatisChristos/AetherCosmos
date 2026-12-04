import argparse
import importlib.util
import json
import sys

from .bundle import load_bundle, save_bundle
from .errors import MissingCapability, ValidationError
from .experiments import experiment_info, list_experiments, run_experiment
from .models import strict_loads
from .sdk import simulate, export_run
from .storage import load_project


def doctor():
    from importlib.metadata import version,PackageNotFoundError
    from .render import codec_capability
    installed={}
    for name in ("numpy","scipy","astropy","astropy-iers-data","pyerfa","PySide6","matplotlib","pyqtgraph"):
        try:
            installed[name]=version(name)
        except PackageNotFoundError:
            installed[name]=None
    return {"python":sys.version.split()[0],
            "dependencies":{m:importlib.util.find_spec(m) is not None
                            for m in ("numpy","scipy","astropy","PySide6","matplotlib","pyqtgraph")},
            "versions":installed,"video":codec_capability(),
            "qualification":"unverified"}


def emit(obj):
    # ASCII-safe JSON is lossless after decoding, including Unicode filesystem paths.
    print(json.dumps(obj,indent=2,ensure_ascii=True,allow_nan=False))


def emit_error(exc):
    # Diagnostic streams can also be redirected to legacy Windows code pages.
    message=str(exc)
    encoding=getattr(sys.stderr,"encoding",None) or "utf-8"
    print(message.encode(encoding,errors="backslashreplace").decode(encoding),file=sys.stderr)


def run_exit(run,allow_event=False):
    return {"completed":0,"event_stopped":0 if allow_event else 4,"failed":4,
            "cancelled":6,"budget_exceeded":6}[run.status]


def overrides(items):
    result={}
    for item in items:
        key,sep,val=item.partition("=")
        if not sep or not key or key in result:
            raise ValidationError("--set","format","expected unique key=JSON")
        result[key]=strict_loads(val)
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(prog="aethercosmos")
    subs=parser.add_subparsers(dest="command",required=True)
    d=subs.add_parser("doctor")
    d.add_argument("--json",action="store_true")
    v=subs.add_parser("validate")
    v.add_argument("project")
    e=subs.add_parser("experiments").add_subparsers(dest="action",required=True)
    e.add_parser("list")
    show=e.add_parser("show")
    show.add_argument("id")
    x=subs.add_parser("experiment")
    x.add_argument("id")
    x.add_argument("--set",action="append",default=[])
    s=subs.add_parser("simulate")
    s.add_argument("project")
    for p in (s,x):
        p.add_argument("--out",required=True)
        p.add_argument("--allow-event",action="store_true")
    i=subs.add_parser("inspect")
    i.add_argument("run")
    i.add_argument("--json",action="store_true")
    ex=subs.add_parser("export")
    ex.add_argument("run")
    ex.add_argument("--out",required=True)
    ex.add_argument("--format",default="csv,npz")
    for mode in ("ephemeris","sky"):
        a=subs.add_parser(mode)
        a.add_argument("--target",action="append",required=True)
        a.add_argument("--epoch",required=True)
        a.add_argument("--scale",choices=["utc","tai","tt","tdb","ut1"],required=True)
        a.add_argument("--out",required=True)
        if mode=="ephemeris":
            a.add_argument("--center",choices=["ssb","sun","earth"],default="ssb")
        else:
            a.add_argument("--lat",type=float,required=True)
            a.add_argument("--lon",type=float,required=True)
            a.add_argument("--height",type=float,default=0.)
    studio=subs.add_parser("studio")
    studio.add_argument("project",nargs="?")
    render=subs.add_parser("render")
    render.add_argument("run")
    render.add_argument("--mp4",required=True)
    render.add_argument("--fps",type=int,default=30)
    render.add_argument("--width",type=int,default=1920)
    render.add_argument("--height",type=int,default=1080)
    render.add_argument("--seconds",type=float,default=12.)
    exchange=subs.add_parser("exchange")
    exchange.add_argument("run")
    exchange.add_argument("--out",required=True)
    sw=subs.add_parser("sweep")
    sw.add_argument("id")
    sw.add_argument("--grid",required=True)
    sw.add_argument("--out",required=True)
    sw.add_argument("--seed",type=int,default=0)
    args=parser.parse_args(argv)
    try:
        if args.command=="studio":
            try:
                from .studio import launch
            except ImportError as exc:
                raise MissingCapability("install the studio extra") from exc
            return launch(args.project)
        elif args.command=="doctor":
            emit(doctor())
        elif args.command=="validate":
            emit({"physics_hash":load_project(args.project).physics_hash})
        elif args.command=="experiments":
            emit(list_experiments() if args.action=="list" else experiment_info(args.id))
        elif args.command in {"simulate","experiment"}:
            run=simulate(load_project(args.project)) if args.command=="simulate" else run_experiment(args.id,overrides(args.set))
            save_bundle(run,args.out)
            emit({"status":run.status,"hash":run.content_hash,"out":args.out,"metadata":run.metadata})
            return run_exit(run,args.allow_event)
        elif args.command in {"ephemeris","sky"}:
            sky=args.command=="sky"
            raw={"schema_version":1,"project_id":args.command,"title":args.command,
                 "mode":"observation" if sky else "ephemeris",
                 "epoch":{"kind":"astronomical","scale":args.scale,"iso":args.epoch},
                 "frame":{"axes":"GCRS" if sky else "ICRS","origin":"observer" if sky else args.center,
                          "handedness":"right","position_type":"apparent" if sky else "geometric"},
                 "provider":"builtin","targets":args.target,"times_s":[0.]}
            if sky:
                raw["observer"]={"lat_deg":args.lat,"lon_deg":args.lon,"height_m":args.height}
            run=simulate(raw)
            save_bundle(run,args.out)
            emit({"status":run.status,"hash":run.content_hash,"metadata":run.metadata})
            return run_exit(run)
        elif args.command=="inspect":
            r=load_bundle(args.run)
            emit({"status":r.status,"run_hash":r.content_hash,"samples":len(r.time_s),"body_ids":r.body_ids,"metadata":r.metadata})
        elif args.command=="sweep":
            from pathlib import Path
            from .experiments import sweep
            from .interchange import grid_envelope
            from .models import canonical
            from .storage import atomic_write
            target=Path(args.out)
            if target.exists():
                raise FileExistsError(target)
            rows=sweep(args.id,strict_loads(args.grid),seed=args.seed)
            atomic_write(target,canonical(grid_envelope(rows,args.id,args.seed))+b"\n")
            emit({"rows":len(rows),"completed":sum(r["status"]=="completed" for r in rows)})
            return 0 if all(r["status"]=="completed" for r in rows) else 4
        elif args.command=="render":
            from .render import render_video,VideoConfig
            emit(render_video(load_bundle(args.run),args.mp4,VideoConfig(args.fps,args.width,args.height,args.seconds)))
        elif args.command=="exchange":
            from .interchange import export_exchange
            export_exchange(load_bundle(args.run),args.out)
        elif args.command=="export":
            export_run(load_bundle(args.run),args.out,args.format.split(","))
        return 0
    except ValidationError as exc:
        emit_error(exc)
        return 2
    except MissingCapability as exc:
        emit_error(exc)
        return 3
    except OSError as exc:
        emit_error(exc)
        return 5
    except (RuntimeError,FloatingPointError) as exc:
        emit_error(exc)
        return 4
    except KeyboardInterrupt:
        return 130


if __name__=="__main__":
    raise SystemExit(main())
