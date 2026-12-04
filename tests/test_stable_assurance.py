import copy
import pytest

from scripts.stable_qualification import validate_signoff,SPEC_BLOB


def test_signoff_rejects_missing_stale_and_duplicate_evidence():
    ledger={"groups":[{"acceptance_atoms":[{"id":"COS-A1.1"},{"id":"COS-A1.2"}]}]}
    revision="a"*40
    row={"status":"VERIFIED","reviewer":"fixture reviewer","evidence":[
        {"revision":revision,"artifact_sha256":"b"*64,"observation":"fixture only"}]}
    signoff={"revision":revision,"spec_blob":SPEC_BLOB,"reference_desktop_report":"fixture",
             "independent_review_report":"fixture","atoms":[
             {**copy.deepcopy(row),"id":"COS-A1.1"},{**copy.deepcopy(row),"id":"COS-A1.2"}]}
    assert validate_signoff(ledger,signoff,revision)
    for mutation in ("missing","duplicate","stale","falsepass","unreviewed"):
        bad=copy.deepcopy(signoff)
        if mutation=="missing":
            bad["atoms"].pop()
        elif mutation=="duplicate":
            bad["atoms"][1]["id"]=bad["atoms"][0]["id"]
        elif mutation=="stale":
            bad["atoms"][0]["evidence"][0]["revision"]="c"*40
        elif mutation=="falsepass":
            bad["atoms"][0]["status"]="PARTIAL"
        else:
            bad["atoms"][0]["reviewer"]=""
        with pytest.raises(ValueError):
            validate_signoff(ledger,bad,revision)


def test_signoff_rechecks_actual_artifact_bytes(tmp_path):
    import hashlib
    p=tmp_path/"report.json"
    p.write_text("{}")
    rev="d"*40
    ref={"revision":rev,"artifact":"report.json","artifact_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),
         "observation":"synthetic verification fixture"}
    ledger={"groups":[{"acceptance_atoms":[{"id":"COS-A1.1"}]}]}
    data={"revision":rev,"spec_blob":SPEC_BLOB,"reference_desktop_report":ref,"independent_review_report":ref,
          "atoms":[{"id":"COS-A1.1","status":"VERIFIED","reviewer":"fixture","evidence":[ref]}]}
    assert validate_signoff(ledger,data,rev,tmp_path)
    p.write_text("changed")
    with pytest.raises(ValueError):
        validate_signoff(ledger,data,rev,tmp_path)
