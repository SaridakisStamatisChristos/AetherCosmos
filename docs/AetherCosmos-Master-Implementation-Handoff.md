# AetherCosmos — Master Implementation Handoff

**Specification revision:** 1.0 | **Program:** Aether scientific ecosystem, Wave II, project 5/7  
**Target:** https://github.com/SaridakisStamatisChristos/AetherCosmos  
**Initial release:** campaigns A–F (30 hard-gated subcampaigns)  
**Advanced releases:** campaigns G–L (30 separately hard-gated subcampaigns)  
**Status:** implementation specification, not an implemented or qualified product.  
**Authority:** prepare this handoff only; no repository mutation in the specification session.

## 1. Product charter

AetherCosmos is an offline scientific workstation for understanding the motion, geometry and observational appearance of celestial systems. Its organizing idea is a reproducible experiment, not a decorative planetarium. A student can change the eccentricity of an orbit and measure its period; a researcher can compare integrators on the same initial conditions; a teacher can produce a publication-quality animated explanation of Kepler's laws; a developer can generate trajectories through a headless Python interface. The same computation must drive the plot, scene, numerical inspector, CSV and movie. A pretty orbit with no valid state history is not a feature.

The initial product combines three clearly distinguished modes: (1) **dynamics**: idealized Newtonian bodies, two-body trajectories and interacting point masses; (2) **ephemerides**: externally modeled or tabulated positions for named solar-system bodies, with an explicit epoch, origin, frame and source; (3) **observation**: simplified apparent/geometric sky coordinates and horizon displays using documented reference-frame transforms. A user may import an ephemeris state as a dynamics initial condition, but the result is a new model, not an extension of the original ephemeris. These modes must be visually and semantically differentiated.

### 1.1 Users and complete workflows

- Learners: open the circular orbit experiment, change the speed, display the velocity and acceleration vectors, identify escape or binding, then export a labeled figure. No command line necessary.
- Educators: compare eccentric orbits, show swept areas and time markers, animate the barycenter of a binary, and render a 1080p movie with an explanatory overlay. Parameters and time scale remain visible.
- Scientific users: declare initial states, tolerances and output times; compare adaptive and symplectic solutions; inspect convergence and conservation rather than trusting a screenshot; create a portable run bundle.
- Astronomy enthusiasts: choose an explicit UTC epoch and terrestrial observing site, inspect Sun/Moon/planet positions, view equatorial and local sky coordinates; understand whether a result is geometric or apparent and whether Earth-orientation data are valid.
- Ecosystem developers: exchange sampled states with AetherPhysics, AetherControl, AetherMathStudio, AetherGrid and AetherScholar via versioned data contracts, not mutually dependent monolithic applications.

### 1.2 Initial feature boundary

A–F must deliver fully functional 3D Cartesian numerical state, two-body elliptic/hyperbolic/parabolic classification and propagation, robust orbital-element inspection, direct Newtonian N-body integration, fixed-step velocity Verlet and an adaptive SciPy DOP853 reference-quality path, terminal contact events, barycentric analysis, idealized planetary and binary examples, restricted test-particle motion, local builtin ephemerides, time-scale handling, basic sky and horizon views, scientific plots, a responsive desktop GUI, project persistence, headless CLI and Python SDK, SVG/PNG/CSV/NPZ/JSON and MP4 exports, install scripts, evidence and cross-platform CI. 3D visualization means a real projection of 3D state with rotatable camera, not a decorative 2D drawing pretending to be 3D. A robust CPU painter projection suffices in v1.0.

G–L add high-accuracy kernel import and satellite models, long-term dynamics and restricted three-body studies, perturbations and event-rich scientific analysis, civilian/educational orbit estimation and transfer experiments, interoperable scientific reports and film production, scalable ensembles and optional acceleration. They are specified now, implemented separately. No flight-critical navigation, operational spacecraft commanding, targeting, collision-avoidance certification, live telescope control, mandatory remote services, astrophysical hydrodynamics, full general relativity, cosmological structure formation or photorealistic planet textures are required. The name Cosmos is not a claim to model every scale of the universe. A galaxy toy model in a later release must be labeled as such. AetherFluid owns fluid models; AetherOptics owns optical image formation; AetherPhysics owns contact and rigid-body physics.

### 1.3 Non-negotiable conditions

Local-first runtime with no login, telemetry or network access required. One-time dependency installation may use the Internet; provide an offline wheelhouse path afterward. Windows 11/10 where supported by selected dependencies and Ubuntu 24.04 LTS are reference desktops; document the exact tested OS rather than silently extending support to all releases. CPU and software rendering suffice. Python 3.11 and 3.12 x86-64 initial support; pin compatible dependencies rather than selecting latest incompatible versions. GPU, OpenGL/VTK, FFmpeg codecs and data packs are explicit capabilities, never silent blockers for the scientific kernel. FFmpeg must nevertheless be tested on both release platforms for the MP4 gate. No Blender, paid API, mandatory cloud, unlicensed imagery or fabricated performance result. No launch buttons for unfinished expansions. The two-day sprint is a planning target, not authorization to weaken numerical or quality gates.

## 2. Open-source reuse and architecture decisions

### 2.1 Assessment and admission

| Component | Purpose and decision | License/provenance action |
|---|---|---|
| NumPy | Required array algebra, vectorization, PCG64 random streams, typed NPZ. | Verify BSD-family distribution and bundled native libraries. |
| SciPy | Required DOP853, bracketed scalar root finding, interpolation, least squares; do not write another adaptive RK8. | Verify exact wheel and license inventory. |
| Astropy, PyERFA, astropy-iers-data | Required astronomy/time/coordinates; use builtin ephemerides with automatic download disabled. | BSD-family upstream packages; inspect installed wheel notices and bundled IERS data terms. |
| PySide6 | Required Qt desktop; widgets and QPainter CPU scene, Qt SVG. | LGPL/GPL/commercial alternatives; choose lawful LGPL-compatible dynamic usage if appropriate; verify obligations and packaging. |
| PyQtGraph and Matplotlib | Responsive plots and offscreen publication figures respectively. | Verify each license, fonts and transitive dependencies; use Agg for headless. |
| FFmpeg | External executable for deterministic frame encoding; no shell invocation. | License depends on selected build/configuration. User-installed executable initially; no binary redistribution without review. |
| REBOUND | Mature N-body code (IAS15, WHFast, etc.); excellent independent comparison and optional future adapter, not mandatory. | GPL upstream, inspect actual release license and AI-contribution policy; do not copy source or assume optional integration eliminates obligations. Evaluate a separately installed comparison workflow first. |
| Skyfield / jplephem | Optional independent celestial-coordinate and local JPL SPK comparisons in G. | Inspect pinned licenses, local data provenance; no downloader in default paths. |
| python-sgp4 | Reuse for optional TLE/OMM general-perturbation experiments in G; never reinterpret mean elements as osculating Kepler elements. | Verify pinned license and reference test vectors. |
| CSPICE / SpiceyPy | Optional G/K high-precision kernel adapter; mature time/frame/state machinery. | Inspect toolkit terms and per-kernel redistribution restrictions, including wrapper license. |
| Orekit / NASA GMAT | Existing mature mission-analysis tools; compare standard fixtures and interoperability, do not embed a Java/runtime stack or recreate all functionality. | Check release and data terms; separate external invocation if needed, explicit installation. |
| Stellarium / Celestia | Existing planetarium and visualization applications; learn interaction patterns only. | Do not copy GPL source, catalogs or textures without legal review and compatible distribution. |
| PyVista / VTK / PyVistaQt | Optional advanced 3D research visualization in K; heavy installation not needed for v1.0. | Verify wheel/driver compatibility; software-rendering fallback required if advertised. |
| Numba / CuPy | Optional CPU JIT or CUDA computation after profiling in L. | Pin supported combinations; preserve CPU results and declare fast-math behavior. |

Select dependencies based on reproducible installation and semantic fitness, not on popularity or number of APIs. Current source inspection established the availability of the relevant upstream documentation; exact dependency versions, wheel availability, license compatibility and redistribution choices remain implementation tasks. The repository's own license is an owner decision: preserve an existing license; if none exists, do not invent a commercial or open-source grant. A proposed permissive or proprietary distribution requires a compatible dependency audit. Scientific models and standard equations can be implemented independently; distinguish them from copyrighted code and licensed datasets. No source from an external project may enter this repo without a source URL, version or commit, license, changed-file record and required notices.

### 2.2 Sources for implementers

These primary documentation links were consulted or identified during planning; pin actual release versions and retain the relevant source snapshot in the evidence ledger. The cited documentation is not a proof of AetherCosmos correctness.

- SciPy adaptive solver: https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html and https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.DOP853.html.
- Astropy solar system: https://docs.astropy.org/en/stable/coordinates/solarsystem.html ; IERS offline behavior: https://docs.astropy.org/en/stable/utils/iers.html ; frames: https://docs.astropy.org/en/stable/coordinates/transforming.html ; time: https://docs.astropy.org/en/stable/time/.
- REBOUND methods: https://rebound.hanno-rein.de/ and https://rebound.hanno-rein.de/ipython_examples/WHFast/ ; license and upstream policy: https://github.com/hannorein/rebound.
- NASA JPL Horizons: https://ssd.jpl.nasa.gov/horizons/manual.html ; NAIF SPICE: https://naif.jpl.nasa.gov/naif/spiceconcept.html and https://naif.jpl.nasa.gov/naif/kernel_selection.html.
- SGP4 library: https://pypi.org/project/sgp4/ ; reference paper Vallado et al., *Revisiting Spacetrack Report #3* (AIAA 2006-6753); use original published verification vectors with provenance.
- Skyfield local loading: https://rhodesmill.org/skyfield/files.html ; GMAT: https://software.nasa.gov/software/GSC-19640-1 ; PyVistaQt: https://github.com/pyvista/pyvistaqt.
- Numerical foundations: Hairer, Lubich & Wanner, *Geometric Numerical Integration*, 2nd ed.; Murray & Dermott, *Solar System Dynamics*; Curtis, *Orbital Mechanics for Engineering Students*; Vallado, *Fundamentals of Astrodynamics and Applications*. Bibliographic anchors, not claims that a particular page or edition was inspected. SI astronomical unit: exact 149597870700 m (IAU 2012 resolution B2). Record source/version for each physical gravitational parameter and radius.

### 2.3 Architecture decision records

ADR-001: Python scientific core with typed dataclasses/validated JSON and vectorized float64 arrays. Alternative C++ monolith rejected for sprint velocity and dependency overhead; optimize only measured hotspots. ADR-002: Qt Widgets + QPainter for CPU-only perspective/orthographic projection and PyQtGraph for plots; no browser service, no OpenGL requirement. Matplotlib Agg handles headless publication plots; a shared scene projection and immutable render model prevent inconsistent coordinates. ADR-003: one explicit integration contract with interchangeable solver adapters; fixed-step for smooth conservative systems, adaptive for events/eccentric encounters. Never pretend that local tolerance guarantees global error. ADR-004: directory project and run bundle, no SQLite requirement, no pickled input, no remote server. ADR-005: Astropy for astronomical transformations; time offsets and dynamical states are separate from display time. ADR-006: initial direct force evaluation, bounded memory, O(N²) work; no Barnes–Hut shortcut in correctness baselines. ADR-007: offline-first astronomy with bundled builtin models, optional explicit data acquisition/import; data validity displayed. ADR-008: scope isolation; rendering consumes results, SDK never imports Qt, optional adapters do not import on startup.

## 3. Mathematical and scientific contracts

### 3.1 Units, coordinates, clocks, precision

Internal reference quantities: SI meters, seconds, kilograms, radians, m/s and m³/s². `G` is a versioned constant (default 6.67430e-11 m³ kg⁻¹ s⁻²); use documented gravitational parameter μ directly when appropriate rather than round-tripping poorly known masses. Do not mix masses and inconsistent μ in one active N-body model. A body can have an authoritative μ and derived mass `μ/G`, with that conversion recorded; synthetic cases use specified masses. Physical body radius is not marker radius. AU, km, days (86400 SI seconds), degrees, solar mass and Julian-year display conversions are explicit. The Julian year is 365.25 days, not a calendar year. Use unit-aware import and display conversions; kernel arrays contain SI only unless an internal nondimensional transform is explicitly declared and exactly reversed at the public boundary.

State vectors are right-handed Cartesian column semantics `[x,y,z]`, arrays `(n_bodies,3)`, velocities are derivatives in the tagged frame. Inertial model axes may be arbitrary and explicitly named `MODEL_INERTIAL`; never advertise that arbitrary axes are ICRS. The coordinate origin, axes, epoch, time scale and position type are mandatory. `HELIOCENTRIC` and `BARYCENTRIC` specify origins, not complete orientation. Dynamics use model time elapsed in SI seconds relative to an epoch, typically TDB coordinate seconds for solar-system work or an unspecified synthetic clock. Do not integrate UTC timestamps as uniform seconds across leap seconds. Epoch JSON uses a scale plus ISO string or two-part Julian date. Astropy handles UTC/TAI/TT/TDB conversions. UT1 is needed for Earth rotation; set IERS automatic downloading off, expose table range and age, reject or explicitly label degraded accuracy according to the adapter policy; never treat UT1 as UTC without stating approximation. The model clock is not a high-precision relativistic time standard. Display time conversion never changes simulation state.

