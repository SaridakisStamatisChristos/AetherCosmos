# AetherCosmos

**An offline scientific workstation for celestial mechanics and astronomical visualization.**

```mermaid
flowchart LR
  P[Validated SI project] --> S[Shared SDK]
  S --> D[Newtonian dynamics]
  S --> A[Offline Astropy]
  D --> R[Immutable scientific result]
  A --> R
  R --> V[Qt CPU 3D studio]
  R --> B[Checksummed data bundle]
  R --> M[SVG / PNG / MP4]
```

Development candidate — release qualification pending. No paid services, mandatory cloud, GPU or Blender.

## Start

Windows: `powershell -ExecutionPolicy Bypass -File .\install.ps1` then `.\aether.ps1 studio`.

Ubuntu: `bash install.sh` then `./aether.sh studio`.

Install prerequisites and offline wheelhouse: [installation](docs/install.md).

## Scientific workflows

```sh
aethercosmos experiments list
aethercosmos experiment inclined-orbit --set steps=256 --out runs/orbit
aethercosmos inspect runs/orbit --json
aethercosmos export runs/orbit --format csv,npz,svg,png --out exports/orbit
aethercosmos render runs/orbit --mp4 exports/orbit.mp4
aethercosmos ephemeris --target mars --epoch 2025-01-01T00:00:00 --scale utc --center sun --out runs/mars
aethercosmos sky --target moon --epoch 2025-01-01T00:00:00 --scale utc --lat 35 --lon 24 --height 0 --out runs/moon
```

Use the equivalent launcher in the local virtual environment. Scientific results are distinct from decorative or operational navigation predictions.

```python
from aethercosmos import run_experiment, export_run
run = run_experiment("binary-star", {"steps": 256})
if run.status == "completed":
    export_run(run, "results/binary", ["csv", "npz", "svg", "png"])
```

## Documentation

- [Full A–L master specification](docs/AetherCosmos-Master-Implementation-Handoff.md)
- [Astronomy](docs/astronomy.md), [studio](docs/studio.md), [exports](docs/exports.md)
- [Installation](docs/install.md), [limitations](docs/limitations.md), [dependency licenses](docs/licenses.md)
- [Requirements ledger](evidence/requirements.json)

## Scope and license

Initial A–F implementation is under development; G–L remain future. No license grant has been selected by the owner. Not for flight-critical or operational navigation.
