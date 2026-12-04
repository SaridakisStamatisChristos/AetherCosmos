# Native studio development candidate

Open an experiment from the tree or a validated JSON project. The Body tab edits Cartesian SI state; Experiment accepts typed preset parameters; JSON provides the full project. Run uses one background worker with explicit cancellation, revision gating and main-thread UI updates. A new run cancels and queues behind an active run. Historical runs are retained in memory; save a verified bundle for durable storage.

Drag left to rotate, right/Shift-drag to pan, wheel to zoom, reset to fit. Select a body by clicking a marker. Toggle projection, reference, vector arrows and physical radii; enhanced markers are explicitly labeled. The scene uses numerical 3D projection on QPainter, not OpenGL. The timeline selects actual sample indices and does not change scientific data. Sky mode draws actual observer-dependent AltAz data. Plot choices share the active result. Playback is sample-index playback, not realtime integration.

Remaining qualification includes visual/DPI review, stale/cancel stress, 20-cycle shutdown, quantitative frame latency, guided comparison across edited projects and full plot coverage. No visual or performance qualification claim.

Closure additions: File menu opens verified run bundles, exports the selected scientific figure and starts a cancellable MP4 job; parameter sweep accepts a JSON map of arrays and saves all outcome rows. Sweep error plot uses row indices and gaps for unavailable values. Additional plots include Cartesian X, total energy, angular momentum norm, apoapsis (undefined as gaps), RA and azimuth (wrap breaks). Reset experiment restores its default parameters. Actual screenshots still require visual inspection.