Input arrays must be finite float64, sizes checked before allocation, masses nonnegative, at least one source for gravity, radii nonnegative. Empty systems and all-zero-mass gravitating systems are invalid except explicit inertial test fixtures. Stable IDs are unique strings, not array indices; canonical order is stable sorted IDs for deterministic accumulation and result indexing. Real astronomical units can be huge: use scaled norms or sensible domain bounds, e.g. input magnitudes <1e20 m, speeds <1e9 m/s, masses <1e42 kg, and reject configurations whose arithmetic or time resolution cannot meet requested precision. The range is a computational bound, not a claim of Newtonian validity: warn on relativistic speeds and strong-field scales. No NaN/Inf in JSON or ordinary state output. Undefined quantities (e.g. circular argument of periapsis) use null plus reason, not a misleading zero. Coordinates on a wrapped angle domain use radians in `[0,2π)` unless a signed angle is explicitly documented. Compare angles using circular residuals.

### 3.2 Newtonian two-body model

For relative position `r = r2-r1`, velocity `v=v2-v1`, and μ = G(m1+m2), solve

`r'' = -μ r/|r|³`, `h = r × v`, `ε = |v|²/2 - μ/|r|`, `e_vec = (v × h)/μ - r/|r|`, `e=|e_vec|`, `p=|h|²/μ`.

For nondegenerate conics `a=-μ/(2ε)`, radius `r=p/(1+e cos ν)`; `a>0` bound ellipse, `a<0` hyperbola. Exact parabolic energy is zero and `a` undefined; use p, q and Barker's equation or universal variable propagation. Define near-parabolic classification with a scale-relative threshold, e.g. `|ε|/(μ/|r| + |v|²/2) <= 1e-10`; do not force nonzero energy to zero when propagating. Radial motion (near-zero angular momentum) is valid Cartesian motion until the singularity, but conventional orbital orientation is undefined. Inclination from atan2 of transverse and vertical angular momentum; node vector `k×h`; oriented angles from atan2 of cross/dot using h direction. Circular/inclined uses argument of latitude; circular/equatorial uses true longitude; eccentric/equatorial uses longitude of periapsis with retrograde convention documented, or mark singular quantities and use Cartesian authoritative representation. Never return arbitrary Ω and ω without qualification. Test both i near 0 and near π. Elements-to-state uses perifocal position and velocity `sqrt(μ/p)[-sinν,e+cosν,0]`, rotated with active `Rz(Ω) Rx(i) Rz(ω)`. Validate p > 0 and denominator > 0, plus finite result. At the display level may use a nonsingular convention for editing, but store the Cartesian state, never silently change it.

Elliptical eccentric anomaly satisfies `E-e sin E=M`, with mean motion `sqrt(μ/a³)`; hyperbolic `e sinh H-H=M` with `sqrt(μ/(-a)³)`. Use safeguarded Newton + bracketed fallback, residual normalized to scale, bound iterations and detect loss of significance. For an ellipse reduce M for the numerical solve, but retain elapsed revolutions. Hyperbolic true anomaly restricted to physical branch. For parabolic `D=tan(ν/2)`, `t-tp=0.5 sqrt(p³/μ)(D+D³/3)`. Robust v1.0 Cartesian propagation uses adaptive ODE with analytic elliptic/hyperbolic/parabolic test oracles; an analytic Kepler curve generator for bound and open conics is required, and separate analytic elliptic propagation is provided. Universal variables across all conics are G research expansion, not a pretended v1 analytic feature. Elliptical period `T=2π sqrt(a³/μ)` only when ε<0; `q=p/(1+e)` and `Q=p/(1-e)` only for e<1. Escape speed `sqrt(2μ/r)` and circular speed `sqrt(μ/r)`; these are local point-mass quantities. Relative states reconstruct barycentric states through `r1=R-m2/(m1+m2)r`, `r2=R+m1/(m1+m2)r` with corresponding velocities; center of mass R evolves linearly for an isolated pair.

### 3.3 N-body forces and integrators

For massive bodies `a_i=Σ_{j≠i} Gm_j(r_j-r_i)/|r_j-r_i|³`. Pair accumulation computes equal/opposite forces for positive masses, or equivalently paired accelerations with appropriate masses; never divide force by zero for test particles. A massless particle sees positive sources but contributes no backreaction, kinetic energy, momentum or potential term. Skip zero-zero pairs, not positive-mass coincident pairs. Direct reference implementation loops over unique massive pairs plus test-source interactions; vectorization in blocks allowed, but avoid full N×N×3 arrays above bounded allocation. Time O(N²) for all-massive, O(M²+MT) for M massive and T massless; memory O(N) scalar path, blocked path O(BN) maximum scratch. Stable reduction and deterministic input order in default mode; no promise of bit-identical floating-point results across BLAS or architecture.

In conservative isolated mode compute `K=Σ 0.5 m_i |v_i|²`, `U=-Σ_{i<j} Gm_im_j/r_ij`, `E=K+U`, `P=Σ m_i v_i`, `L=Σ m_i r_i×v_i`, `R=Σ m_i r_i/M`. Evaluate in stated inertial frame, record frame dependence of K and L. Report scaled errors using `max(|E0|,K0+|U0|,floor)` and analogous scales for momentum/angular momentum, not relative division by a near-zero invariant. Track COM residual against `R0+Vcm t`. Diagnostics use independent scalar fixture calculations, not a copy of the force kernel. Newtonian point masses do not model tidal deformation, oblateness, radiative losses or real contact. Singular overlap is a typed event/error, never silently softened. Optional Plummer softening in H has a different potential and must not be used by the unsoftened baseline.

Velocity Verlet kick-drift-kick: `v_half=v_n+0.5 h a(r_n)`; `r_{n+1}=r_n+h v_half`; `v_{n+1}=v_half+0.5 h a(r_{n+1})`. Fixed h, position-only forces, complete state update atomically. Reuse last acceleration only when state/force model unchanged. Accept strictly increasing uniform output times aligned to integer steps; choose `steps_per_sample` integer. Require final time be aligned or reject; no shortened last step masquerading as a fixed symplectic run. Animation can interpolate linearly between samples for display with visible interpolation indicator; never feed interpolated state back into solver or invariant tests. Convergence is global order two under smooth bounded force, not exact energy conservation. Fixed-step solver detects endpoint overlap and swept linear-segment close approach; it must stop with `POTENTIAL_CONTACT_UNRESOLVED` if a candidate cannot be resolved safely. Accurate contact time is an adaptive mode feature; never claim fixed-step contact is exact.

Adaptive integration uses SciPy DOP853 with state packing `[r_flat,v_flat]`; default `rtol=1e-10`, separate atol for positions and velocities scaled by model characteristic quantities (initial proposed `1e-12 L`, `1e-12 V`), user controls with bounds. Use capped `max_step` for event-rich cases; report accepted/rejected information actually available, function evaluations, elapsed time and termination reason. The SciPy `success` flag includes event termination, so map completed and event-stopped separately. To support cancellation and event checks use bounded stepping with DOP853 public class and local dense output; event brackets within accepted segments plus conservative step policy; alternatively bounded chunks of solve_ivp documented as restarting adaptive controller. The latter must not claim uninterrupted identical integration. Enforce max accepted steps, evaluation and wall-time resource budgets at safe boundaries; wall-time-dependent cancellation isn't a deterministic successful run. Dense output only for the actual interpolation interval and report its origin. Stop on failure or nonfinite derivative; retain partial trajectory only as partial, never final success. Adaptive path is not symplectic. Event detection sign change cannot prove absence of all grazing/multiple crossings; document support for transverse entry events in constrained fixtures, expose ambiguity and refuse unresolved close approaches. Never integrate past a detected contact as if it did not occur.

### 3.4 Event and experiment semantics

Contact guard `g_ij=|r_i-r_j|-(R_i+R_j)`, or a configured strictly positive minimum separation for point sources. Initial overlaps rejected or immediate terminal event with no integration. Adaptive terminal inbound crossing detected by bracketed root on dense segment, time tolerance `max(1e-9 s,1e-9 local time scale)` and position residual tied to solver tolerance; roots ordered by elapsed time then stable body IDs, simultaneous contacts grouped by declared tolerance. For unresolved near tangent, flag uncertain rather than infer a crossing. Close approach diagnostics and escape classifications are not operational predictions. V1 stops at contact; no merger, rebound or fabricated post-impact trajectory. Later merger model must conserve linear momentum and report lost mechanical energy and angular momentum treatment. At times with impulsive events, store left/right states and side tags rather than interpolate across discontinuity.

A massless circular orbit fixture uses dimensionless μ=1, initial `(1,0,0)`, `(0,1,0)`, time `2π`; map via L and T with `μ=L³/T²`. Exact state `(cos t,sin t,0)`, `(-sin t,cos t,0)`. Test pure radial escape, inclined orbit, e=0.6 eccentric orbit, e=1 parabolic and e=1.5 hyperbolic, avoiding r=0 and asymptote endpoints. Circular two-body mass ratio 1:3 with separation one yields COM zero and frequency `sqrt(μ)` in consistent units. Velocity boosts and translations must not change relative trajectories within scaled error. Test three-body equilateral solution as a finite-horizon benchmark, not an assertion of nonlinear stability.

### 3.5 Astronomy and provenance contracts

Ephemeris query returns position and optional velocity tagged with source, target, center, frame, scale and epoch. V1 uses Astropy builtin barycentric position/velocity APIs for named supported bodies; get a heliocentric vector by same-epoch subtraction of the Sun's barycentric state, preserving ICRS-aligned axes and units. Do not substitute `get_sun` apparent/geocentric coordinates in a barycentric subtraction. Local sky via Astropy `get_body` and transform to AltAz with explicit EarthLocation, pressure=0 by default (geometric horizon / no atmospheric refraction); `get_body` is light-travel-time aware, and apparent/astrometric labels must match exact API and frame. Show azimuth east from north, altitude relative to horizon; azimuth undefined at zenith/nadir; RA wraps at 24h, declination ±90°. Builtin ephemerides are approximations, not flight-grade truth. Reject unsupported targets or out-of-validity requests according to documented bounds; no automatic JPL download, cached remote fallback or fake observations. Observer uses WGS84 geodetic longitude east, latitude, height in m; input range validated. Store IERS data version, coverage and degraded flag per run; disable all automatic data downloads on startup and before transforms. Use explicit offline test that intercepts network requests. Import local ephemeris samples with exact source header and checksum; no interpolation outside sample domain; linear interpolation is labeled and only allowed for explicitly sampled-display/analysis mode, not a certified ephemeris. A user choosing a scientific epoch for a synthetic planetary model sees a clear synthetic label.

## 4. Architecture, ownership and repository topology

```text
AetherCosmos/
  README.md  AGENTS.md  CLAUDE.md  pyproject.toml  LICENSE (preserve owner decision)
  install.ps1  install.sh  aether.ps1  aether.sh
  locks/{win-py311,win-py312,linux-py311,linux-py312}.txt
  src/aethercosmos/
    __init__.py  cli.py  sdk.py  errors.py  capabilities.py  units.py
    models/{body,epoch,frame,project,run,experiment}.py
    dynamics/{forces,kepler,elements,integrators,events,diagnostics,scaling}.py
    astronomy/{time,frames,builtin,observer,ephemeris,local_table}.py
    experiments/{registry,runner,sweep,metrics}.py
    storage/{schema,project_io,bundle,provenance,atomic}.py
    render/{scene,camera,projection,style,plot,frames,video}.py
    studio/{app,window,editor,viewport,inspector,timeline,jobs,plots}.py
    interchange/{manifest,trajectory,grid,math,scholar}.py
    data/{constants.json,experiments/}
  schemas/{project-v1,run-v1,exchange-v1}.schema.json
  examples/{projects,experiments,scripted}/
  tests/{unit,scientific,property,adversarial,integration,gui,export,fixtures}/
  benchmarks/{run.py,workloads.py,protocol.md}
  docs/{architecture,numerics,formats,workflow,install,limitations,licenses}.md
  docs/decisions/  evidence/{requirements,decisions,gates,failures,checkpoints}/
  scripts/{doctor,verify,build_wheelhouse,verify_offline}.*
  .github/workflows/{scoped,ci,release-check}.yml
```

Tree specifies responsibilities, not license to create empty modules. Implement only modules whose active campaign provides real behavior. Expansion-specific directories land when their campaigns execute. `models` and `units` depend only on standard library/NumPy; `dynamics` uses models and SciPy, not Astropy/Qt. `astronomy` translates from Astropy into models without importing studio. `experiments` invokes SDK services; `storage` owns validation and durable writing; `interchange` depends on storage schema and models; `render` consumes immutable snapshots and pure projection math; `studio` is the only layer owning Qt UI state and worker lifecycle. CLI and SDK call the same scientific functions. No duplicated solver logic in the GUI or visualization renderer. Optional backends register through explicit capabilities with import and version probes; no speculative module imports or dynamic plugin code from project files.

Run flow: edit validated project → immutable revision hash → preflight resource estimate → execute bounded worker → stream progress/snapshots tagged by job ID → commit result bundle atomically → render from that result → export with metadata. Error/cancel returns partial explicitly marked or leaves previous good result untouched. Every project edit increments revision; stale results may remain accessible in history, but active plots/metrics never relabel them as results for a new revision. Use one worker for simulation, one optional export worker, a bounded latest-snapshot queue (no unbounded event flood). GUI calls from main Qt thread only. No UI lock while waiting for worker; cancellation checked between steps or bounded chunks, not a force-kill of Python threads. Worker lifetime and shutdown tested. If an old job finishes after a newer revision, it must not overwrite current results. View-only changes do not invalidate data; data edits invalidate computed outputs. Save operations write temporary file beside final file, flush/close, then replace; Windows locked-file failure keeps original intact. Run bundles created in staging then renamed only once verified.

## 5. Public data contracts and SDK

