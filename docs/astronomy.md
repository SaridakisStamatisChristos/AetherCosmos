# Offline astronomy

The builtin adapter uses Astropy's documented barycentric position/velocity and observer-dependent apparent GCRS APIs, with no network. Sources:
- https://docs.astropy.org/en/stable/api/astropy.coordinates.get_body_barycentric_posvel.html
- https://docs.astropy.org/en/stable/api/astropy.coordinates.get_body.html
- https://docs.astropy.org/en/stable/utils/iers.html

A deliberately restricted 1900–2099 builtin regime does not establish accuracy. Observing-site calculations use the bundled final IERS-B table, reject epochs outside its interpolation domain, and record its SHA-256/version. No IERS extrapolation or automatic download is permitted. The clock uses two-part TDB time with explicit SI elapsed coordinate seconds. Observation GCRS Cartesian positions are apparent, not dynamics states; the angular diagnostic rows contain RA/Dec, AltAz and an explicit undefined-azimuth reason. Zero pressure: no atmospheric refraction. Local table interpolation is linear and confined to sample coverage.

Independent JPL Horizons and aligned sky reference fixtures are still required. No operational or navigation accuracy is claimed.

Developer-only reference acquisition: `python scripts/horizons_reference.py qualification/horizons --acquire` contacts the public JPL service, retains raw replies and computes the fixed 0.01 AU / 1 degree residual gates. Re-run without `--acquire` on retained raw replies to compare offline. This is intentionally separate from default runtime and offline tests. Do not claim a pinned reference until raw response provenance and hashes have been independently inspected and committed.

The fixed reference acquisition on 2026-12-04 succeeded (run 47359489703, job 145132867659, artifact 15851314985). `tests/fixtures/horizons-2025-01-01.json` pins the normalized independent numerical values, query and raw-response hashes. Raw archive bytes were downloaded and all four hashes matched the logs. The original acquisition job is now manual-only; the pinned comparisons run offline on every CI matrix lane. This qualifies the stated fixture tolerances, not accuracy at all epochs. Raw replies remain in the acquisition artifact; archive longevity depends on GitHub retention.
