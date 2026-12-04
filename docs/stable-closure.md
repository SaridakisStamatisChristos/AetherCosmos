# RC-to-stable campaign

Baseline 3d98360fbb3f99c4031d660e28f99d74ec0d5190; original specification Git blob 4e49f0fb1b1ed5137f2bd49da3b3cbc82ffaed62. All A–F acceptance and adversarial paragraphs are retained verbatim in [the atomic ledger](../evidence/stable/contracts.json). G–L remain future.

| Batch | Scope | Deliverable |
|---|---|---|
| RC1 | Contract and gap audit | Atomic ledger, assumptions and evidence mapping |
| RC2 | Numerical correctness | Independent numerical oracles, contact and sweep regression |
| RC3 | Storage and recovery | Cancellation, archive integrity, atomic exchange, malformed input |
| RC4 | Native GUI | Plot mode defaults, linked inspection, actual workflow tests |
| RC5 | Viewport / performance | Cache immutable scene geometry, vector work only when visible, same-work tests |
| RC6 | Assurance | Exact revision gate, portable evidence report and reference-machine instructions |

A green test file is not automatic proof of every acceptance atom. Each atom requires specific observed evidence and an independent review. Historical RC evidence remains retained. Stable promotion requires complete F5 sign-off; do not relabel missing hardware or human review as PASS. Source package MIT notices remain; no redistribution of bundled third-party binaries.

## Reference-machine qualification (actual local desktop)

From a clean checkout with matching Python and native prerequisites, install using the documented Windows or Ubuntu launcher. Activate .venv and install the pinned dev requirements. Run `python -m pytest -q` with FFmpeg on PATH, then run `python -m scripts.qualify_ui` twice, setting QT_SCALE_FACTOR=1 and 1.5. Use the actual interactive desktop with no QT_QPA_PLATFORM override; record physical CPU model, physical cores, RAM, OS, power policy, display scale and refresh rate. Inspect all four workflows, labels and controls and record timing and any misses. Run `python -m benchmarks.run --bodies 2 8 32 128 256 --warmups 2 --repetitions 5` and `python -m benchmarks.scene` on identical inputs. This is separate from hosted CI; no reference desktop result is fabricated. For offline qualification, use the matching wheelhouse and the socket-denial smoke script.

## Release gate

CI now produces a revision-bound stable-evidence.json per platform, including actual JUnit test identities, artifact SHA-256 values, decoded-frame evidence, version and viewport timing. The script rejects stale revisions, changed master specification, absent media or test skips/failures. An exact checkout SHA may be the PR synthetic merge commit; head SHA is recorded separately.

Independent reviewers must populate the 139 acceptance atoms with concrete evidence, observation and reviewer. Use `python scripts/stable_qualification.py --signoff reviewed-signoff.json --artifact-root path/to/reviewed-evidence` to validate coverage and provenance structure. This is **not** an automated truth oracle; reviewers must inspect the real evidence, including reference desktop measurements. Only then change the version to 1.0.0, requalify the new revision and request owner-authorized regular merge. Do not mark groups VERIFIED based only on CI success.

### Measurement correction

The old stride-based trail sampler could select roughly half of the 2,000 requested vertices at 126 samples/16 bodies. Stable qualification now uses bounded evenly spaced actual indices and asserts 1,984–2,000 visible trajectory vertices before timing. Raw paint/grab times and full slider/inspector update times are reported separately. Historical viewport FPS values are not a fair before/after comparison to this corrected workload. Cached vs uncached pure scene benchmarks do the same new work. No unmeasured speedup claim.

For a real desktop, the one-command runner is `python -m scripts.qualify_reference --out qualification/reference-PC --cpu "CPU model" --physical-cores 4 --ram-gib 16 --power-policy "record actual policy" --display "resolution / Hz / scale"`. Supply actual values, not the example defaults. It runs tests, native Qt workflows at both scales, direct and adaptive workload benchmarks and offline smoke; it refuses hosted CI and non-native Qt platforms. All artifact bytes are hashed. Final signoff requires actual artifact paths and hashes; it cannot substitute a named placeholder for evidence. Operator declarations are not automatic hardware attestation.

Adaptive contact scan now distinguishes root times from unresolved intervals in the actual event records. Pure angular plotting logic has independent wrap/null tests; perspective physical-radius markers use the projected depth factor. The final matrix also runs every documented CLI workflow through actual subprocesses with Unicode/space paths. The 17-point segment scan remains conservative, not a proof of absence of grazing events.

## Observed closure qualification — December 4, 2026

PR head `8def89b169492ed83ce37b6a57ba1bdd37991ac0`; tested synthetic checkout `1d19a2a272cfe51490dafc2fd4cc9d8880344686`. [F5 matrix](https://github.com/SaridakisStamatisChristos/AetherCosmos/actions/runs/47371952356) and [scoped suite](https://github.com/SaridakisStamatisChristos/AetherCosmos/actions/runs/47371952428) completed successfully, six jobs total. Each of five scientific test jobs passed 140 tests. [Machine-readable evidence](../evidence/releases/8def89b-qualification.json) retains raw timings, repetitions and artifact digest identifiers from GitHub logs/API.

| Hosted lane | Tests | Median paint FPS | Paint p95 ms | Full update p95 ms |
|---|---:|---:|---:|---:|
| windows-2022, 3.12 | 140/140 | 33.02 | 31.31 | 32.63 |
| ubuntu-24.04, 3.11 | 140/140 | 30.14 | 33.85 | 35.23 |
| windows-2022, 3.11 | 140/140 | 33.02 | 32.45 | 33.70 |
| ubuntu-24.04, 3.12 | 140/140 | 46.23 | 24.00 | 24.99 |

All hosted lanes met 30 FPS / 50 ms paint targets with 1,984–2,000 actual trail vertices. Equal-work pure scene computation: 0.862 ms uncached vs 0.492 ms cached (1.75× speedup). Historical viewport timing used a different trail workload. No whole-GUI speedup claim.

| Bodies | Median seconds (1,000 steps) |
|---:|---:|
| 2 | 0.073 |
| 8 | 0.187 |
| 32 | 0.648 |
| 128 | 3.303 |
| 256 | 8.767 |

Peak RSS 93.2 MiB. Additional workloads: doctor: 0.184 s; adaptive-circular-1024: 1.226 s (target missed: 1 s); eccentric-0.6: 1.219 s; builtin-ephemeris-1000: 0.086 s; massless-long-horizon: 4.166 s; radial-contact: 0.023 s. The 1,024-sample circular adaptive run missed the proposed 1 s target. Physical desktop qualification, independent atomic acceptance and final manual visual review remain open. Owner authorized merging CI-qualified changes; version remains 1.0.0rc1, no stable tag or publication. All G–L remain future.