All schemas use explicit major version. JSON is UTF-8, strict finite numbers, duplicate keys rejected, unknown major versions rejected without modification; known optional extension properties must be namespaced and size-bounded. JSON Schema validates structure; semantic validator verifies units, cross-references and numerical feasibility. File paths in manifests are relative to project root, no traversal or absolute references, no symlink escape. Never deserialize executable code, unsafe YAML, pickle or object arrays. Project names may be Unicode. Canonical serialization uses stable keys, stable ordered body IDs, deterministic float serialization by pinned implementation, and SHA-256 over canonical bytes; exclude UI-only fields from physics hash and include in presentation hash. Schema migration is tested from each supported old version; retain original file or write separate new copy. No speculative legacy schema support.

### 5.1 Project schema example (normative fields)

```json
{
  "schema_version": 1,
  "project_id": "earth-like-orbit",
  "title": "Idealized circular orbit",
  "mode": "dynamics",
  "model": {"kind": "newtonian_point_mass", "G": 6.67430e-11},
  "epoch": {"kind": "synthetic", "label": "t=0"},
  "frame": {"axes": "MODEL_INERTIAL", "origin": "model-origin", "handedness": "right", "position_type": "geometric"},
  "bodies": [
    {"id":"primary", "name":"Primary", "mass_kg":1.0e24, "radius_m":1000000, "position_m":[0,0,0], "velocity_m_s":[0,0,0]},
    {"id":"probe", "name":"Test particle", "mass_kg":0, "radius_m":0, "position_m":[10000000,0,0], "velocity_m_s":[0,2583.4666633,0]}
  ],
  "solver":{"kind":"verlet","step_s":1,"steps_per_sample":10,"duration_s":24000,"min_separation_m":1,"max_steps":100000},
  "output":{"diagnostics":true,"max_samples":100000,"max_bytes":268435456},
  "view":{"projection":"orthographic","distance_unit":"km","body_size_mode":"marker","trails":true},
  "provenance":{"origin":"synthetic-example","notes":"Idealized, not an actual Earth orbit."}
}
```

Body IDs immutable within a revision; labels editable; initial state, physical parameters, units and role are authoritative. Optional `mu_m3_s2` is converted once using declared G and must agree with mass if both supplied within tolerance. `solver.kind` discriminates fixed and adaptive option fields; reject irrelevant conflicting fields. Ephemeris and observation variants require target list, `epoch` with scale, requested local model ID, sample times, coordinate frame and for observation observer site. Do not populate dummy bodies or gravity controls in these modes. Define JSON Schema `oneOf` to enforce mode-specific structure. `run_id` is unique per invocation, separate from reproducible input hash; random seeds only where used, never implicit randomness. Default max samples and byte ceilings apply to every generated run; estimate `8 * samples * bodies * 6` bytes plus diagnostics, metadata and copies. Hard cap on requested memory and total execution; users may explicitly increase a documented cap, never silently overcommit.

### 5.2 Result bundle and exchange

Run directory: `manifest.json`, `project.json`, `states.npz`, `diagnostics.csv`, `events.json`, `warnings.json`, `metrics.json`, `checksums.sha256`; optional `ephemeris.csv`, `plots/`, `media/`. NPZ keys `time_s` shape `(S,)`, `position_m`, `velocity_m_s` shape `(S,N,3)` little-endian float64, `body_ids` safe fixed Unicode or metadata list; no object dtype. In ephemeris mode use relative times with epoch and frame, and omit unavailable velocity rather than fake it. `time_s` strictly increasing except explicit future event side records in a separate event table. Result metadata includes `schema_version`, `status` enum `completed|event_stopped|cancelled|failed|budget_exceeded`, requested and actual time span, initial state hash, solver options, model/constant provenance, platform, package versions, backend, error/warnings, evaluation counts if available, start/finish UTC audit timestamps (not scientific times), array shapes, unit and frame tags, and file hashes. `completed` requires exact requested output extent; event stopped is distinct success classification in CLI policy. Partial output allowed only with clear status and verified finite prefix. No stale files overwritten silently; output collision returns error unless explicit replace option with safe staging. Manifest verifies checksums, shape, dtype and path containment before load; reject archive expansion above budget.

CSV uses decimal round-trip precision, stable headers, `time_s,body_id,x_m,y_m,z_m,vx_m_s,vy_m_s,vz_m_s` and a JSON sidecar specifying frame, units and source; diagnostic tables use one row per time. Scientific export contains actual samples, never a plot-decimated copy. Optional columnar HDF5/Parquet in L; CSV/NPZ remain canonical v1 interchange. Exchange contract `aether.trajectory.v1` includes run/source IDs, epoch, axes/origin, SI quantities, sample interval or explicit times, interpolation validity, event sides, uncertainty (absent if unknown), producer and consumer versions. It is not a claim that other repositories already implement this contract. Implement fixture-level exchange and capability negotiation independently; run actual cross-repo integration only with accessible counterpart revisions.

### 5.3 SDK API (typed contract; implementation required)

```python
from aethercosmos import (
    Body, Epoch, Frame, Project, SolverConfig, RunResult,
    load_project, save_project, validate_project, simulate,
    orbital_elements, elements_to_state, query_ephemeris,
    observe_sky, list_experiments, run_experiment, export_run,
)
project = load_project("examples/projects/circular.json")
run = simulate(project, on_progress=None, cancel_token=None)
assert run.status == "completed"
export_run(run, "results/circular", formats=["csv", "npz", "svg", "png"])
```

`simulate` accepts immutable validated input and returns read-only arrays, stable body index and structured status. Invalid input raises typed `ValidationError` with path and code; solver failure returns failed result or documented typed exception prior to valid initialization; cancellation never represented as success. `orbital_elements(relative_r_m,relative_v_m_s,mu_m3_s2)` returns conic classification, defined fields and undefined reasons. `query_ephemeris(targets,epochs,center,provider="builtin")` returns framed states and provenance; `observe_sky(targets,epochs,observer,refraction=False)` returns labeled angular coordinates with validity flags. `run_experiment(id, overrides, seed=0)` checks parameter schema; sweep returns per-run status and metrics rather than deleting failures. `export_run` writes atomically; optional rendering dependencies imported on demand. Public functions accept pathlib paths; no Qt imports when headless. No callback inside solver mutating state; a callback exception stops safely with typed error. Reuse typed result in CLI and GUI.

### 5.4 CLI commands and exit policy

```
aethercosmos doctor --json
aethercosmos validate examples/projects/circular.json
aethercosmos experiments list
aethercosmos experiments show circular-orbit
aethercosmos experiment circular-orbit --set radius_m=10000000 --out runs/circular
aethercosmos simulate examples/projects/circular.json --out runs/demo
aethercosmos ephemeris --target mars --epoch 2025-01-01T00:00:00 --scale utc --center sun --out runs/mars
aethercosmos sky --target moon --epoch 2025-01-01T00:00:00 --scale utc --lat 35 --lon 24 --height 0 --out runs/moon
aethercosmos inspect runs/demo --json
aethercosmos export runs/demo --format csv,npz,svg,png --out exports/demo
aethercosmos render runs/demo --mp4 exports/demo.mp4 --fps 30 --width 1920 --height 1080 --seconds 12
aethercosmos studio examples/projects/circular.json
```

CLI returns 0 for completed/valid requested operation (event stopped only if command explicitly allows event termination), 2 for input/config error, 3 for missing capability, 4 for numerical/solver failure or unexpected terminal event, 5 for I/O error, 6 for budget/cancellation (130 for SIGINT where conventional). stdout machine JSON for `--json`, logs stderr, no ANSI codes in JSON, paths and exact warnings. `doctor` checks Python, dependencies, CPU renderer, offline data validity, FFmpeg and optional adapters with availability vs qualification status. Running `--help` and `doctor` must not download or import heavy optional GUI dependencies. CLI `--set` uses typed JSON values and whitelist; never `eval`. No live network commands in A–F.

## 6. Studio interaction and visual identity

Aim for scientific elegance: dark navy astronomical workspace and light publication theme, subdued grid, one accent per body with colorblind-safe palette and patterns, high-contrast axes and legible typography, no glitter or fabricated textures. User controls include open/new/save, undo/redo of edits, run/pause playback/cancel, speed, reset camera, projection switch, ruler, trail length, vector visibility, reference frame view, diagnostics and export. Distinguish pause playback from pause simulation; v1 pause affects playback only, cancel stops computation. Every slider has a numeric field, unit and valid range. Body editor shows name, role, mass or μ, physical radius, Cartesian state and optional element-based editor relative to selected source; changes are transactional and invalid input cannot start a run. Show warning banner for large fixed steps, non-Newtonian validity, stale results, unknown ephemeris data age and approximate modes. Save dirty indicator and unsaved confirmation. 1280×720 minimum usable desktop with resizable dock panels; 100%, 150% and 200% DPI tests; keyboard actions and focus, accessible names, dark/light consistency.

Layout: left project tree (bodies, observers, presets, runs), center viewport with orbit/sky tabs, right inspector (properties, elements, selected body, solver status), bottom plots and timeline with linked cursor. Show a fixed HUD with model, physical time, simulation epoch and playback speed; selected body's ID and position, legend and unit. Orthographic camera uses an explicit right-handed view basis, perspective clips behind near plane and avoids divide-by-zero; zoom around selected origin, orbit rotation by normalized quaternion or stable camera basis, pan and fit. Draw axes/grid plane, paths, current markers, velocity/acceleration arrows (scaled independently with legend), barycenter, periapsis/apoapsis markers and swept-area segments when mathematically meaningful. Distinguish physical radii from enhanced markers; if radius exaggerated, display scale. Use view-relative subtraction before converting to pixels to avoid catastrophic precision loss. Trails are clipped/decimated for display only with maximum projected error or explicit sampling strategy; plots and scientific data remain full resolution. No implied physical relation from apparent screen intersections. In 3D painter mode stable depth sort by camera z then ID, not hidden surface accuracy; no need to fake ray tracing.

Plots: position vs time, speed, distance to reference body, specific energy/angular momentum, total conserved quantities and scaled residuals, orbital elements with discontinuity-aware angle display, comparison error, sweep metrics. Time cursor reads actual samples or display interpolation; no extrapolation after last sample. Sky panel supports equatorial RA/Dec and azimuth-altitude/horizon polar chart with east-of-north convention, below-horizon marker toggle, local site and source badge. No star catalog required in initial release; only actual supported ephemeris bodies. Synthetic orbit view and actual sky view cannot share misleading labels. Export plot with title, axis labels, units, legend, epoch, model and source; preserve SVG vector primitives for axes, labels and curves where practical (not a raster image in SVG wrapper). PNG 1920×1080 at minimum and arbitrary bounded dimensions; verify via decoding. Video animation consumes immutable trajectory, frame time mapping `t_start+(t_end-t_start)*k/(F-1)` for F≥2, explicit one-frame policy, integer FPS, fixed pixel dimensions, no wall-clock simulation. MP4 encode from staged numbered PNG frames or raw pipe to FFmpeg without shell; selected encoder tested by doctor, process timeout/cancellation, even dimensions for yuv420p, no hidden network, stdout/stderr bounded. Validate frame count, timestamps, duration and video stream via ffprobe; atomic final rename. Default 12s ×30 fps and 1080p, no audio needed. Publish scene and plot panels with consistent time labels and a small source footer; output is scientific explanation, not a fictional space documentary.

## 7. Requirement and evidence governance

Every campaign ID below is a unique hard requirement group, with child atomic IDs recorded by implementer as `COS-A1.01`, etc. Initial state OPEN, evidence UNVERIFIED. Common gates apply to each: implementation on real production paths; positive and negative test cases; typed failures; documented commands; exact candidate revision and test artifact; no placeholders; update `evidence/requirements.json` linking owner, files, test names and status. Numerical tests must name independent oracle (analytic closed form, separately derived scalar computation, published reference data, or independent library with different implementation roots). A dependency's own function called twice is not independent. Tolerances are fixed pre-measurement, expressed in nondimensional units or explicitly SI. If a target is physically ill-posed, record blocker, derive corrected contract in ADR, obtain approval for hard requirement change, and rerun dependents. Native framework review in this handoff is not an independent external scientific certification.

Common status: `VERIFIED|PARTIAL|UNVERIFIED|FAILED|N/A` (N/A requires rationale and is forbidden for required A–F features). Separate code quality, scientific correctness, installation readiness, performance and release verdicts. For each run retain `commit`, OS, Python, dependency lock hash, data hashes, commands, seed, logs, measured values and tolerance. No fabricated green gates; CI workflow present is not CI executed. Evidence on stale branch/head must be reconciled, not inherited automatically. Required gate on latest revision must run both Windows and Ubuntu, with actual desktop/export tests rather than mocked GUI. The target repository was not inspected in this planning session; next agent must reconcile existing structure and branch status before changes.

## 8. Initial release campaigns A–F

The order is A → B → C → D → E → F. Work within each in numeric order except genuinely independent test/document packets. Produce one vertical slice early (circular orbit through SDK and CLI), then extend. Scope checks on each subcampaign and aggregate checks at each letter; final full CI matrix only at F5. Every heading below carries its own deliverables and gates; shared contracts in sections 3–7 are normative.

### A1 — Repository baseline, toolchain and requirement ledger

**Requires:** none. Inspect actual repo HEAD, branches, open PRs and existing manifests. Preserve functioning code; create isolated implementation branch from selected parent. Establish src-layout package, Python 3.11/3.12 pins, core vs studio/export extras, lock generation per OS, Ruff, pytest and type checking for public boundaries. Record dependency admission and license evidence, model assumptions, hard requirements and owners. Set up scoped CI and final matrix without suppressing existing checks. Create `doctor` skeleton only if it actually reports working capabilities; do not claim readiness until F. **Acceptance:** fresh core installation and import on available reference environment, CLI help succeeds without GUI/network; lock resolves reproducibly; requirement ledger contains all A1–L5; clean checkout instructions execute. **Adversary:** wrong Python, paths with spaces, missing optional module, preexisting changes. Preserve branch and parent hashes in checkpoint.

