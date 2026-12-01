#!/usr/bin/env sh
# Run all checks: backend tests, frontend type check + build, privacy scan.
# Usage: scripts/check.sh      (from the repository root)
set -e
cd "$(dirname "$0")/.."
echo "== backend tests"
(cd backend && python -m pytest -q -p no:cacheprovider)
echo "== frontend check + build"
(cd frontend && npm run check && npm run build)
echo "== privacy scan"
sh scripts/privacy-check.sh
echo "All checks passed."
