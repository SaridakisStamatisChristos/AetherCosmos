"""Explicit developer-only acquisition; never imported by the runtime.

Acquire immutable raw Horizons responses and compare fixed predeclared tolerances.
Network failure is a failed acquisition, never substituted with Astropy output.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np

from aethercosmos.astronomy import query_ephemeris,observe_sky
from aethercosmos.units import AU

URL="https://ssd.jpl.nasa.gov/api/horizons.api"
EPOCH_TDB={"kind":"astronomical","scale":"tdb","iso":"2025-01-01T00:00:00"}
EPOCH_UTC={"kind":"astronomical","scale":"utc","iso":"2025-01-01T12:00:00"}
SITE={"lat_deg":35.,"lon_deg":24.,"height_m":0.}


def queries():
    common={"format":"json","OBJ_DATA":"'NO'","MAKE_EPHEM":"'YES'","CSV_FORMAT":"'YES'"}
    for target,code in (("mars","499"),("jupiter","599")):
        yield target,{**common,"COMMAND":f"'{code}'","EPHEM_TYPE":"'VECTORS'",
            "CENTER":"'500@0'","TLIST":"'2460676.5'","TIME_TYPE":"'TDB'",
            "REF_PLANE":"'FRAME'","REF_SYSTEM":"'ICRF'","OUT_UNITS":"'AU-D'",
            "VEC_CORR":"'NONE'","VEC_TABLE":"'2'"} 
    for target,code in (("sun","10"),("moon","301")):
        yield target,{**common,"COMMAND":f"'{code}'","EPHEM_TYPE":"'OBSERVER'",
            "CENTER":"'coord@399'","COORD_TYPE":"'GEODETIC'","SITE_COORD":"'24,35,0'",
            "TLIST":"'2460677.0'","TIME_TYPE":"'UT'","QUANTITIES":"'4'",
            "APPARENT":"'AIRLESS'","ANG_FORMAT":"'DEG'","EXTRA_PREC":"'YES'"}


def parse_response(raw):
    obj=json.loads(raw)
    if obj.get("error"):
        raise ValueError(obj["error"])
    result=obj["result"]
    if "$$SOE" not in result or "$$EOE" not in result:
        raise ValueError("Horizons did not return ephemeris data")
    pre,body=result.split("$$SOE",1)
    records=[r for r in csv.reader(body.split("$$EOE",1)[0].splitlines()) if any(v.strip() for v in r)]
    if len(records)!=1:
        raise ValueError("expected exactly one requested epoch")
    header=next((x for x in reversed(pre.splitlines()) if "," in x and
                 ("JDTDB" in x or ("Azi" in x and "Elev" in x))),None)
    if header is None:
        raise ValueError("missing Horizons column header")
    keys=[x.strip() for x in next(csv.reader([header]))]
    if len(keys)!=len(records[0]):
        raise ValueError(f"column mismatch: {keys} {records[0]}")
    return dict(zip(keys,[x.strip() for x in records[0]])),obj.get("signature")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("--acquire",action="store_true")
    args=parser.parse_args()
    root=args.directory
    root.mkdir(parents=True,exist_ok=True)
    records=[]
    for target,query in queries():
        path=root/f"{target}.json"
        url=URL+"?"+urlencode(query)
        if args.acquire:
            with urlopen(url,timeout=60) as response:
                raw=response.read(2_000_001)
            if len(raw)>2_000_000:
                raise ValueError("oversized response")
            path.write_bytes(raw)
        raw=path.read_bytes()
        row,signature=parse_response(raw)
        if target in {"mars","jupiter"}:
            if abs(float(row["JDTDB"])-2460676.5)>1e-8:
                raise ValueError("wrong vector epoch")
            expected=np.array([float(row[k]) for k in ("X","Y","Z")])
            actual=query_ephemeris([target],[EPOCH_TDB],"ssb").position_m[0,0]/AU
            error=float(np.linalg.norm(expected-actual))
            limit=.01
            units="AU"
        else:
            az_key=next(k for k in row if "Azi" in k)
            alt_key=next(k for k in row if "Elev" in k)
            expected=np.array([float(row[az_key]),float(row[alt_key])])
            sky=observe_sky([target],[EPOCH_UTC],SITE)
            actual=np.degrees([sky.azimuth_rad[0,0],sky.altitude_rad[0,0]])
            az,alt=np.radians(actual)
            ea,el=np.radians(expected)
            error=float(np.degrees(np.arccos(np.clip(np.sin(alt)*np.sin(el)+
                np.cos(alt)*np.cos(el)*np.cos(az-ea),-1,1))))
            limit=1.
            units="deg angular separation"
        item={"target":target,"query":query,"url":url,"sha256":hashlib.sha256(raw).hexdigest(),
              "signature":signature,"reference":expected.tolist(),"actual":actual.tolist(),
              "error":error,"threshold":limit,"unit":units,"passed":error<=limit}
        records.append(item)
        print(json.dumps(item),flush=True)
    (root/"comparison.json").write_text(json.dumps(records,indent=2),encoding="utf-8")
    if not all(r["passed"] for r in records):
        raise SystemExit("external reference comparison failed")


if __name__=="__main__":
    main()
