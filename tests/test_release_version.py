import json
from importlib.metadata import version

import pytest
from aethercosmos.errors import ValidationError

from aethercosmos import __version__,run_experiment
from aethercosmos.interchange import export_exchange,load_exchange


def test_release_version_and_legacy_exchange(tmp_path):
    assert __version__==version("aethercosmos")=="1.0.0rc1"
    result=run_experiment("circular-orbit",{"steps":32})
    path=export_exchange(result,tmp_path/"exchange")
    envelope=path/"exchange.json"
    raw=json.loads(envelope.read_text(encoding="utf-8"))
    assert raw["producer_version"]==__version__
    raw["producer_version"]="0.1.0.dev0"
    envelope.write_text(json.dumps(raw),encoding="utf-8")
    assert load_exchange(path).content_hash==result.content_hash
    for invalid in ("9.0.0",["1.0.0rc1"],None):
        raw["producer_version"]=invalid
        envelope.write_text(json.dumps(raw),encoding="utf-8")
        with pytest.raises(ValidationError):
            load_exchange(path)
