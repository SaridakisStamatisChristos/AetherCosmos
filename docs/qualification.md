# Release-candidate qualification evidence

The last fully executed **development build** was `f7687a793c0ac265057f6eebd70e0cbf13290167` (0.1.0.dev0). The release-candidate packaging commit is requalified separately. Do not equate historical evidence with the new revision.

- [Complete qualification matrix](https://github.com/SaridakisStamatisChristos/AetherCosmos/actions/runs/47362255321) — four OS/Python jobs and one measured workload job passed.
- [Scoped core](https://github.com/SaridakisStamatisChristos/AetherCosmos/actions/runs/47362255311) — 93 tests passed.
- [Independent NASA/JPL acquisition](https://github.com/SaridakisStamatisChristos/AetherCosmos/actions/runs/47359489703) — four reference comparisons passed.
- [Machine-readable observed metrics, raw frame timings, artifact IDs and benchmark repetitions](../evidence/releases/f7687a7-qualification.json).

| Host | Python | Tests | Viewport median FPS | p95 ms | Media qualification s |
|---|---|---:|---:|---:|---:|
| Windows Server 2022 | 3.12 | 93/93 | 39.20 | 26.42 | 12.42 |
| Ubuntu 24.04 | 3.12 | 93/93 | 44.59 | 22.81 | 15.93 |
| Ubuntu 24.04 | 3.11 | 93/93 | 51.39 | 20.04 | 13.73 |
| Windows Server 2022 | 3.11 | 93/93 | 23.60 | 43.78 | 18.69 |

Every OS/Python job tested native offline installation, strict legacy stdout handling, scientific correctness, Ruff, public-boundary mypy, fresh built-wheel installation in Unicode/space paths, actual 1080p H.264 (360 decoded frames, 12 s at 30 fps), independent first/middle/last marker checks, headless studio workflows at 100% and 150% scaling, and inventory generation. Four pinned Horizons comparisons were repeated offline per lane. Per-job logs and downloadable artifacts are linked in the matrix; GitHub retention may expire them.

**Performance miss:** Windows 3.11 median 23.60 FPS versus the proposed 30 FPS; p95 43.78 ms versus 50 ms. Hosted runner measurements are not reference-laptop certification. Other three lanes met both viewport targets. Benchmarks used five measured repetitions after two warmups, single-thread environment and 1,000 Verlet steps with 101 requested output samples. Peak process RSS 92.42 MiB.

| Bodies | Median seconds |
|---:|---:|
| 2 | 0.0685 |
| 8 | 0.1815 |
| 32 | 0.6421 |
| 128 | 3.2712 |
| 256 | 8.5406 |

Reference fixture errors: Mars 7.10487195515e-5 AU, Jupiter 1.19703072930e-4 AU (limit 0.01 AU); Sun 9.87022895007e-5°, Moon 2.48830714363e-4° (limit 1°). These are aligned fixture-specific errors, not global accuracy guarantees.

**Visual review:** actual Ubuntu 3.12 screenshots (artifact 15856355755) for binary, inclined orbit, convergence and solar horizon at 1x/1.5x were inspected. Primary run, timeline and viewport controls appear visible. The inspector remains text-dense; sky screenshots initially show the default speed plot as unavailable. Subsequent Windows 3.11 visual review (artifact 15855152119) found missing-font squares in the offscreen screenshots. The RC packaging branch corrects Qt font registration and adds glyph raster checks; see [failure record](../evidence/failures/windows-offscreen-font.md). Requalification is necessary. The real decoded-frame coordinate checks passed.

**Disposition:** release candidate only. No full independent certification, exhaustive atomic 30/30 sign-off, reference desktop timing or binary redistribution legal clearance is claimed. Preserve the remaining gaps in [requirements](../evidence/requirements.json) and [limitations](limitations.md).