### A2 — Typed SI units, frames, epochs and validation

**Requires:** A1. Implement units, epoch and frame descriptors, finite arrays, stable body IDs, mode-specific validators, resource preflight. Expose conversions among m/km/AU, s/day, rad/deg, m/s/km/s, and explicit mass/μ policy. Reject mixed frame subtraction without compatible descriptors. **Acceptance:** exact AU constant, m↔km↔m round-trip relative error ≤2e-15 for normal scales, rad/degree round trip within 2e-15; reject duplicate IDs, negative mass, NaN, invalid arrays and bad epoch scale; near-zero and large magnitudes handled without silent overflow. Validate at both SDK and JSON entry. **Adversary:** bool accepted as number, hostile sizes, negative zero, non-ASCII names, underflow, origin mismatch. Fixture schema validation and semantic errors must agree.

### A3 — Project schema, storage and revision identity

**Requires:** A2. Implement strict JSON I/O, versioned schema and atomic replacement, deterministic canonical project hash, physics vs presentation separation, immutable validated snapshots. Mode-specific fields required and unrelated options rejected. Include sample project and schema docs. **Acceptance:** save/reopen retains all physics fields, key-order permutations same physics hash, changing mass changes hash, camera change does not; corrupted JSON/unknown version cannot replace prior valid file; interrupted staged save preserves original; Windows locked-file error typed. **Adversary:** duplicate keys, `../` and symlink escape, unsupported extension, file truncation, read-only location, oversized metadata. Test natural CLI `validate` on both valid and invalid fixture, verify exit codes and error paths.

### A4 — Scientific math helpers and reproducible fixture infrastructure

**Requires:** A2. Implement stable norms, vector cross/dot, rotation matrices, angle wrapping, nondimensional scaling, analytic circular states, seed manager and independent test fixture generators. Production helpers may not be reused to compute oracle values in tests. Define relative and absolute scaled residual utilities and finite assertions. **Acceptance:** orthogonal rotations `||RᵀR-I||∞≤1e-13`, determinant +1 within 1e-13, inverse transform residual ≤1e-12; cross basis right handed; circular angle difference across wrap correct; seeded sample order reproducible; generated analytic samples match separately calculated trigonometric oracle. **Adversary:** collinear vectors, angle near π, zero normalization, extreme scales, degenerate camera basis. Store fixture generation source and version, not generated hashes without bytes.

### A5 — Result lifecycle, SDK and bounded runner

**Requires:** A3–A4. Build immutable run metadata, cancel token, budget estimator, progress contract, result writer and CLI inspect. Provide typed errors, run status and per-run provenance. Connect a simple physically valid inertial motion test path for lifecycle testing, then B/C supply gravity. **Acceptance:** finite read-only arrays, expected shapes and time order; deterministic same-input run hash independent of start audit time; cancellation before start returns cancelled; invalid metadata rejected; archive round-trip exact arrays; CLI verifies checksums and statuses. **Adversary:** callback exception, cancelled run overwriting completed one, broken manifest hash, malicious NPZ object array, huge shape, output collision. SDK import without Qt, and explicit `UNAVAILABLE` capability for unimplemented solver choices, not a fake result.

### B1 — Relative state and robust orbital elements

**Requires:** A. Implement relative state, energy, angular momentum, eccentricity vector and conic classification, p/a/q/Q/period, singularity-aware orientation, element-to-state inverse. Use atan2 rather than fragile acos ratios. **Acceptance:** 100 deterministic random nondegenerate cases e∈[0.01,0.9], inclination in [0.05,3.09] recover state with scaled norm ≤1e-10; hyperbolic fixtures e=1.5, negative a, physical anomaly; radial/circular/equatorial/retrograde singular cases return reasons, no NaN; near escape classified by declared threshold. **Adversary:** e near 1, nearly zero h, nonphysical p, ν outside hyperbola, swapped origin. Compare circular and eccentric analytic equations independently.

### B2 — Kepler anomaly solvers and analytic conic curves

**Requires:** B1. Implement bracketed elliptic/hyperbolic anomaly solvers, Barker reference and analytic conic sampling with finite domain. Analytic elliptic time propagation includes multi-revolution and backward-time support within precision budget. Curve sampling for open orbits must stop before asymptote, user sets radius/time extent. **Acceptance:** sweep e=0,0.5,0.99,0.999999 and M across wrap, residual ≤1e-12 scaled; hyperbolic residual ≤1e-11 for e=1.0001–3 and |M|≤100; exact circular phase within 1e-12, analytic ellipse closes at period within 1e-10; Barker samples satisfy time equation. **Adversary:** near-zero derivative, huge revolution count losing phase resolution, malformed anomalies, overflow sinh. Reject unresolvable time rather than returning incorrect phase.

### B3 — Adaptive two-body propagation

**Requires:** B1–B2, A5. Implement DOP853 adapter, SI scaling, separate tolerances, requested outputs, bounded steps, cancellation and status. Treat numerical trajectory as authoritative; analytic curve overlay separate. **Acceptance:** dimensionless circular case after one period position and velocity error ≤1e-8; e=0.6 one period ≤1e-7; independent hyperbolic and parabolic finite-time state error ≤1e-7 against analytic anomaly/Barker solutions; tighter tolerance improves aggregate error on smooth test sequence; output times exactly requested, no hidden resampling. **Adversary:** singular radial infall, evaluation limit, invalid tolerance, reversed times not advertised by simulator, tiny step no progress. Report error status rather than truncating completed output.

### B4 — Fixed-step velocity Verlet and orbit comparison

**Requires:** B3. Implement fixed-step symplectic integrator for position-only central force and generic paired force interface. Require integer time grid; compute comparison to analytic orbit and adaptive solver using identical outputs. **Acceptance:** circular h=T/1024, 20 periods scaled energy drift ≤2e-5 and angular momentum residual ≤1e-10; convergence over one period with h=T/128, /256, /512 has observed order in [1.8,2.2] from position error ratios; forward then backward step sequence returns initial state within 1e-10 for 100 smooth steps in internal test; off-grid duration rejected. **Adversary:** velocity-dependent force passed into Verlet, too-large step warning, shortened final step, integer overflow. Plot error vs step without calling adaptive solver exact truth.

### B5 — Two-body experiments and CLI vertical slice

**Requires:** B1–B4. Deliver editable presets circular orbit, eccentric orbit, escape speed, inclination; parameter validation, analytic comparison metrics, command line output and docs. Include swept-area calculation from h/2 and sampled triangle approximation labeled distinct. **Acceptance:** one CLI experiment produces verified run bundle from documented command; circular speed and escape ratio √2 within 1e-12; equal elapsed intervals give equal analytic swept areas; sampled swept-area error decreases as sampling refined; changing radius changes period by r^(3/2) for fixed μ within numerical tolerance. **Adversary:** invalid e, radius inside body, wrong units, no-solution parameter set. Presets must be actual data-driven experiments; no hardcoded result numbers shown as computed.

### C1 — Direct N-body force kernel and test particles

**Requires:** B4. Extend force evaluation to stable massive pair order and massless test particles; vector block optimization optional only with scalar reference. Enforce singularity guard and scratch bounds. **Acceptance:** independent scalar oracle for random 2–32 body sets agrees scaled acceleration ≤2e-13; two massive pair force sum scaled ≤1e-14; adding any massless particle does not alter massive trajectories on deterministic baseline; permutation of input IDs yields identical canonical result on same platform; isolated massless particle rejected when no source unless inertial fixture. **Adversary:** duplicate/coincident bodies, tiny separations, many zero masses, overflow, oversized pair allocation. Document complexity and avoid silent softening.

### C2 — Barycenter, multi-body solvers and conservation

**Requires:** C1, B3–B4. Integrate all bodies in a single state with shared time step, track COM, energy, momentum and angular momentum in inertial frame. Support translating frame view without changing state. **Acceptance:** unequal-mass circular binary 10 periods at h=T/1024 scaled energy error ≤2e-5, COM residual ≤1e-10, angular momentum ≤1e-10; adaptive one-period state scaled error ≤1e-8 against barycentric analytic state; boosted translated fixture relative positions within 1e-9 under moderate scales; independent scalar diagnostic oracle ≤1e-12. **Adversary:** COM of only zero mass, zero total energy normalization, huge offset, sorted IDs change labels, accumulated roundoff. Display conservation only for applicable closed model.

### C3 — Close approach, terminal contact and failure semantics

**Requires:** C2. Implement initial overlap rejection, adaptive root bracketing for supported transverse events, fixed-step unresolved-contact status, ordered event records and safe partial outputs. Add terminal separation guard for zero-radius bodies. **Acceptance:** two-body radial approach with known independent high-accuracy root or ballistic contact fixture matches root time within 1e-7 scaled and separation residual within 1e-7 length; no state after terminal contact; simultaneous fixture sorted deterministically; fixed-step high-speed crossing flagged even if endpoints separated; adaptive ambiguity marked explicitly. **Adversary:** initial touching and separating vs approaching, grazing, multiple crossings in step, zero radius collision, cancellation at event. No post-collision energy conservation claim or fake merger.

### C4 — Planetary, binary and restricted-particle experiments

**Requires:** C2–C3. Implement synthetic solar-like system with 1–8 illustrative planets, unequal binary, and massless test-particle experiment; specify initial state derivation and approximate nature. Include barycenter and relative orbit trails, period ratios and close approach summary. **Acceptance:** all presets editable and run headless; synthetic two-planet initial radial ordering preserved over specified short fixture horizon within predeclared expected bounds; binary COM visibly fixed in COM view and metrics agree; test-particle influence exactly absent in same canonical massive run; equilateral three-body finite-time fixture position error ≤1e-6 for one period adaptive. **Adversary:** mistaken central body fixed while applying recoil, inconsistent G/mass, planetary visual radii exaggerated without notice. Do not market synthetic positions as today's real system.

### C5 — Parameter sweeps and convergence workbench

**Requires:** C4. Implement deterministic sweep runner over mass, eccentricity, step size and solver tolerance, cartesian product bounded by run/sample budget, serial default, per-run metrics/status and cancellation. Export table with input hash and labels. **Acceptance:** 3×4 sweep yields exactly 12 rows, stable order and no dropped failure; radius sweep period slope 1.5±0.01; step refinement shows second order on smooth fixture; failed input row carries diagnostic not fake zero; repeated same seed/config same numeric arrays on same environment. **Adversary:** duplicate values, huge Cartesian product, cancellation mid-sweep, mixed units, heterogeneous result extent. No claims of universal orbital stability from finite-time sweep.

### D1 — Offline astronomical clocks and reference frames

**Requires:** A, C. Implement Astropy time adapter with UTC/TAI/TT/TDB, two-part JD preservation, IERS disabled auto-download, data coverage status. Frame compatibility check; transformations for ICRS-aligned geometric states and observer frames with explicit origin. **Acceptance:** UTC→TAI→UTC round-trip within 1 μs for covered normal epochs; 2016-12-31 leap-second fixture yields two SI seconds from 23:59:59 to 2017-01-01 00:00:00; frame rotation/inverse fixtures within 1e-10 scaled for pure rotations; offline network denial test succeeds; unsupported UT1 epoch reports warning/error. **Adversary:** UTC leap second invalid in normal datetime, malformed time scale, epoch outside table, frame/center mix. No fabricated Earth orientation extrapolation.

### D2 — Builtin solar-system ephemerides

**Requires:** D1. Wrap Astropy builtin barycentric position/velocity APIs for documented supported names, explicit epoch list and center (solar-system barycenter, Sun, Earth where meaningful). Convert AU/km and speed consistently; capture provider and data version. **Acceptance:** target-center identity returns zero geometric state; pair antisymmetry and triangle closure ≤1e-12 scaled for same epochs/source; compare pinned JPL Horizons reference for a few supported planets with independently preset loose tolerance e.g. ≤0.01 AU at 2025-01-01 for Mars and Jupiter geometric barycentric vectors, matching frame and center (actual observed error reported, never invented); no network. **Adversary:** `get_sun` apparent coordinates subtracted from barycentric vector, unsupported name, stale data, wrong TDB/UTC label. If external fixture unavailable, mark comparison UNVERIFIED and obtain during implementation.

### D3 — Observer site, equatorial and local sky coordinates

**Requires:** D2. Implement site validation and local observation pipeline with documented Astropy transforms and default zero pressure. Distinguish geometric Cartesian states from observer-dependent positions; RA/Dec from explicitly identified equatorial frame, AltAz east-of-north. **Acceptance:** synthetic direction at celestial equator transits an equatorial site near zenith under matching rotation assumptions; independent spherical formula using hour angle agrees ≤1e-10 rad away from poles for pure geometric transform; real Sun/Moon comparison with independently sourced aligned fixture ≤1° for documented builtin regime; all azimuths wrapped, altitude bounded. **Adversary:** longitude sign, pole/zenith undefined azimuth, below horizon, incompatible epoch/site, refraction absent. Offline IERS warning exposed in SDK, CLI and GUI.

### D4 — Local table import and ephemeris-to-model initialization

**Requires:** D2, C4. Define CSV+sidecar parser, strictly increasing explicit times, SI conversion, frame/center consistency, checksum and source metadata. Support interpolating within domain with linear method labeled; no extrapolation or inferred velocity unless a derivative estimator explicitly selected (defer estimator). Create dynamics project from same-epoch geometric state with user-confirmed masses and inertial axes. **Acceptance:** known linear synthetic table exact to 1e-12 scaled; irregular samples supported; malformed headers, duplicate times, missing velocity for dynamics import rejected; source immutable, derived project records parent hash; initial state matches imported geometry; new simulation distinctly labeled. **Adversary:** mixed TDB/UTC rows, ambiguous center, malicious path, unit mismatch, unsorted rows, oversized table. Do not claim interpolation improves ephemeris accuracy.

