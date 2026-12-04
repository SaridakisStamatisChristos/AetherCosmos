# Dependency admission and licensing — review pending

No project license grant has been selected. Preserve the owner's decision; no third-party source code was copied. The package uses independently implemented standard equations and imports established libraries.

- NumPy, SciPy, Astropy, PyERFA: inspect exact pinned wheels and bundled native licenses.
- Astropy IERS data: pinned local distribution; source and coverage recorded, data-specific terms still require review.
- Qt/PySide6: upstream LGPL/GPL/commercial choices; dynamic Python dependency, no redistributed Qt bundle in this candidate. Confirm actual notices and distribution obligations.
- Matplotlib, PyQtGraph and Pillow: inspect exact wheel metadata, transitive notices and bundled fonts.
- FFmpeg: user/CI-installed external executable; no redistribution. Codec and build configuration are environment-specific.

Run scripts/license_inventory.py after install to capture the actual distribution metadata and notice-file hashes. This inventory is not a legal compatibility determination. A full redistribution/license audit remains a hard gate. No license grant is inferred from public repository visibility.

Observed Ubuntu 3.11 baseline inventory (artifact 15852058604, run 47357285848): NumPy/SciPy BSD family with native component notices, Astropy and astropy-iers-data BSD-3-Clause, PyERFA BSD-3-Clause, PyQtGraph MIT, Matplotlib project license and font notices, Pillow MIT-CMU, Qt/PySide6/Shiboken metadata LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only. The Python Qt distributions reported no files matching LICENSE/COPYING/NOTICE in their installed RECORD; do not interpret this as absence of LGPL obligations. User-installed dependencies and external FFmpeg are not redistributed. The Horizons reference is a small extracted numerical fixture from NASA/JPL Horizons API, with query attribution and raw SHA-256; no external executable or full ephemeris kernel included. Full license review remains open until actual Qt/native/data notices and owner distribution decision are resolved.
