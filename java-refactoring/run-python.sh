#!/bin/bash -e

# Get the directory where this script is located
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# shellcheck source=/dev/null
source "$DIR/.venv/bin/activate"

python "$DIR/server.py" "$@"
