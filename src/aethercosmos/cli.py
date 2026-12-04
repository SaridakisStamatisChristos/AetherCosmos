import argparse
import importlib.util
import json
import shutil
import sys

from .bundle import load_bundle, save_bundle
from .errors import MissingCapability, ValidationError
from .experiments import experiment_info, list_experiments, run_experiment
from .models import strict_loads
from .sdk import simulate, export_run
from .storage import load_project


def doctor():
    return {"python":sys.version.split()[0],
            "dependencies":{m:importlib.util.find_spec(m) is not None
                            for m in ("numpy","scipy","astropy","PySide6","matplotlib","pyqtgraph")},
            "ffmpeg":shutil.which("ffmpeg"),"ffprobe":shutil.which("ffprobe"),
            "qualification":"unverified"}


def emit(obj):
    print(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False))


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
    args=parser.parse_args(argv)
    try:
        if args.command=="doctor":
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
        elif args.command=="inspect":
            r=load_bundle(args.run)
            emit({"status":r.status,"run_hash":r.content_hash,"samples":len(r.time_s),"body_ids":r.body_ids,"metadata":r.metadata})
        elif args.command=="export":
            export_run(load_bundle(args.run),args.out,args.format.split(","))
        return 0
    except ValidationError as exc:
        print(str(exc),file=sys.stderr)
        return 2
    except MissingCapability as exc:
        print(str(exc),file=sys.stderr)
        return 3
    except OSError as exc:
        print(str(exc),file=sys.stderr)
        return 5
    except (RuntimeError,FloatingPointError) as exc:
        print(str(exc),file=sys.stderr)
        return 4
    except KeyboardInterrupt:
        return 130


if __name__=="__main__":
    raise SystemExit(main())
