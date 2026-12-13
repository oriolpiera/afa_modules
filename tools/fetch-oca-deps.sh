#!/usr/bin/env bash
# Fetch the pinned OCA 19.0 revisions used by the local test stack and CI.
# Keep these commits in sync with .github/workflows/odoo-tests.yml.
set -euo pipefail

cd "$(dirname "$0")/.."

fetch() {
  local repo="$1" dir="$2" commit="$3"
  if [ ! -d "$dir/.git" ]; then
    echo "Cloning OCA/$repo (19.0) into $dir..."
    git clone --branch 19.0 --depth 200 "https://github.com/OCA/${repo}.git" "$dir"
  fi
  echo "Checking out $dir at $commit..."
  git -C "$dir" fetch --quiet origin "$commit" 2>/dev/null || git -C "$dir" fetch --quiet origin 19.0
  git -C "$dir" checkout --quiet "$commit"
}

fetch account-reconcile .oca-account-reconcile 8fc48a4beff3203241c0f61c4d3bc15631f75a4d
fetch bank-payment .oca-bank-payment fdd5d4040b235a4c688b2aec30611d57dd246b64
fetch account-payment .oca-account-payment 376d01852a9c4b689683e697abc1488432459590

echo
echo "OCA dependencies ready for compose.test.yaml."
echo "Note: the proprietary Cybrosys whatsapp_mail_messaging module is not"
echo "fetched automatically; place it at .cybro-whatsapp/whatsapp_mail_messaging"
echo "if you need to test afa_whatsapp."
