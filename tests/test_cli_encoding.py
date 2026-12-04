"""Exercise the actual CLI with a strict legacy redirected Windows code page."""
import json
import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize("encoding",["cp1252","ascii"])
def test_unicode_bundle_under_legacy_stdout(tmp_path,encoding):
    path=tmp_path/"Ω τροχιά"
    env=dict(os.environ,PYTHONIOENCODING=encoding+":strict")
    def run(*args):
        return subprocess.run([sys.executable,"-m","aethercosmos.cli",*args],
                              env=env,capture_output=True,timeout=60)
    result=run("experiment","circular-orbit","--set","steps=32","--out",str(path))
    assert result.returncode==0,result.stderr
    payload=json.loads(result.stdout)
    assert payload["out"]==str(path)
    assert payload["status"]=="completed"
    inspected=run("inspect",str(path),"--json")
    assert inspected.returncode==0,inspected.stderr
    assert json.loads(inspected.stdout)["run_hash"]==payload["hash"]
    missing=run("inspect",str(tmp_path/"不存在 Ω"))
    assert missing.returncode==5,missing.stderr
    assert b"Traceback" not in missing.stderr
    assert missing.stderr
