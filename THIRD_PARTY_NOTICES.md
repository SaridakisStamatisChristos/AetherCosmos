# Third-party notices and data attribution

AetherCosmos source code is offered under MIT. This grant does not change the terms of independent dependencies, native libraries, fonts or external data. The source distribution does not bundle third-party wheels, Qt binaries, FFmpeg or JPL kernels. Local installation acquires dependencies separately; retain all notices supplied with those packages. Do not redistribute an assembled offline wheelhouse or frozen executable without a separate native-library, font, data and codec audit.

The following inventory reflects the pinned runtime and the observed Ubuntu 3.12 qualification environment, artifact 15856355755, [workflow 47362255321](https://github.com/SaridakisStamatisChristos/AetherCosmos/actions/runs/47362255321). Actual license texts and any additional bundled component terms in the installed distributions govern.

| Component | Version | Observed license / upstream |
|---|---|---|
| NumPy | 1.26.4 | BSD family; [license](https://github.com/numpy/numpy/blob/v1.26.4/LICENSE.txt), native components have additional notices |
| SciPy | 1.13.1 | BSD family; [license](https://github.com/scipy/scipy/blob/v1.13.1/LICENSE.txt), native components have additional notices |
| Astropy | 6.1.7 | BSD-3-Clause; [license](https://github.com/astropy/astropy/blob/v6.1.7/LICENSE.rst) |
| astropy-iers-data | 0.2026.9.21.0.56.25 | BSD-3-Clause package; [upstream](https://github.com/astropy/astropy-iers-data); observe IERS data-specific terms |
| PyERFA | 2.0.1.5 | BSD-3-Clause; [upstream](https://github.com/liberfa/pyerfa) |
| jsonschema / jsonschema-specifications | 4.23.0 / 2025.9.1 | MIT; [upstream](https://github.com/python-jsonschema/jsonschema) |
| attrs / referencing / rpds-py | 26.1.0 / 0.37.0 / 2026.9.1 | MIT; [attrs](https://github.com/python-attrs/attrs), [referencing](https://github.com/python-jsonschema/referencing), [rpds-py](https://github.com/crate-py/rpds) |
| typing-extensions | 4.16.0 | PSF-2.0 |
| PyYAML | 6.0.4 | MIT |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| PySide6 / Essentials / Addons / shiboken6 | 6.8.3 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only per wheel metadata; [Qt for Python licensing](https://doc.qt.io/qtforpython-6/licenses.html) |
| PyQtGraph | 0.13.7 | MIT; [upstream](https://github.com/pyqtgraph/pyqtgraph) |
| Matplotlib | 3.9.4 | Matplotlib license; fonts and bundled libraries have separate terms; [license](https://matplotlib.org/stable/project/license.html) |
| contourpy / cycler | 1.3.3 / 0.12.1 | BSD family |
| fonttools / kiwisolver | 4.69.1 / 1.5.1 | MIT / BSD family |
| Pillow | 13.0.0 | MIT-CMU |
| pyparsing / python-dateutil / tzdata | 3.3.3 / 4.0.0 / 2026.6 | MIT / BSD-3-Clause / Apache-2.0 (metadata; underlying data terms may differ) |
| FFmpeg / ffprobe | system-provided | External executable, not redistributed; [licensing](https://ffmpeg.org/legal.html), actual build flags/codecs determine applicable terms |

Build/test tooling is separately licensed; exact versions are in locks/dev.txt and locks/core.txt. Run `python scripts/license_inventory.py --out qualification/licenses.json` to enumerate all installed packages and hash available notice files. The observed PySide6/Shiboken RECORD inventory did not enumerate matching license filenames; consult upstream Qt notices and the installed Qt distribution. This is a source distribution, not clearance for redistribution of Qt under MIT.

## Scientific reference data

The small numerical test fixture `tests/fixtures/horizons-2025-01-01.json` attributes NASA/JPL Horizons API v1.2 and retains query parameters and SHA-256 digests of the source responses. [NASA/JPL Horizons documentation](https://ssd.jpl.nasa.gov/horizons/), [JPL data and image policy](https://www.jpl.nasa.gov/jpl-image-use-policy/). No NASA/JPL endorsement is claimed; no full ephemeris kernel is distributed. Astropy builtin ephemerides and IERS tables are obtained through the separately licensed dependencies. Their validity intervals and provenance are recorded in scientific results.

The graphical README assets are original programmatically authored diagrams, not third-party imagery. Actual CI screenshots and movies remain in qualification artifacts.

The studio registers DejaVu Sans from the installed Matplotlib package for local Qt rendering. AetherCosmos does not copy, bundle or distribute the font itself; the notices included in the Matplotlib distribution govern it.
