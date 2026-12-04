#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
root="$PWD"
core=0
offline=0
wheelhouse=""
python_bin="${PYTHON:-python3}"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --core-only) core=1; shift ;;
    --offline) offline=1; shift ;;
    --wheelhouse) [[ $# -ge 2 ]] || { echo "Missing wheelhouse" >&2; exit 2; }; wheelhouse="$2"; shift 2 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done
"$python_bin" -c 'import sys; assert sys.version_info[:2] in ((3,11),(3,12)), "Python 3.11/3.12 required"'
if [[ ! -x "$root/.venv/bin/python" ]]; then "$python_bin" -m venv "$root/.venv"; fi
py="$root/.venv/bin/python"
version="$("$py" -c 'import sys; assert sys.version_info[:2] in ((3,11),(3,12)); print(str(sys.version_info.major)+str(sys.version_info.minor))')"
lock="$root/locks/linux-py${version}.txt"
if [[ $core -eq 1 ]]; then lock="$root/locks/core.txt"; fi
pip_args=()
if [[ $offline -eq 1 ]]; then
  [[ -n "$wheelhouse" && -d "$wheelhouse" ]] || { echo "Offline requires a wheelhouse directory" >&2; exit 2; }
  "$py" scripts/verify_wheelhouse.py "$wheelhouse"
  pip_args+=(--no-index --find-links "$wheelhouse")
  export PIP_NO_INDEX=1
fi
"$py" -m pip install "${pip_args[@]}" --only-binary=:all: -r "$lock"
"$py" -m pip install "${pip_args[@]}" --no-build-isolation --no-deps "$root"
"$py" -m pip check
"$py" -m aethercosmos.cli doctor --json
echo "Installed local AetherCosmos. Run ./aether.sh studio (desktop) or ./aether.sh --help."
