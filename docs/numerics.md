# Numerical methods and reproducibility

SI float64 state, canonical ID ordering, direct paired gravitational accelerations, no softening. DOP853 uses separate position and velocity tolerances, fixed output sampling and terminal contact candidates; velocity Verlet uses an integer grid and signed internal steps for the reversible map. Contact broad phase vectorizes closest-point-on-chord tests for fixed steps but does not establish exact continuous-event absence for adaptive grazing. No post-contact continuation. Massive-system invariants exclude zero-mass tracers; for a single source, tracer specific energy and angular momentum are reported separately.

Two-body teaching metrics use actual relative initial state, analytic angular momentum area law, sampled polygon area and elliptic analytic endpoint; osculating elements for N-body are explicitly not an exact trajectory. No bitwise cross-OS identity claim. Independent reference cases, pinned Horizons values, scalar force oracles and observed CI reports establish bounded fixture accuracy only.

Benchmarks: `python -m benchmarks.run --bodies 2 8 32 128 256 --warmups 2 --repetitions 5`. The lane records raw per-run elapsed time, sample/step count, status, energy residual and process peak RSS on Linux, CPU/OS/Python/BLAS and commit. Hosted runners are not the handoff's reference desktop. Timing misses are not hidden.