### D5 — Astronomy experiment suite and diagnostics

**Requires:** D3–D4. Deliver editable planet positions, Earth–Moon geometric comparison, Sun daily horizon track and planetary apparent sky track presets. Explain epoch, observer, geometry and approximations in preset help. Ensure each runs locally with bundled astronomy data at covered fixture epoch; user can choose other valid times. **Acceptance:** 4 presets produce actual arrays and labeled source/validity metadata; daily track has ordered time, altitudes finite, independent fixture within agreed tolerance; Moon state not confused with Earth's center; result export round-trip retains frame and data source; disconnected network test. **Adversary:** polar day/no sunrise, invalid time interval, invalid location, request unsupported provider; show no event rather than forced event. Total initial presets at least 12 across B/C/D plus one explicit convergence preset.

### E1 — Native desktop shell and project editor

**Requires:** A–D. Build Qt main window, project tree, inspector, experiment library, dock layout, keyboard actions, validation and undo/redo of edits. Open/new/save use actual schema and immutable revision snapshots; no sample-only UI. Mode-specific fields show/hide appropriately. **Acceptance:** headless Qt test opens project, edits mass, undoes, saves, reopens and compares physics hash; invalid input prevents run; 1280×720 and 150% scaling screenshot review with no clipped primary controls; keyboard navigation and focus labels available. **Adversary:** cancel unsaved confirmation, nonexistent file, invalid text, repeated save, non-ASCII path. No network or GL device needed.

### E2 — CPU 3D orbital viewport and reference-frame controls

**Requires:** E1, C. Implement pure camera projection, depth sorting, zoom/pan/rotate, fit view, selectable bodies, paths, reference origin, axes, physical vs marker radii, velocity and acceleration arrows with units. Integrate with scene data snapshots. **Acceptance:** analytic orthographic fixtures project three basis axes correctly; 90° camera turn projects expected coordinates within one pixel; fit all visible bodies with margin; perspective near-plane clipping produces finite coordinates; CPU viewport displays correct inclined orbit and unequal binary. **Adversary:** coincident projected bodies, near-plane crossing, extreme zoom, empty scene, large astronomical offset, NaN camera. Visual review uses real scientific trajectories and no fake starfield indicating data.

### E3 — Timeline, job lifecycle and linked inspection

**Requires:** E2, A5. Implement background compute, progress, cancellation, stale job rejection, timeline and time cursor, playback speed, pause, scrubbing, event markers and run history. The cursor drives scene, numerical inspector and plots using actual data or labeled interpolation. **Acceptance:** edit during slow run then start another; old job cannot overwrite newer result; cancellation acknowledged at bounded safe step and GUI stays responsive; seek first/last and middle matches array samples; 30 fps playback of 16 bodies/2000 trail points target on reference CPU; no duplicate timers or worker leak in 20 open/close cycles. **Adversary:** close while busy, late callback, rapid repeated run, failed solver, zero-duration history. Measure latency independently of simulation computation.

### E4 — Scientific plots, diagnostics and sky views

**Requires:** E3, D5. Implement linked orbit, conserved quantity, element, error, sweep and horizon plots; meaningful undefined values shown as gaps with explanation, not zero. Sky chart labeled angular axes and observing site, source, validity and time. **Acceptance:** plotted energy trace equals exported diagnostics for selected sample indices; null apoapsis for hyperbola; angle wrap correctly broken/unwrapped as user chooses; sky azimuth east-of-north fixture places markers correctly; exported plot title and units match actual data; toggling reference body cannot change underlying history. **Adversary:** near-zero energy, discontinuity, all missing element series, one sample, below-horizon visibility. Assess light/dark contrast, axis crowding and labels using real screenshots.

### E5 — Integrated experiment gallery and scientific teaching flow

**Requires:** E4. Polish at least twelve editable presets with experiment question, parameters, model limits, expected relationship and actual measured result; include circular/eccentric/escape/inclination, binary/test particle/planetary, step convergence, ephemeris comparison, Sun horizon, Moon geometry and planet sky. Provide guided two-run comparison and reset. **Acceptance:** automated gallery smoke opens and runs each preset via production SDK; user can modify a parameter and rerun without leaving studio; independently review four workflows (orbit, binary, convergence, sky), save/export each; no dead controls or unimplemented menu actions. **Adversary:** user invalidates expected relationship via override, stale result after reset, partial run marked complete. Reference screenshots and tutorial reflect actual build, not aspirational mockups.

### F1 — Scientific data export and round-trip import

**Requires:** A5, E. Complete CSV, NPZ, JSON sidecars and validated bundle import/export, shape and checksum checks, failure handling and metadata. Support source-frame and time metadata across all modes, consistent column order and numerical precision. **Acceptance:** round-trip all three modes without array loss beyond CSV float round-trip tolerance; sample count, body IDs, units, epoch and provenance equal; manifest tampering rejected; cancelled write leaves prior artifact unchanged; no rendering decimation in scientific outputs. **Adversary:** invalid ZIP sizes, object dtype, stale sidecar, duplicate IDs, truncated CSV, permission denied, partial result mislabeled. Export independently parsed by stdlib CSV and NumPy.

### F2 — SVG/PNG publication and MP4 production

**Requires:** E4, F1. Build CPU scene and scientific plot export, shared timeline rendering, annotated video frames and subprocess encoding with FFmpeg. Include reproducible theme, figure sizes and no dependency on interactive display. **Acceptance:** SVG parses and contains vector paths/text for figure axes and curves; PNG decodes with requested size and nonblank pixels; 12-second 1080p 30 fps demo has 360 decoded frames, correct timestamps within one frame and duration, actual orbit positions visible; first/middle/last frames checked against source trajectory. **Adversary:** missing encoder, odd dimensions, nonzero FFmpeg exit, cancelled export, paths with spaces, overly long video. No zero-byte file or success without validation; run on Windows and Ubuntu.

### F3 — Aether exchange contracts and portable scientific reporting

**Requires:** F1–F2. Implement trajectory exchange envelope, AetherGrid sweep table, AetherMathStudio parameter/function descriptors, AetherScholar reproducibility manifest and AetherPhysics initial-state adapter. Add canonical sample bundles and independent reader fixtures; no sibling repo dependency. **Acceptance:** round trip `aether.trajectory.v1` fixture preserving SI values, epoch, frame, interpolation/status; reject incompatible frame and unknown major version; grid rows reflect all sweep outcomes; report includes input and result checksums, solver and tolerance. Live counterpart integration status separately tracked, not inferred from fixtures. **Adversary:** same field name different unit, unknown schema, stale hash, mismatched body IDs, unsupported event side semantics. No external repository changes without authorization.

### F4 — Installation, offline qualification, performance and documentation

**Requires:** F3. Implement natural PowerShell and Bash commands, pinned wheels, doctor, offline wheelhouse, desktop and headless launch, README/tutorial, numerical limitations, dependency notices and benchmark runner. **Acceptance:** clean Windows and Ubuntu environments install, open studio, run preset, export MP4 and run CLI with network blocked after install; record hardware/OS/versions, wall time and memory; doctor distinguishes installed from qualified; all documented commands tested from root including Unicode/space path. **Adversary:** FFmpeg missing, incomplete wheelhouse, no display, IERS expired, conflicting Python, permissions. Record performance misses as misses, not exclusions.

### F5 — Initial release integration and independent assurance

**Requires:** F4 and all A1–F4. Freeze candidate, run complete CI and independent scientific checks, audit requirement mapping, adversarial fixtures, license/data provenance and build reproducibility; archive actual logs and release report. **Acceptance:** 30/30 A–F groups verified with evidence on final candidate; both OS matrices green, required desktop and MP4 lanes executed, no critical open defect; run fixture reproductions from fresh install; observed numerical results and performance targets disclosed; all G–L remain explicitly future. **Adversary:** intentionally broken unit conversion, mislabeled source, skipped tests, stale CI SHA, false status, benchmark workload drift. Prepare branch/PR and checkpoint; do not merge without user authority. Any failing gate blocks v1.0 readiness even if implementation appears complete.

## 9. Advanced campaigns G–L

These are complete scoped future requirements, not invitations to add speculative buttons in v1.0. Begin only after initial release evidence is accepted. Each campaign extends the schema compatibly or introduces an explicit major migration, preserves A–F regression corpus, and has independent acceptance fixtures. Dependencies listed are minimum; sequential execution recommended. No real-time flight-control or operational navigation claims. All experiments remain scientific/educational.

### G1 — Universal-variable Kepler propagation

**Requires:** F5. Implement a safeguarded universal-variable solver for elliptic, hyperbolic, parabolic and near-parabolic Cartesian states with Stumpff functions evaluated by series around zero and stable trigonometric/hyperbolic forms elsewhere. Solve universal Kepler equation using bracketed residual, derive Lagrange f,g and derivatives, verify `f*gdot-fdot*g=1`. **Acceptance:** nondegenerate cases e=0,0.6,0.999999,1,1.000001,1.5 compare with analytic anomaly and independent DOP853 within scaled 1e-8 over finite validated horizon; time reversal and semigroup within 1e-9 in smooth fixtures; Wronskian within 1e-10. **Adversary:** near-zero argument cancellation, large negative z overflow, radial collision, extreme time span, root ambiguity. Reject outside certified numerical range instead of silently switching models.

### G2 — Local JPL SPK and ephemeris data-pack manager

**Requires:** G1, D4. Implement explicit user import of local kernels with manifest, target IDs, center chains, data coverage, digest, license and precedence. Reuse Astropy/jplephem where sufficient; avoid unnecessary downloads. Separate geometric and apparent queries. **Acceptance:** pinned licensed fixture SPK target state matches independent published Horizons vectors with matching epoch/frame/center within predeclared 1 km position and 1 mm/s velocity tolerance for same ephemeris version where applicable; segment boundary tests, same-target zero, no extrapolation; corrupt/incomplete file rejected. **Adversary:** missing center segment, overlapping kernels, wrong ephemeris version, coverage boundary, giant file, cache contamination. Explicit report when tolerance cannot be justified for different sources. Network disabled by default.

### G3 — SPICE frame and time interoperability

**Requires:** G2. Optional SpiceyPy adapter in isolated process to avoid global kernel-pool cross-project contamination. Support local LSK/SPK/PCK/FK as required by supported transformations, record load order and exact hashes, unload on close. Distinguish frame rotation from full state transform including derivative. **Acceptance:** compare selected local fixture `spkezr` states and `sxform` matrices with independent fixed reference; inverse state transform error ≤1e-10 scaled; frame identity exact, origin translation accounted; two projects conflicting kernels isolated. **Adversary:** missing LSK, wrong time scale, unsupported frame, duplicate kernel priority, invalid coverage, worker crash. Core starts and works without SPICE; no implicit downloading or claims of arbitrary kernel support.

### G4 — General perturbation satellite model visualization

**Requires:** D3, G2. Reuse python-sgp4 for historical/civilian educational satellite examples from locally provided TLE or supported OMM, validated checksum and epoch. Preserve TEME outputs in km/km/s until explicit conversion; use WGS-72 default per reference and record gravity option. No reinterpretation as osculating elements or guaranteed future location. **Acceptance:** official published SGP4 reference test vectors reproduced within 1e-3 km and 1e-6 km/s for supported fixtures; propagate errors explicitly; frame conversion tested against independent fixture; TLE epoch age displayed. **Adversary:** bad checksum, mismatched catalog IDs, decayed object error, invalid epoch, TEME mistaken for ITRS/ICRS, stale TLE. Offline historical/synthetic examples only; no live tracking or operational prediction guarantees.

### G5 — Astronomical data provenance and cross-provider comparisons

**Requires:** G2–G4. Implement provider comparison table with matched target, origin, frame, epoch, time scale, correction and kernel model; separate observed discrepancy from estimated accuracy. Add offline data pack index and validity UI, explicit manual refresh/import instructions. **Acceptance:** fixture comparing two providers reports actual vector residuals; mismatched aberration/frame/model rejected or marked non-comparable; same data hash recognized as shared evidence, not independent; report data age/coverage; remove local pack without corrupting existing run. **Adversary:** cached file swapped, source name alias, same library called twice as oracle, missing license, out-of-range epoch. No false claim of independence for providers using same underlying ephemeris.

### H1 — Long-horizon symplectic dynamics and integrator qualification

**Requires:** G1, C2. Add mature high-order or splitting integrator through admitted library (e.g. externally installed REBOUND comparison; only integrate if license compatible) or independently implemented documented composition for smooth position-only conservative gravity. Preserve fixed step and synchronized outputs; validate negative substeps if used. **Acceptance:** smooth circular/elliptic 100-period fixture shows bounded energy envelope and declared order in refinement; compare to independent adaptive trajectory over short horizon and trusted external baseline; report long-run phase drift and cost; no close encounter misuse. **Adversary:** hierarchy breakdown, eccentric periapsis unresolved, output time shortened step, invalid force, restart discontinuity. Never claim exact invariant conservation or global validity from this test.

### H2 — Restricted three-body problem and rotating frames

**Requires:** H1. Implement normalized circular restricted three-body equations in rotating barycentric axes, Coriolis and centrifugal terms, mass ratio μ∈(0,0.5], Jacobi constant `C=2Ω-v²`, Ω includes gravitational and centrifugal terms. Solve collinear equilibrium roots in disjoint intervals; L4/L5 analytic. **Acceptance:** μ=0.01 equilibrium residual ≤1e-10, triangular points `(0.5-μ,±sqrt(3)/2)` correct; Jacobi scaled variation ≤1e-8 for predeclared smooth DOP853 fixture; rotating/inertial state transforms include frame velocity, inverse ≤1e-10. **Adversary:** μ→0, collision singularity, wrong Coriolis sign, rotating frame mislabeled inertial. Zero-velocity contour masks forbidden region from actual C, not arbitrary colors.

