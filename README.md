<div align="center">

<img src="docs/assets/cosmos-banner.svg" alt="AetherCosmos — celestial mechanics and astronomical visualization" width="100%">

[![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.0.0rc1-277da1)](pyproject.toml)
[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB)](docs/install.md)
[![Qualification](https://img.shields.io/badge/qualification-6%2F6%20passed-2ea44f)](docs/stable-closure.md)
[![Tests](https://img.shields.io/badge/tests-140%20passed-2ea44f)](evidence/releases/8def89b-qualification.json)
[![Runtime](https://img.shields.io/badge/runtime-local%20%7C%20CPU-4c8f95)](docs/install.md)

**A scientific workstation for exploring gravity, orbital dynamics and the observable sky.**

[Quick start](#quick-start) · [Capabilities](#capabilities) · [Science](#scientific-model) · [Evidence](#qualification) · [Roadmap](#development-roadmap)

</div>

## What is AetherCosmos?

AetherCosmos is a local-first Python scientific application with a native Qt desktop studio, a shared numerical SDK and command-line workflows. Construct a physically defined system, propagate its state, inspect the orbit and diagnostic time series, and export reproducible scientific results or a rendered movie. Explore approximate real solar-system positions separately from synthetic Newtonian simulations.

No mandatory cloud, subscription, GPU, Blender, web service or online ephemeris download is required after installation. FFmpeg is an optional external prerequisite for video workflows. This is a **release candidate for educational and research use**, not a flight-critical navigation product.

## Capabilities

| Domain | Implemented capabilities |
|---|---|
| Orbital mechanics | Classical elements, conic classification, Kepler anomaly solvers, analytic comparisons, DOP853 and velocity Verlet |
| N-body | Direct Newtonian forces, unequal binaries, massless tracers, barycentric frames, conservation diagnostics, terminal contact guards |
| Astronomy | Builtin Astropy ephemerides, explicit UTC/TAI/TT/TDB, IERS coverage, geometric ICRS states and apparent local sky |
| Scientific studio | CPU 3D orbital projection, editable projects, timeline, body inspection, background computation and export, cancellation, wrapped/unwrapped angular plots, parameter sweeps and cached CPU rendering |
| Reproducibility | Immutable SI results, deterministic canonical project identity, checksums, transactional CSV/NPZ/JSON bundles, diagnostic-table reconciliation and validated import |
| Publication | SVG/PNG scientific figures and real FFmpeg H.264 movies |
| Ecosystem | Local trajectory, grid, mathematical descriptor, physics initial state and reproducibility envelopes; live sibling integration is not certified |

## Architecture

```mermaid
flowchart TD
    P["Versioned project · SI · explicit frame and epoch"]
    P --> SDK["Shared Python SDK"]
    SDK --> D["Newtonian dynamics<br/>DOP853 / Verlet"]
    SDK --> A["Offline astronomy<br/>Astropy / IERS"]
    D --> R["Immutable sampled result"]
    A --> R
    R --> V["CPU Qt viewport<br/>timeline and scientific plots"]
    R --> B["Checksummed CSV / NPZ / JSON"]
    R --> M["SVG / PNG / MP4"]
    R --> X["Aether exchange envelopes"]
    classDef engine fill:#183b51,stroke:#57c7cc,color:#eef8ff
    classDef output fill:#23374a,stroke:#7d9bb5,color:#eef8ff
    class D,A,SDK engine
    class V,B,M,X output
```

## Quick start

Requires Python 3.11 or 3.12, Windows x86-64 or Ubuntu 24.04. Install native prerequisites and FFmpeg where needed; see [installation](docs/install.md).

**Windows (PowerShell)**

```powershell
git clone https://github.com/SaridakisStamatisChristos/AetherCosmos.git
cd AetherCosmos
powershell -ExecutionPolicy Bypass -File .\install.ps1
.\aether.ps1 doctor --json
.\aether.ps1 studio
```

**Ubuntu**

```bash
git clone https://github.com/SaridakisStamatisChristos/AetherCosmos.git
cd AetherCosmos
bash install.sh
./aether.sh doctor --json
./aether.sh studio
```

For disconnected deployment, prepare a matching OS/Python wheelhouse with `python scripts/build_wheelhouse.py wheelhouse`, then use `bash install.sh --offline --wheelhouse wheelhouse` or `./install.ps1 -Offline -Wheelhouse wheelhouse`. This is a local installation workflow, not authorization to redistribute assembled dependencies.

## Workbench and experiments

The desktop editor, viewport, scientific plots and time cursor share the immutable simulation result. Experiment parameters can be changed and rerun. Reference-frame display never rewrites the scientific arrays. Select the appropriate plot for the current model.

| Mechanics | Astronomy |
|---|---|
| Circular orbit · eccentric orbit · escape speed | Planet positions |
| Inclined orbit · unequal binary · test particle | Earth–Moon geometry |
| Planetary system · step convergence · barycentric translation | Sun horizon · planet sky |

Actual qualification screenshots (binary, inclined, convergence and sky at 100% and 150% DPI) and the validated movie can be downloaded from [the CI artifact collection](https://github.com/SaridakisStamatisChristos/AetherCosmos/actions/runs/47371952356). The banner above is an original schematic illustration, not a screenshot.

### CLI

Use the activated local virtual environment or replace `aethercosmos` with the platform launcher.

```bash
aethercosmos experiments list
aethercosmos experiment inclined-orbit --set steps=256 --out runs/orbit
aethercosmos inspect runs/orbit --json
aethercosmos export runs/orbit --format csv,npz,svg,png --out exports/orbit
aethercosmos render runs/orbit --mp4 exports/orbit.mp4
aethercosmos sweep circular-orbit --grid '{"radius_m":[10000000,20000000],"steps":[64,128]}' --out sweep.json
aethercosmos ephemeris --target mars --epoch 2025-01-01T00:00:00 --scale utc --center sun --out runs/mars
aethercosmos sky --target moon --epoch 2025-01-01T00:00:00 --scale utc --lat 35 --lon 24 --height 0 --out runs/moon
```

### Python SDK

```python
from aethercosmos import run_experiment, export_run

run = run_experiment("binary-star", {"steps": 256})
if run.status == "completed":
    export_run(run, "results/binary", ["csv", "npz", "svg", "png"])
```

## Scientific model

The direct gravity kernel uses SI float64 states and paired massive-body forces. A massless tracer feels the massive sources without altering their trajectories. DOP853 provides adaptive integration; velocity Verlet uses an integer time grid for position-only forces. Inspect energy, angular momentum, barycenter and trajectory errors rather than interpreting conservation alone as proof of accurate phase.

Geometric ephemerides and observer-dependent apparent sky coordinates are distinct from propagated dynamics. The builtin model is approximate, with explicit frame, epoch and provenance. Local sky assumes zero refraction. Adaptive contact detection does not certify every possible grazing event. No post-impact continuation, relativity, operational orbit determination or flight guidance is advertised.

## Qualification

<img src="docs/assets/benchmark.svg" width="100%" alt="Measured N-body integration benchmark, 2 through 256 bodies">

The [RC-to-stable campaign](docs/stable-closure.md) adds six engineering batches covering acceptance audit, numerical verification, storage recovery, desktop workflows, performance optimization and revision-bound qualification.

<img src="docs/assets/closure-qualification.svg" width="100%" alt="140 passing tests, four hosted viewport measurements and same-work scene benchmark">

**140 tests passed in each of five scientific jobs; all six CI jobs green.** Each native lane installed offline, built and installed a fresh wheel, exercised documented CLI commands and validated a 1920×1080 30 FPS H.264 movie with independent first/middle/last frame checks.

| Reference | Observed error | Limit |
|---|---:|---:|
| Mars | 0.00007105 AU | 0.01 AU |
| Jupiter | 0.00011970 AU | 0.01 AU |
| Sun | 0.00009870° | 1° |
| Moon | 0.00024883° | 1° |

Pinned NASA/JPL comparisons repeated successfully. All four hosted desktop lanes met 30 FPS / 50 ms paint targets using 1,984–2,000 trail vertices. Equal-work pure scene calculation was **1.75× faster** (0.862 → 0.492 ms); not an end-to-end UI speedup. The adaptive 1,024-sample orbit took 1.226 s against a proposed 1 s target.

[Latest qualification matrix](https://github.com/SaridakisStamatisChristos/AetherCosmos/actions/runs/47371952356) · [Measured results](evidence/releases/8def89b-qualification.json) · [Atomic ledger](evidence/stable/contracts.json)

**Release status:** 1.0.0rc1 with CI-qualified closure changes. Physical reference desktop measurements, independent 30/30 signoff and final manual visual review remain open. Green CI does not by itself certify stable v1.0.0.

## Development roadmap

```mermaid
flowchart LR
    AF["A–F<br/>Initial workstation<br/>Release candidate"] --> G["G<br/>Ephemeris & time"]
    G --> H["H<br/>Advanced dynamics"]
    H --> I["I<br/>Perturbations & events"]
    I --> J["J<br/>Inference & uncertainty"]
    J --> K["K<br/>Ecosystem & visualization"]
    K --> L["L<br/>Scaling & advanced assurance"]
    style AF fill:#205369,stroke:#60d0cf,color:#fff
```

The **complete original [A–L master specification](docs/AetherCosmos-Master-Implementation-Handoff.md)** remains unchanged. [G–L expansion index](docs/roadmap.md) links all 30 future subcampaigns. These are future implementation plans, not shipped capabilities.

## Documentation

| Reference | Purpose |
|---|---|
| [Installation](docs/install.md) | Native prerequisites, offline install and launch |
| [Numerics](docs/numerics.md) | Scientific models and verification methods |
| [Astronomy](docs/astronomy.md) | Frames, time, provenance and pinned references |
| [Studio](docs/studio.md) / [Exports](docs/exports.md) | GUI and publication workflows |
| [Qualification](docs/qualification.md) / [Closure campaign](docs/stable-closure.md) | Historical and current evidence, reference-PC runner |
| [Atomic acceptance ledger](evidence/stable/contracts.json) / [Requirements ledger](evidence/requirements.json) | 30 initial groups and 139 acceptance clauses |
| [Master specification](docs/AetherCosmos-Master-Implementation-Handoff.md) / [Roadmap](docs/roadmap.md) | All 60 campaign contracts |
| [Limitations](docs/limitations.md) | Scientific and release constraints |

## License

AetherCosmos source is [MIT licensed](LICENSE). Independently installed dependencies and reference data retain their own licenses and terms: [third-party notices](THIRD_PARTY_NOTICES.md) and [distribution scope](docs/licenses.md).

*Built for transparent scientific exploration within the Aether ecosystem.*
