# Offline astronomy

The builtin adapter uses Astropy's documented barycentric position/velocity and observer-dependent apparent GCRS APIs, with no network. Sources:
- https://docs.astropy.org/en/stable/api/astropy.coordinates.get_body_barycentric_posvel.html
- https://docs.astropy.org/en/stable/api/astropy.coordinates.get_body.html
- https://docs.astropy.org/en/stable/utils/iers.html

A deliberately restricted 1900–2099 builtin regime does not establish accuracy. Observing-site calculations use the bundled final IERS-B table, reject epochs outside its interpolation domain, and record its SHA-256/version. No IERS extrapolation or automatic download is permitted. The clock uses two-part TDB time with explicit SI elapsed coordinate seconds. Observation GCRS Cartesian positions are apparent, not dynamics states; the angular diagnostic rows contain RA/Dec, AltAz and an explicit undefined-azimuth reason. Zero pressure: no atmospheric refraction. Local table interpolation is linear and confined to sample coverage.

Independent JPL Horizons and aligned sky reference fixtures are still required. No operational or navigation accuracy is claimed.
