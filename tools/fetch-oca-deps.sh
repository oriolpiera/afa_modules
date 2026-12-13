#!/usr/bin/env bash
# Fetch the pinned external addon dependencies (OCA 19.0 checkouts).
#
# Revisions live in deps.lock, the single source of truth shared by this script,
# the CI workflows (odoo-tests.yml, preview.yml), CONTRIBUTING.md and the
# production runbook. Change a revision there and nowhere else.
#
# Usage:
#   tools/fetch-oca-deps.sh          # tier "test"  -> what the local stack and CI need
#   tools/fetch-oca-deps.sh --all     # tiers test + prod -> the full production set
set -euo pipefail

cd "$(dirname "$0")/.."

LOCKFILE="deps.lock"
TIERS='["test"]'
case "${1:-}" in
  --all) TIERS='["test", "prod"]' ;;
  -h|--help)
    sed -n '2,10p' "$0"
    exit 0
    ;;
  "") ;;
  *)
    echo "Unknown option: $1 (use --all or --help)" >&2
    exit 2
    ;;
esac

[ -f "$LOCKFILE" ] || {
  echo "Missing $LOCKFILE" >&2
  exit 1
}

fetch() {
  local repo="$1" dir="$2" branch="$3" commit="$4"
  if [ ! -d "$dir/.git" ]; then
    echo "Cloning $repo ($branch) into $dir..."
    git clone --branch "$branch" --depth 200 "https://github.com/${repo}.git" "$dir"
  fi
  echo "Checking out $dir at $commit..."
  git -C "$dir" fetch --quiet origin "$commit" 2>/dev/null ||
    git -C "$dir" fetch --quiet origin "$branch"
  git -C "$dir" checkout --quiet "$commit"
}

entries() {
  python3 - "$LOCKFILE" "$TIERS" <<'PY'
import json
import sys

lock, tiers = sys.argv[1], json.loads(sys.argv[2])
with open(lock, encoding="utf-8") as fh:
    deps = json.load(fh)["dependencies"]
for dep in deps:
    if dep["tier"] in tiers:
        print(dep["repo"], dep["dir"], dep["branch"], dep["commit"], sep="\t")
PY
}

while IFS=$'\t' read -r repo dir branch commit; do
  [ -n "$repo" ] || continue
  fetch "$repo" "$dir" "$branch" "$commit"
done < <(entries)

echo
echo "OCA dependencies ready for compose.test.yaml."
echo "Note: the proprietary Cybrosys whatsapp_mail_messaging module is not"
echo "fetched automatically; place it at .cybro-whatsapp/whatsapp_mail_messaging"
echo "if you need to test afa_whatsapp."
