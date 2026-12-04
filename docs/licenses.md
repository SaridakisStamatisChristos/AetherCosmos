# Dependency admission and licensing — review pending

No project license grant has been selected. Preserve the owner's decision; no third-party source code was copied. The package uses independently implemented standard equations and imports established libraries.

- NumPy, SciPy, Astropy, PyERFA: inspect exact pinned wheels and bundled native licenses.
- Astropy IERS data: pinned local distribution; source and coverage recorded, data-specific terms still require review.
- Qt/PySide6: upstream LGPL/GPL/commercial choices; dynamic Python dependency, no redistributed Qt bundle in this candidate. Confirm actual notices and distribution obligations.
- Matplotlib, PyQtGraph and Pillow: inspect exact wheel metadata, transitive notices and bundled fonts.
- FFmpeg: user/CI-installed external executable; no redistribution. Codec and build configuration are environment-specific.

Run scripts/license_inventory.py after install to capture the actual distribution metadata and notice-file hashes. This inventory is not a legal compatibility determination. A full redistribution/license audit remains a hard gate. No license grant is inferred from public repository visibility.