### H3 — Resonance, stability and chaos experiments

**Requires:** H2. Implement finite-time sensitivity from nearby trajectories with declared perturbation and renormalization interval, Poincaré sections via oriented event crossing, orbital frequency ratio diagnostics and resonance angles with explicit definitions. **Acceptance:** harmonic reference Lyapunov estimate approaches zero within 0.02/Tunit over prescribed horizon; independent simple exponential variational fixture returns known exponent within 1%; CR3BP section crossing residual ≤1e-8; angle wrap does not induce false libration. **Adversary:** shadowing assumption, grazing section, too-short sample horizon, perturbation below precision, chaotic trajectories diverge despite correct integrator. Report finite-time estimator and sensitivity, never certify global chaos/stability from one trace.

### H4 — Extended bodies, mergers and softened toy dynamics

**Requires:** C3, H1. Add explicitly selected perfectly inelastic merge model conserving mass and linear momentum, position at COM, radius rule (volume additive for chosen density interpretation), internal angular momentum ledger and energy change. Separately implement Plummer softening `a∝r/(r²+ε²)^(3/2)` with matching potential. No real fragmentation/tidal physics. **Acceptance:** equal and unequal mass collision fixtures preserve mass and P scaled ≤1e-12; angular momentum accounted by orbital+spin ledger; mechanical energy change reported, not automatically asserted negative for all gravity configurations; softened force equals independent potential finite-difference gradient within 1e-6; ε→0 convergence away from overlap. **Adversary:** simultaneous merger ordering, zero total mass, unresolved contact, incompatible integrator, negative softening. Preserve v1 stop-at-contact default.

### H5 — Ensembles and small stellar-system experiments

**Requires:** H3–H4. Define seeded spherical distribution and velocity sampling, optional equilibrium-inspired toy presets, virial ratio `2K/|U|`, center drift, radial density and escape proxy. Use direct small-N baseline; no claim of actual galaxy modeling. **Acceptance:** identical seeds give identical initial arrays on same versions; sampled isotropic directions have mean near zero under prespecified statistical bound; diagnostic mass histogram integrates to total mass; virial ratio matches independent scalar calculation; convergence with solver step for short smooth fixture. **Adversary:** distribution not equilibrium, random seed reused across ensemble lanes, overinterpreted escape, extreme close encounter. Label synthetic system and finite-sample uncertainty; publish failures and unresolved events.

### I1 — Perturbation force registry and J2 oblateness

**Requires:** H1, G3. Add explicit noncentral acceleration model with tagged parameters, inertial body-axis transform, standard axisymmetric J2 perturbation `aJ2=1.5 J2 μ R²/r⁵ [x(5z²/r²−1), y(5z²/r²−1), z(5z²/r²−3)]` in equator-aligned axes. Define associated potential, applicability and invariant expectations; no automatic addition to unrelated bodies. **Acceptance:** J2=0 reproduces point-mass baseline; independent finite-difference potential gradient scaled residual ≤1e-6; equatorial symmetry and rotation fixtures; averaged nodal rate agrees with first-order secular formula within 5% in weak J2 near-circular test. **Adversary:** body-axis misalignment, missing reference radius, wrong sign, inside-body use, mixing J2 conventions. Explicit warning for limits of secular comparison.

### I2 — Nonconservative drag and radiation-pressure toy models

**Requires:** I1. Add simplified exponential atmosphere with bounded altitude validity, rotating-atmosphere relative velocity, drag `-0.5 ρ Cd A/m |vrel| vrel`; optional idealized solar pressure with declared illumination and area/mass. Use adaptive integrator; report energy/work in appropriate frame, no operational atmospheric forecast. **Acceptance:** constant-density no-gravity one-axis analytic decay `v=v0/(1+k v0 t)` matches ≤1e-7; drag work nonpositive in atmosphere rest frame; zero coefficient reproduces baseline; radiation inverse-square fixture ratio correct within 1e-12. **Adversary:** negative density, below model altitude, zero spacecraft mass, shadow discontinuity, mistaken inertial energy monotonicity. Unavailable environment data remains unavailable, not invented.

### I3 — Impulsive maneuvers and idealized transfer experiments

**Requires:** G1, I1. Support user-authored educational instantaneous velocity changes at explicit times, inertial or validated local orbital RTN basis, left/right event states, piecewise propagation and delta-v ledger. Provide idealized coplanar circular Hohmann transfer and bi-elliptic comparison in dimensionless examples, not mission plans. **Acceptance:** independent textbook equations for a two-radius circular transfer reproduce transfer time and delta-v within 1e-10 relative, final circular state within 1e-7; event position continuous and velocity jump equals vector; RTN orthonormal right-handed residual ≤1e-12. **Adversary:** radial motion undefined RTN, same-time impulses ordering, off-grid fixed-step event, incompatible target frame, event interpolation. No automatic operational guidance.

### I4 — Geometric eclipses, transits and event intervals

**Requires:** G2, I3. Implement finite angular disk geometry for spherical bodies and observer, angular separation via atan2, apparent angular radii asin(R/d) for observer outside sphere; distinguish geometric occultation from photometric modeling. Bracket contact/visibility intervals with configurable sample resolution, root refinement and unresolved grazing flags. **Acceptance:** independent synthetic conjunction fixture yields known ingress/egress within 1e-6 scaled time; disjoint/partial/total/annular cases classified from geometry; time ordering and boundary containment; limiting point source behavior correct. **Adversary:** observer inside body, overlapping intervals, tangency, missed events between samples, apparent vs geometric time mixing. No promise of exhaustive eclipse catalogs or photometric light curves.

### I5 — Light-time, phase and observation diagnostics

**Requires:** I4, G5. Implement explicit simple light-time correction in valid fixed/inertial geometric model by solving emission time equation; distinguish from full relativistic apparent-place correction using upstream astronomy API. Compute phase angle from observer/body/light vectors and Lambert-sphere illustrative brightness normalized dimensionlessly. **Acceptance:** stationary source delay equals distance/c within 1e-12 scaled, uniform-motion analytic case ≤1e-9; phase at full/new/quadrature matches analytic values; coordinate origin translation leaves angles unchanged; no double correction when provider already returns apparent positions. **Adversary:** missing emission epoch coverage, convergence failure, observer inside body, invalid reflectance, interpreting normalized brightness as magnitude. Document ignored aberration/relativity unless provider applies them.

### J1 — Observation datasets and residual modeling

**Requires:** G5, I5. Define local synthetic/curated civilian observation tables containing time, station, observable type, value, units, covariance and provenance; support range, range-rate and angular direction on declared model. Use tangent-plane or wrapped residual to avoid RA discontinuity, reject inconsistent covariance. **Acceptance:** independently generated synthetic observations produce residual near zero at true state; covariance whitening matches Cholesky reference; angular wrap and zenith cases tested; missing observations explicitly masked with reason. **Adversary:** degrees vs radians, correlated errors ignored, singular covariance, mixed timescales, observation outside valid model. No real operational tracking data required; preserve dataset license and consent where relevant.

### J2 — Batch least-squares orbit inference

**Requires:** J1, G1. Reuse SciPy least_squares for bounded initial state estimation from synthetic two-body observations, scale state and residual, define parameter identifiability and covariance approximation only for full rank local linear regime. Report convergence and residuals, not just fitted trajectory. **Acceptance:** prespecified well-conditioned synthetic noisy fixture recovers parameters within expected uncertainty envelope and reduces held-out residual relative to initial guess; noiseless observable case scaled state error ≤1e-6; finite-difference Jacobian checked independently; rank-deficient geometry produces no false tight covariance. **Adversary:** local minima, outlier, near-zero range, overfit, wrong noise units. Separate optimizer termination from scientific validation.

### J3 — Uncertainty propagation and Monte Carlo

**Requires:** J2. Implement seeded perturbation of initial state with validated symmetric PSD covariance, sample ensembles and quantile/coverage estimates; optionally linear covariance propagation via finite-difference state transition checked against ensemble. Use independent random streams per sample derived from master seed and ID, not execution order. **Acceptance:** linear constant-velocity fixture covariance agrees with analytic propagation within 1e-10 for linearized path; Monte Carlo mean/covariance falls in preregistered sampling-error bounds for fixed 4096 samples; failed runs retained; reproducible ordering across worker counts. **Adversary:** non-PSD covariance, singular basis, nonlinear multimodality, quantile extrapolation, failed samples dropped. Never portray uncertainty ellipse as guaranteed collision probability.

### J4 — Educational transfer design and numerical optimization

**Requires:** I3, J3. Add constrained optimization of normalized idealized two-body transfer parameters using SciPy optimize; explicit objective, constraints, initial guess, solver status, independent final propagation. Optional Lambert solver reuse only after license and domain validation, initially single-revolution nondegenerate synthetic cases. **Acceptance:** simple circular transfer comparison matches known analytic reference within 1% in equivalent constrained fixture; optimization candidate satisfies independent endpoint residual ≤1e-6 scaled and objective recalculation; infeasible geometry reported; baseline retained if solver worse. **Adversary:** multiple branches, near-antipodal geometry, singular impulse, infeasible constraint, fake global optimum. No real target selection or operational mission planning.

### J5 — Reproducible model calibration and uncertainty workbench

**Requires:** J1–J4. Add GUI and CLI for synthetic dataset creation, fit/validation split, parameter constraints, residual plots, covariance/ensemble overlay and report. Include prior assumptions, convergence flags, data hashes, objective and loss. **Acceptance:** end-to-end fixed synthetic fixture creates fit artifact and independent held-out score; no test leakage, no automatic cherry-picking; compare noiseless and noisy examples; source and uncertainty metadata round trip. **Adversary:** overfit after split, optimizer failure, invalid fit covariance, altered source file, missing data. Explicitly restrict claims to model and dataset; no inferred real ephemeris accuracy.

### K1 — AetherPhysics and AetherControl state interoperability

**Requires:** F3, I3. Extend exchange with event side records, force model labels, RTN and inertial transforms, explicit input/output state ownership. AetherPhysics receives valid SI initial states; AetherControl consumes sampled simulated states for offline educational control exercises only. **Acceptance:** independent fixture round-trip preserves state and event side; frame mismatches rejected; interpolation across impulse rejected; actual sibling integration verified only with accessible pinned revision and logs. **Adversary:** simulation clock vs calendar clock, dropped acceleration/unit, relative vs absolute state, control output silently acting on dynamics. No implicit live coupling, no mandatory cross-repo installation.

### K2 — AetherGrid, AetherMathStudio and AetherScholar workflows

**Requires:** F3, J5. Implement sweep descriptor with dimensions, parameter units, seed policy and resource caps; math exchange for documented formulas and symbolic inputs as data (not eval); scholar artifact with citation metadata, plots, assumptions and reproducibility recipe. **Acceptance:** grid reader fixture retains failed cells and correct parameter order; math adapter rejects unsupported expression rather than approximating secretly; report reproduces same fixture metrics within tolerance using recorded commands. **Adversary:** schema major mismatch, malicious expressions, altered artifact hash, missing reference, unknown unit. Live integrations separately verified and cannot be inferred from local mocks.

### K3 — Scientific 3D visualization and advanced camera tools

**Requires:** E5, H5. Add optional PyVista/VTK adapter only if qualified and licensed, preserving CPU painter fallback. Render sphere geometry, orbit tubes, vector fields or density surfaces with explicit physical scale vs illustrative size. Implement camera keyframes, deterministic interpolation and orthographic/perspective comparison. **Acceptance:** projection of known geometry agrees with independent camera fixture; frame sequence reproducible within pixel tolerance on same renderer; data remains unchanged by render; CPU mode covers all required scientific views; optional adapter capability detection tested. **Adversary:** missing driver, huge mesh, precision loss, nonuniform scaling, false surface realism. Use procedural assets or licensed textures with exact source and scale disclosure.

### K4 — Scientific animation editor and film production

**Requires:** K3, F2. Add local timeline tracks for camera, annotation, chart cursor, visibility and chapter titles; render from one or several immutable run bundles with explicit time mapping. Presets: Kepler laws, binary barycenter, rotating-frame dynamics and observation geometry. **Acceptance:** 60-second multi-scene film has expected frame count, correct scene boundaries and no discontinuity hidden by camera interpolation; selected annotated values match underlying samples; output replay matches same timeline; project save/reopen preserves keyframes. **Adversary:** stale run hash, invalid time mapping, skipped frame, cancelled encoder, text overlaps. No generated explanatory claims absent from verified run metrics.

### K5 — Scientific report packaging and ecosystem integration audit

**Requires:** K1–K4. Build portable report bundle with figures, movie, sources, model assumptions, data checksums, solver parameters, error tables and reproduction commands. Validate external adapters by explicit capability negotiation; optional report markdown/HTML generated without remote assets. **Acceptance:** independent reader opens complete report offline and reproduces a selected experiment; every artifact checksum matches; captions and time units agree; unsupported sibling capability clear; no undocumented dependencies. **Adversary:** zip traversal, broken link, wrong figure/run association, obsolete source version, license conflict. Evidence distinguishes interface fixture pass from actual cross-repo end-to-end pass.

### L1 — Profiling, memory layout and CPU parallel ensembles

**Requires:** H5, J3, K5. Profile actual workloads before changing kernel. Separate vectorized force improvement from ensemble parallelism; deterministic run IDs and order, process isolation, configurable worker count and BLAS thread limits. Preserve scalar baseline and bounded allocation. **Acceptance:** 32 fixed seeds produce identical per-run results within same-environment deterministic contract for serial vs parallel; no dropped failures, peak memory measured and cap enforced; benchmark end-to-end and computation-only with same physics; target ≥1.5× throughput on 4 physical cores for sufficiently independent ensemble, disclose if missed. **Adversary:** oversubscription, Windows spawn, cancellation, worker crash, changed random streams. No performance claim without observed distribution.

