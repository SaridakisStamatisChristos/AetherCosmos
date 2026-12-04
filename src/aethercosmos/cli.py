import argparse
import importlib.util
import json
import shutil
import sys

from .errors import ValidationError
from .storage import load_project


def doctor():
    return {"python":sys.version.split()[0],
            "dependencies":{m:importlib.util.find_spec(m) is not None
                            for m in ("numpy","scipy","astropy","PySide6","matplotlib","pyqtgraph")},
            "ffmpeg":shutil.which("ffmpeg"),"ffprobe":shutil.which("ffprobe"),
            "qualification":"unverified"}


def main(argv=None):
    parser=argparse.ArgumentParser(prog="aethercosmos")
    subs=parser.add_subparsers(dest="command",required=True)
    d=subs.add_parser("doctor")
    d.add_argument("--json",action="store_true")
    v=subs.add_parser("validate")
    v.add_argument("project")
    args=parser.parse_args(argv)
    try:
        if args.command=="doctor":
            print(json.dumps(doctor(),indent=2))
        elif args.command=="validate":
            print(json.dumps({"physics_hash":load_project(args.project).physics_hash}))
        return 0
    except ValidationError as exc:
        print(str(exc),file=sys.stderr)
        return 2
    except OSError as exc:
        print(str(exc),file=sys.stderr)
        return 5


if __name__=="__main__":
    raise SystemExit(main())
