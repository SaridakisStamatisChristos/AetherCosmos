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