### L2 — Approximate tree gravity and controlled error

**Requires:** L1. Implement or reuse validated Barnes–Hut octree with bounded leaf capacity, stable construction and opening criterion; explicit softening semantics, direct near interactions and deterministic mode. Avoid self-force, handle coincident points with bounded depth. Approximate method separate from direct reference and not default for conservation-grade work. **Acceptance:** on prespecified clustered and uniform 1024-body fixtures compare forces against direct oracle, report RMS and max scaled error; target RMS ≤1% at selected opening angle, tighten angle improves aggregate error; trajectory short-time drift measured; runtime and memory scaling recorded. **Adversary:** pathological clustering, cancellation, near-zero true force, self-interaction, tree degeneration, inaccurate momentum conservation. No guaranteed O(N log N) worst-case claim; expose accuracy/performance tradeoff.

### L3 — Optional GPU acceleration

**Requires:** L2. Implement optional CUDA/CuPy direct force or batched ensemble backend only after supported hardware and dependency verification. CPU remains authoritative fallback; explicit precision, accumulation order, fast-math and host/device transfer timing. No mandatory GPU build. **Acceptance:** on actual supported device compare float64 forces and smooth trajectory against scalar CPU scaled error ≤1e-10 forces and ≤1e-7 trajectory; if float32 experimental mode, separate predeclared tolerance and label; run identical workloads, include upload/download and warmup in end-to-end report. **Adversary:** no device, out of memory, driver mismatch, nondeterministic reduction, silent precision downgrade. Hardware unavailable means UNVERIFIED, not simulated pass; do not advertise qualified GPU until executed.

### L4 — Large run formats, checkpoint/restart and reproducibility

**Requires:** L1–L3. Optional chunked HDF5 or Parquet with metadata and checksums; streaming output, bounded memory and resumable integration with complete solver state or explicitly segmented semantics. Fixed-step checkpoint stores exact step, velocities, force config and backend; adaptive restart recorded as a new segment unless true state restoration supported. **Acceptance:** fixed-step split and uninterrupted runs match same-environment deterministic state arrays; corrupted checkpoint or changed model rejected; large 256-body ×10000-sample fixture written/read in bounded chunks with measured peak memory; schema migration tested. **Adversary:** partial write, disk full, changed step/backend, missing chunk, duplicate timestamp, cancellation. No opaque pickle or silent approximate restart.

### L5 — Advanced numerical qualification and release closure

**Requires:** all G1–L4 and preserved F5. Run full matrix including optional backend capability tests, independent references, cross-mode metadata checks, convergence, perturbations, ensemble, export, package and offline tests. Maintain release support table with exact evidence and unavailable hardware/adapters. **Acceptance:** 60/60 requirement groups verified for all mandatory supported scopes; optional absent capability disclosed as UNVERIFIED/not qualified, with CPU fallback verified; no critical failure, no stale evidence, numerical thresholds unchanged; release report includes losses and residual limitations. **Adversary:** intentionally misframed SPK/TLE, wrong model units, hidden approximation, stale checkpoint, skipped matrix lane, benchmark semantics drift. Separate research capability from flight readiness; do not certify operational use. PR only; merge requires authorization.

## 10. Verification and performance protocol

### 10.1 Independent scientific oracles

Maintain a scientific fixture table with source, independent construction, allowed regime and predeclared threshold. A1–F5 minimum: analytic circular state at t=π/2 and 2π; elliptic anomaly from independent high-precision scalar root; hyperbolic anomaly and Barker time; random element round-trip with independently composed rotation matrices; barycenter analytic 1:3 binary; three equal masses rotating on equilateral triangle (radius R, angular speed sqrt(Gm/(sqrt(3)R³))); direct scalar pair-force and potential; Galilean boost; exact massless non-backreaction; independent radial contact high-accuracy reference; leap second; frame inversion; independent spherical altitude formula `sin alt=sin φ sin δ+cos φ cos δ cos H`; aligned JPL/Horizons offline vector samples; independent sky coordinate references. Generate synthetic fixtures from explicit constants in test code separate from production; source real reference fixtures with actual data, query parameters, date, data license, epoch/center/frame and checksums. No fake expected ephemeris values. For physical models use nondimensional residuals with scales from fixture initial conditions, not observed errors. Evaluate angular metrics by wrap-aware difference; test coordinate equality separately from source accuracy. Randomized tests use fixed seeds and log minimized counterexamples. Retain the full trajectory for representative failures and plot time/error diagnostics.

For fixed-step verification, use smooth eccentric cases in addition to circular orbits; estimate order using `log2(error(h)/error(h/2))`, avoid roundoff-dominated ranges, report errors separately. Conservation is a necessary diagnostic in applicable models, not sufficient for trajectory accuracy. Independent integration and analytic states catch wrong-phase trajectories that conserve energy. For adaptive error test include multiple epochs, not just closure; tolerances control estimated local error, not a universal bound. Tests comparing independent ephemerides sharing a kernel establish interface fidelity, not independent truth. A scientific audit must identify common dependency roots, e.g. Astropy and Skyfield both reading the same SPK. Role-separated reviews in a single model are not independent reviewers. Actual independent mathematical data/algorithms or separate execution provide stronger evidence.

### 10.2 Adversarial regression matrix

| Attack surface | Required test and outcome |
|---|---|
| Units/frames | km passed as m, TDB as UTC, topocentric as barycentric: typed validation failure or explicit conversion, never silent. |
| Singular geometry | e near 1, i near 0/π, h near 0, coincident body, polar sky: null + reason or correct bounded state. |
| Event ambiguity | large-step flythrough, grazing, initial overlap: terminal or unresolved status, never successful crossing. |
| Conservation | zero total energy/momentum, massless particle, boost: scaled diagnostic and physical applicability. |
| Precision | extremely large coordinates and tiny increments: bounded scaling or typed refusal. |
| Time | leap seconds, expired IERS, unsupported epoch, nonmonotone times: explicit error/quality flag. |
| Input security | duplicate JSON keys, archive bomb, object NPZ, traversal, oversized request: no unsafe load or unbounded allocation. |
| Lifecycle | cancellation, stale job, close during export, callback failure: safe teardown, no completed overwrite. |
| Portability | spaces, Unicode, missing codec, no display, Windows file lock: actionable error, previous data retained. |
| Offline | DNS/socket blocked, empty cache, missing data pack: core builtin cases work; optional missing capability clear. |
| Rendering | decimated plot mistaken for export, body radius exaggeration, invalid perspective: correct labels and data unaffected. |
| Reproducibility | altered dependency lock, data hash or frame: old evidence cannot qualify new candidate. |
| Performance | skipped checks, shorter run, fewer bodies, changed precision, warm cache-only report: comparison rejected. |

### 10.3 Benchmark contracts and targets

All targets below are planning budgets, not measured claims. Establish reference CPU (prefer 4 physical cores, 16 GB RAM, mainstream x86-64 laptop, no discrete GPU) and record actual model, clock policy, OS, Python, BLAS threads, package versions, backend, data set, warmups and run commit. Smaller machines may run all core functionality but performance targets apply to recorded reference; report results on low-power systems separately. Benchmark 2, 8, 32, 128 and 256 bodies with deterministic noncolliding configurations; 1000 Verlet steps, fixed output cadence, identical force law, precision, diagnostics and cancellation checks across comparators. For adaptive use same error acceptance and output times, report function calls and error; do not compare equal step counts across different solvers as equivalent accuracy. Include short and long horizon, eccentric high-cost case, near-contact terminated workload and massless test particles. Report warmups ≥2, repetitions ≥5, median, min/max or p95 when sample size supports, raw data and peak RSS. Separate startup, load, integration, diagnostic and export phases; include end-to-end timings. Do not select only fastest seed. Performance changes require pre/post correctness and no weakened tolerance.

| Workload | Proposed target (to measure) |
|---|---|
| CLI `doctor` after environment startup | ≤3 s median without GUI imports or downloads |
| 2-body adaptive orbit, 1024 output samples | ≤1 s compute median for standard smooth fixture |
| 8-body direct Verlet, 1000 steps, 100 outputs | ≤2 s compute median |
| 32-body direct Verlet, 1000 steps, 100 outputs | ≤8 s compute median |
| 128-body direct, 1000 steps | ≤30 s compute median; report actual, no false performance promise |
| 16 bodies, 2000 trail vertices total | ≥30 fps CPU playback median; p95 frame time ≤50 ms |
| GUI edit/cancel interaction | UI response ≤100 ms target; worker cancel acknowledgment ≤1 s on bounded reference workload |
| 1000 sample builtin ephemeris for one target | ≤5 s median, offline, report actual coverage |
| 12 s 1080p 30 fps movie | ≤90 s end-to-end CPU target including render and encoding; validate video |
| Initial common workflows | peak RSS ≤1 GB target, input/result budgets enforced irrespective of timing |

Benchmark failure does not justify deleting workloads or changing physics. Document why a target is missed, profile, repair or report open gate. F5 hard correctness and operational gates cannot be waived; performance budgets are explicitly proposed targets pending measured qualification and must be disclosed if unmet. Advanced GPU and tree claims require equivalent precision and errors; a faster inaccurate result is a different regime, not a universal speedup.

### 10.4 CI and verification commands

Use `python -m pytest tests/unit tests/scientific tests/property` for numerical lane; `python -m pytest tests/adversarial tests/integration` for boundaries; `python -m pytest tests/gui tests/export` for actual studio and media; `python -m ruff check .`; type check public boundaries with configured checker; build wheel using `python -m build`; install that wheel in fresh environment and exercise documented CLI. Pin actions to verified revisions and minimal read permissions; no secrets or paid services required. Ubuntu offscreen Qt with required system libs or Xvfb; Windows real Qt event loop and offscreen tests where supported. Final CI matrix Python 3.11/3.12 × Windows/Ubuntu; test install scripts on reference OS, actual FFmpeg/ffprobe smoke, offline runtime, schema and license inventory. No continue-on-error on required lanes. Optional GPU lane explicitly conditional and never relabel missing hardware as passed GPU qualification. Store logs, JUnit, fixture metrics, screenshots, one validated video, dependency inventory and commit SHA. Avoid giant artifacts and full CI after each minor edit: scoped local checks and path-scoped workflow during development; one full F5 candidate run, then rerun affected lanes and full final gate if fixes change candidate. CI evidence must match final exact revision.

## 11. Operations, packaging and ecosystem boundary

### 11.1 Installation scripts (implementation requirements)

Windows root commands: `powershell -ExecutionPolicy Bypass -File .\install.ps1` then `.\aether.ps1 doctor --json`, `.\aether.ps1 studio`, `.\aether.ps1 experiment circular-orbit --out runs/demo`. Ubuntu: `bash install.sh` then `./aether.sh doctor --json`, `./aether.sh studio`, `./aether.sh experiment circular-orbit --out runs/demo`. Scripts locate repository root relative to script location, check Python version, create `.venv`, install compatible pinned dependencies with hash-verified lock where feasible, install package, run doctor and report missing codec/system prerequisites without pretending to have installed them. Do not globally modify PATH, install drivers, require admin, or auto-download arbitrary executables. `--core-only` supports headless workflows and explicitly omits GUI; default installs required desktop components. Support `--offline --wheelhouse <path>` or documented PowerShell equivalents using `pip --no-index --find-links`; reject incomplete wheelhouse, no fallback to online. Generate wheelhouse per OS/Python using pinned locks; archive manifest hashes. FFmpeg installation instructions must point to official packages/build sources, verify actual binary availability and codec support; avoid bundling a GPL/nonfree build without license review. On Ubuntu document required Qt system libs and supported display backends. Launchers activate correct interpreter by explicit path and forward arguments without shell concatenation. Exit nonzero on actual setup failure. Idempotent rerun, no deletion of project data. Package source wheel and installation documentation; standalone frozen exe is not an initial requirement. Offline runtime means after installation and local data import, not that dependency acquisition is free of network.

### 11.2 Integration interface details

| Engine | Boundary | Required data and rejection conditions |
|---|---|---|
| AetherPhysics | initial condition or trajectory exchange | SI r/v/mass/radius, epoch and inertial frame, active force law, contact semantics; reject incompatible model or unknown units. |
| AetherGrid | independent parameter sweep jobs | parameter paths, units, value grid, deterministic seed derivation, budget, row status and run hash; do not collapse failed rows. |
| AetherMathStudio | formulas, curves and numeric arrays | named symbols, dimensions, domain restrictions, reference equation and sampled values; no executable code import. |
| AetherScholar | reproducible scientific report | project and result hashes, references, model assumptions, tables, figure/video paths and run commands; distinguish measured vs expected. |
| AetherAtlas | optional coordinate mapping after G | geodetic lat/lon, datum, UTC validity, projection and geographic uncertainty; no direct ICRS coordinate overlay on Earth map. |
| AetherSignal | time-series spectral diagnostics after H | sample rate or explicit irregular grid, units, signal definition and interpolation policy; no FFT on irregular data without explicit preprocessing. |
| AetherOptics | apparent scene/observation geometry after I | observer and target vectors, epoch, angular scale, source and illumination assumptions; no implied photometric accuracy. |
| AetherControl | offline simulated state after K | time-tagged SI state and frame, event sides, no live control authority. |

Each integration uses local versioned artifacts, JSON capability negotiation, optional installed adapter and deterministic errors. Keep sibling apps independently installable. Do not require sibling repo existence for core feature completion. Test exchange with independent schema readers and record live integration status separately. Do not modify sibling repos without explicit scope. AetherGrid's own parallelism is not assumed to be available; implement standalone serial sweep path.

