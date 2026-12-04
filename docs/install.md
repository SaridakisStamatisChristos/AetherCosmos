# Installation and offline operation

Reference targets are Windows x86-64 and Ubuntu 24.04, Python 3.11/3.12. Release qualification is not implied by these declared targets.

Ubuntu system prerequisites: Python venv package, libegl1, libgl1, libxkbcommon-x11-0 and libxcb-cursor0. FFmpeg and FFprobe with libx264 are required for video. On Ubuntu install system packages with the OS package manager; on Windows use a trusted FFmpeg build from https://ffmpeg.org/download.html and add its bin directory to the current PATH. No bundled codec is distributed.

Ubuntu: `bash install.sh`, then `./aether.sh doctor --json` and `./aether.sh studio`.
Windows PowerShell: `powershell -ExecutionPolicy Bypass -File .\install.ps1`, then `.\aether.ps1 doctor --json` and `.\aether.ps1 studio`.

Choose an explicit Python executable with PYTHON on Ubuntu or -Python on Windows. Headless installation: --core-only / -CoreOnly; astronomy is included, Qt and rendering extras are omitted. No admin rights or global package changes required.

Prepare a wheelhouse on the matching OS and Python: `python scripts/build_wheelhouse.py wheelhouse` (add --core-only for headless); verify `python scripts/verify_wheelhouse.py wheelhouse`. Offline installation: `bash install.sh --offline --wheelhouse wheelhouse` or `.\install.ps1 -Offline -Wheelhouse wheelhouse`. The no-index flag forbids pip's remote fallback; install uses local source with no build isolation. Pin versions based on observed resolution; per-platform transitive resolution and wheel hash qualification remain required.

After install, `python scripts/verify_offline.py` from the installed environment exercises real astronomy/dynamics with sockets denied. Runtime no automatic astronomy data fetch.
