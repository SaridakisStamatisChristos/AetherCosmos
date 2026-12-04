"""Install the built wheel in a new venv; do not use source imports."""
import os
from pathlib import Path
import subprocess
import venv
import zipfile


def main():
    root=Path.cwd()
    wheels=list((root/"dist").glob("aethercosmos-*.whl"))
    assert len(wheels)==1,wheels
    with zipfile.ZipFile(wheels[0]) as wheel:
        names=wheel.namelist()
        for notice in ('LICENSE','THIRD_PARTY_NOTICES.md'):
            assert any(n.endswith('/'+notice) and '.dist-info/' in n for n in names),notice
    target=root/"wheel smoke"
    venv.EnvBuilder(with_pip=True).create(target)
    py=target/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    env=dict(os.environ,PIP_NO_INDEX="1")
    def run(*args):
        subprocess.run([str(py),*map(str,args)],check=True,cwd=target,env=env)
    run("-m","pip","install","--no-index","--find-links",root/"wheelhouse","-r",root/"locks/core.txt")
    run("-m","pip","install","--no-index","--no-deps",wheels[0])
    run("-m","pip","check")
    run("-m","aethercosmos.cli","--help")
    run("-m","aethercosmos.cli","experiment","circular-orbit","--set","steps=32","--out",target/"Ω orbit")
    run("-m","aethercosmos.cli","inspect",target/"Ω orbit","--json")
    run(str(root/"scripts/verify_offline.py"))


if __name__=="__main__":
    main()