## 12. Execution plan, evidence and risk management

Suggested two-day sprint allocation (ambitious, not a guarantee): A initial 3 hours; B 5 hours; C 5 hours; D 4 hours; E 8 hours; F 6 hours plus repair/CI time. Parallelize only disjoint file ownership, e.g. independent test fixtures and core modules with locked interface. Preserve core-code-first: scientific SDK working before UI, data schema before adapters, actual exports before visual embellishment. If time exhausted, report exact open IDs and next checkpoint; no placeholder or claimed v1.0. G–L remain later waves, with release gates after each campaign and final L5. No broad refactors of working prior code without evidence.

Maintain `evidence/requirements.json` atomic requirement records; `evidence/decisions/ADR-*` assumption and invalidation records; `evidence/gates/<sha>/` test logs and metrics; `evidence/failures/` minimized reproducer, root cause, affected requirements, earliest invalidated phase, repair and dependent reverify; `evidence/checkpoints/<campaign>.json` with branch/head, parent, predecessor, completed/open IDs, evidence pointers, pending operations, next deterministic action and blockers. On resume inspect actual branch/HEAD and CI, compare ancestry, reject stale evidence; reconcile unknown push or PR outcome by remote lookup before retry. Do not re-read entire previous transcript if checkpoint and source are sufficient. Three same-cause failed repair attempts without changed premise triggers BLOCKED and alternate path, not repetitive actions. Preserve failed benchmark observations and test cases. Keep hard requirements and performance/readiness claims distinct.

Material assumptions: A-01 (high) Windows/Ubuntu wheel availability and legal dependency configuration must be verified; A-02 (medium) CPU Qt painter sufficient for initial 3D scientific view, validate frame performance; A-03 (high) ephemeris accuracy limited by builtin/data coverage, compare real reference; A-04 (medium) two-day goal feasible only with disciplined scope and library reuse, do not claim schedule certainty; A-05 (high) contact crossing detection not mathematically exhaustive, flag unresolved; A-06 (medium) sibling exchange schemas proposed, actual contracts may differ, reconcile without silent semantic drift; A-07 (high) target repository unknown, inspect before implementation. Risk mitigations encoded by campaign gates. Authentication, cloud deployment, distributed services, payments, Kubernetes and production telemetry are not applicable to this standalone desktop; local untrusted data and subprocess security remain applicable. No formal certification or SOTA claims authorized by this specification.

## 13. Complete repository agent instructions

Copy the following fenced text into `AGENTS.md` in the actual repository, reconciling any existing owner instructions without silently deleting them. These instructions describe engineering behavior and do not supersede user authority.

```markdown
# AetherCosmos engineering instructions

## Mission and authority
Build an offline CPU-capable scientific celestial mechanics studio, not a flight-critical tool. The Master Implementation Handoff is the product specification. Inspect actual repo, branch, CI, existing instructions, licenses and dependencies before changes. Current user authority governs external actions. Never merge, release, deploy, publish, delete user data or alter other repos without authorization. Preserve unrelated edits and working implementations. No secrets, paid APIs, cloud dependency, mandatory GPU or Blender.

## Work order
Core code first: A foundations, B two-body mechanics, C N-body, D astronomy, E studio, F integration. G–L only when explicitly commissioned. Each campaign contains five individually gated subcampaigns. Maintain causal checkpoint, requirement and failure ledgers under evidence/. Start with the smallest end-to-end scientific slice. Use established libraries where appropriate; no invented replacements for mature adaptive solvers or coordinate systems. Do not introduce new stack without ADR and compatibility evidence.

## Scientific invariants
SI float64 state, explicit frame/origin/epoch/time scale, stable IDs, finite arrays, no hidden unit conversions. Dynamics, ephemeris and observation are distinct; importing an ephemeris state creates a new simulated model. UTC is not uniform elapsed time. Disable automatic IERS/ephemeris downloads. Preserve source, coverage, validity and correction semantics. Massless particles do not backreact. No hidden softening; singularities and terminal contacts explicit. Fixed-step Verlet only for compatible position-only forces and aligned time grid. Adaptive local tolerance not global guarantee. No undefined orbital angle silently set to zero. Do not extrapolate without an explicit valid model. Keep scientific arrays independent of rendering and UI decimation. Use independently derived or published oracles, not production implementation as expected value.

## Code and public interfaces
Python 3.11/3.12, src-layout, NumPy/SciPy/Astropy, optional Qt imports only in studio. Follow existing formatting and typed public interfaces. Validated versioned project and run schemas, safe non-pickle storage, bounded input/archives/resources, atomic writes and typed failures. SDK and CLI share production core. Immutable run snapshots, explicit status, job cancellation and stale-result rejection. Qt calls on main thread. No shell injection in export; validate FFmpeg/ffprobe output. Preserve all data provenance and license notices. No placeholder functions, mock successful solver, fake charts, fabricated tests or inactive buttons advertised as complete.

## Verification
Every COS-Xn child requirement links implementation files, tests, current candidate SHA and observed results. Scoped checks in development, complete cross-platform matrix at F5 and L5. Use analytic orbit and conservation checks, independent references, convergence and adversarial tests. Test invalid frames, singularities, leap seconds, expired data, missing dependencies, contact ambiguity, archive security, cancellation and reproducibility. Never weaken or remove gates merely to pass. If a scientific contract fails, retain reproducer, diagnose earliest invalid phase, repair and reverify dependents. Record VERIFIED/PARTIAL/UNVERIFIED/FAILED/N/A truthfully; N/A requires documented applicability. Workflow existence is not CI success. Performance targets are unmeasured until benchmarked; report exact workload, hardware, precision, errors and raw timing. No SOTA or production claims without evidence.

## Operational commands
Windows: powershell -ExecutionPolicy Bypass -File .\install.ps1 ; .\aether.ps1 doctor --json ; .\aether.ps1 studio
Ubuntu: bash install.sh ; ./aether.sh doctor --json ; ./aether.sh studio
Verify with python -m pytest (scoped test paths while developing), python -m ruff check ., configured type checker and python -m build. Final clean install and CLI/GUI/video test on both OS. Keep offline wheelhouse path and exact supported dependency versions. Commands are required deliverables, not assertions that currently exist.

## Handoff
At each campaign close record branch/head/parent, exact passed/open IDs, evidence paths, known failures, decisions, changed files, next action, pending PR/CI operations and their observed status. On resume validate actual HEAD, ancestry and supersession. Do not resurrect old state or assume failed/unknown external operations succeeded. Provide compact summary, PR link if actually created, and remaining gates. No merge without user approval.
```

Copy the following into `CLAUDE.md` (complete complementary instructions, not a conflicting second spec):

```markdown
# Claude / successor coding session — AetherCosmos

Read AGENTS.md and the Master Implementation Handoff. Respect the owner’s current scope and core-code-first workflow. Start from the actual current repository HEAD and the newest valid checkpoint; verify branch, parent, status, CI and pending PRs. Do not reread unrelated old conversations, replay finished campaigns, rewrite functioning modules or run the full expensive CI matrix on every minor change. Inspect only the files needed for the next scoped gate plus affected contracts. Continue forward in dependency order.

Active release boundary: A1–F5 unless the owner explicitly requests G–L. Every active subcampaign requires real production implementation, positive/negative tests, independent numerical or scientific oracle, evidence and docs. No placeholders, fake outputs, invented benchmark values or weakened tests. Reuse NumPy, SciPy and Astropy; assess optional dependencies for license and platform support. Preserve frame/origin/time-scale semantics, SI and float64, massless nonbackreaction, bounded solver/event behavior, immutable data and offline operation. Never mix ephemeris and simulated trajectory claims. Never enable automatic downloads or assume stale astronomy data valid. Do not claim collision detection is exhaustive or numerical local tolerances guarantee global accuracy.

Use the SDK/CLI kernel before GUI. No solver duplication in widgets. GUI updates on main thread; bounded workers and stale-job rejection. Validate project schema, path safety, finite values, budget, checksums and subprocess arguments. Scientific exports must contain actual samples, and SVG/PNG/MP4 output must be independently opened/decoded and linked to run metadata. Windows and Ubuntu documented commands must run naturally. CPU renderer is mandatory; GPU is optional and separately qualified. No Blender/cloud/paid APIs.

Run targeted pytest and static checks after each relevant patch; reserve full Windows/Ubuntu matrix for release closure. If checks fail, reproduce, diagnose, fix earliest invalid assumption, rerun dependent checks and independent oracle. Preserve failures and negative results. Record observed logs tied to current SHA; missing environment/CI is UNVERIFIED, not green. Do not fake independence by changing labels on the same implementation or kernel. Report measured performance only with equivalent semantics and recorded hardware. No claim of real-world operational navigation or flight readiness.

Update evidence checkpoint after each subcampaign and campaign. Record exact next action, open IDs, assumptions, branch ancestry, CI/PR status, and blockers. Continue autonomously within the approved campaign, but do not merge or alter other repositories unless explicitly authorized. If resource limit prevents completion, leave a truthful restart-safe checkpoint, not a premature release claim.
```

## 14. Copy-ready execution prompts

### 14.1 Initial implementation session

```text
Execute the attached AetherCosmos Master Implementation Handoff end to end.

Activate Trillion Protocol.
Use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and any other relevant available skills.

Target repository: https://github.com/SaridakisStamatisChristos/AetherCosmos

Inspect the actual repository, branch, CI, existing code and instructions. Read the attached specification in full. Implement Campaigns A–F, all 30 subcampaigns A1–F5, in their specified dependency order. Follow core-code-first development.

Build a genuinely functional local-first, offline, CPU-capable celestial mechanics and astronomical visualization studio for Windows and Ubuntu: Cartesian two-body and N-body dynamics, Kepler conics, adaptive and symplectic solvers, barycentric diagnostics, contact events, orbital experiments, offline astronomical ephemerides, reference frames and observing-site sky views, interactive CPU 3D visualization, synchronized plots, CLI and Python SDK, scientific data and SVG/PNG/MP4 exports.

Preserve mathematical contracts, units, time scales, frame/origin semantics, numerical accuracy, deterministic execution, scientific reproducibility and data provenance. Distinguish simulated trajectories from ephemerides and apparent observations. Reuse established libraries with license review. No placeholders, fabricated benchmarks, weakened verification gates, paid APIs, mandatory cloud, mandatory GPU or Blender.

Make autonomous engineering decisions. Use scoped verification during development and reserve the complete CI matrix for F5. Independently validate scientific fixtures, adversarial tests, actual installation and exports. Keep evidence and restart-safe checkpoints. Prepare the implementation branch and PR; do not merge until authorized. Deliver v1.0 only when all hard gates actually pass. Preserve G–L for subsequent expansion.
```

### 14.2 Subsequent advanced expansion session

```text
Continue AetherCosmos using the attached Master Implementation Handoff. Activate Trillion Protocol and use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and relevant specialists.

Target: https://github.com/SaridakisStamatisChristos/AetherCosmos

Inspect actual main/implementation branch, CI, current HEAD, latest causal checkpoint and A–F evidence. Do not assume green means all specification gates are closed. Reconcile any remaining initial-release hard gates first. Preserve existing behavior and do not repeat already verified work unless invalidated by changes.

Implement Campaigns G–L, all 30 subcampaigns G1–L5, in dependency order: universal-variable propagation; local SPK/SPICE, SGP4 and provider provenance; long-horizon and restricted three-body dynamics; resonance and toy ensembles; perturbations and event-rich experiments; synthetic inference/uncertainty and educational transfer studies; Aether exchange, scientific visualizations and movies; CPU scaling, approximate gravity, optional GPU and checkpointing.

Preserve initial contracts and regression corpus. No claims of operational flight readiness. No forced GPU/cloud, no unlicensed dependencies or data, no hidden approximations, no placeholders or fake evidence. Run scoped tests during implementation, independent scientific checks at campaign boundaries and final full CI at L5. Keep exact evidence, failures, measured benchmark results and optional hardware qualification status. Prepare branch/PR without unauthorized merge. Report only genuinely verified capabilities and remaining blockers.
```

## 15. Specification audit and release boundary

This handoff specifies all sixty campaign groups and their dependencies, deliverables, measurable gates and adversarial checks. The present artifact is not code, CI or external peer review. The chosen default stack is Python/NumPy/SciPy/Astropy/Qt with CPU painter projection; optional advanced libraries require actual release-specific license, platform and scientific evaluation. An ambitious two-day initial sprint does not imply a guarantee. Scientific thresholds are prospective and must be tested. The user requested the next project only, so no AetherQuantum or AetherFluid implementation or specification has been performed here. OmO runtime bridge was not exposed; native planning fallback and role-separated reasoning were used, not real independent workers. R7 design/contract/evidence requirements govern the later implementation, not a claim that the full repository synthesis lifecycle executed now. Final implementation authority remains with the successor session and owner.

### 15.1 Observed preparation checks

Structural audit executed on this document: exactly 60 ordered unique A1–L5 headings, each containing dependency, acceptance and adversarial clauses; required instruction/prompt sections and balanced fenced blocks confirmed. A small standalone NumPy velocity-Verlet circular reference calculation (20 periods, 1024 steps per period, dimensionless μ=1) gave maximum scaled energy residual 1.18e-10, maximum angular momentum residual 7.22e-15; observed one-period position convergence orders 1.9990, 1.9998. An independent SciPy DOP853 circular test with rtol 1e-10 and atol 1e-12 yielded final combined state error 3.52e-10. These sanity checks passed the selected prospective B3/B4 fixture thresholds; they do not establish correctness of any future repository, other cases, GUI, cross-platform execution or CI.
