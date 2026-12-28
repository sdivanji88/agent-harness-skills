#!/usr/bin/env bash
# Runnable entry for the skill's automated validation harness.
# Renders every template with a fixture substitution set and asserts the
# invariants from IMPLEMENTATION.md. Requires bash + python3 (no jq).

set -euo pipefail

cd "$(dirname "$0")"

if ! command -v python3 > /dev/null 2>&1; then
  echo "python3 required to run the harness tests." >&2
  exit 2
fi

exec python3 harness_checks.py
