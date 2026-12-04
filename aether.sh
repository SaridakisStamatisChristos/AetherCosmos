#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
py="$root/.venv/bin/python"
[[ -x "$py" ]] || { echo "Run bash install.sh first" >&2; exit 3; }
exec "$py" -m aethercosmos.cli "$@"
