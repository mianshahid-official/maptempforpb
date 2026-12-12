#!/usr/bin/env bash
# One command: installs everything and runs a self-test.   bash setup/setup.sh
set -e; cd "$(dirname "$0")/.."; PY=$(command -v python3 || command -v python); exec "$PY" setup/setup.py "$@"
