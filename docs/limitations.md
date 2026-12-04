# Scientific limitations and release gates

Newtonian point masses only; no relativistic dynamics, tides, atmosphere, oblateness or contact response. Verlet is fixed-step, order two and may flag unresolved contact. Adaptive DOP853 is not symplectic; local tolerance is not a universal global error bound. The accepted-segment contact search cannot prove the absence of all grazing/multiple crossings. Initial contact is rejected. Builtin ephemerides are approximate and distinct from simulations; local sky is apparent GCRS/AltAz, with no refraction and final IERS-B coverage required. No operational navigation or flight-control use.

The candidate is not v1.0 qualified. Independent aligned JPL and sky fixtures, full numerical/conservation/adversarial coverage, platform lock/notice review, measured playback and benchmark targets, full DPI/visual review and actual 1080p movie lanes remain release acceptance requirements. See the unmodified master A–L handoff and evidence ledger.
