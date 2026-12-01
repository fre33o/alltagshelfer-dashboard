#!/usr/bin/env sh
# Searches the repository for words that must never be published (your names, town, addresses ...).
#
# The word list is NOT part of the repository:
#   - locally:  .privacy-blocklist.local  (one word per line, in .gitignore)
#   - in CI:    repository secret PRIVACY_BLOCKLIST (one word per line)
# Matching is case-insensitive and on whole words, so short names do not hit inside other words.
set -e
cd "$(dirname "$0")/.."
LIST=$(mktemp)
trap 'rm -f "$LIST"' EXIT
if [ -n "$PRIVACY_BLOCKLIST" ]; then
  printf '%s\n' "$PRIVACY_BLOCKLIST" > "$LIST"
elif [ -f .privacy-blocklist.local ]; then
  cp .privacy-blocklist.local "$LIST"
else
  echo "privacy-check: no word list (.privacy-blocklist.local or PRIVACY_BLOCKLIST), skipped."
  exit 0
fi
# drop empty lines and comments
grep -v -e '^[[:space:]]*$' -e '^#' "$LIST" > "$LIST.clean" || true
mv "$LIST.clean" "$LIST"
[ -s "$LIST" ] || { echo "privacy-check: word list empty, skipped."; exit 0; }

HITS=$(grep -rniwF -f "$LIST" . \
  --exclude-dir=.git --exclude-dir=node_modules --exclude-dir=build --exclude-dir=.svelte-kit \
  --exclude-dir=data --exclude-dir=__pycache__ --exclude-dir=.pytest_cache \
  --exclude=.privacy-blocklist.local --exclude=config.yaml --exclude=.env --exclude=package-lock.json || true)
# commit authors and messages, if there are commits
if git rev-parse --verify HEAD >/dev/null 2>&1; then
  META=$(git log --format='%an %ae %cn %ce %s %b' | grep -niwF -f "$LIST" || true)
  [ -n "$META" ] && HITS="$HITS
git log: $META"
fi
if [ -n "$(printf '%s' "$HITS" | tr -d '[:space:]')" ]; then
  echo "privacy-check: FOUND blocked words:"
  printf '%s\n' "$HITS"
  exit 1
fi
echo "privacy-check: clean."
