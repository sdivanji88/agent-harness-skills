#!/usr/bin/env bash
# Prepare a release locally: bump the version everywhere, roll the CHANGELOG,
# run the checks, and commit. Tagging and the GitHub Release happen in CI when
# the bump merges to main (.github/workflows/release.yml).
#
# Usage: scripts/release.sh major|minor|patch|X.Y.Z
set -euo pipefail

cd "$(dirname "$0")/.."

if [ $# -ne 1 ]; then
  echo "usage: scripts/release.sh major|minor|patch|X.Y.Z" >&2
  exit 2
fi

if [ -n "$(git status --porcelain -- plugins CHANGELOG.md)" ]; then
  echo "✗ commit or stash changes to the version files first" >&2
  exit 1
fi

python3 scripts/version.py bump "$1"
version="$(python3 scripts/version.py current)"

bash plugins/generate-agent-harness/skills/generate-agent-harness/tests/run.sh
python3 scripts/version.py check

git add plugins/*/.{claude,cursor}-plugin/plugin.json CHANGELOG.md plugins/generate-agent-harness/skills/generate-agent-harness/SKILL.md
git commit -m "chore(release): v${version}"

echo ""
echo "✓ v${version} committed. Push and merge to main; CI tags v${version} and publishes the GitHub Release."
