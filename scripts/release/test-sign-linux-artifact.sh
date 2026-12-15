#!/usr/bin/env bash
# Isolated, disposable CI-only key exercises signing; never a release identity.
set -euo pipefail
work="$(mktemp -d)"
cleanup() { GNUPGHOME="$work/gpg" gpgconf --kill gpg-agent >/dev/null 2>&1 || true; rm -rf "$work"; }
trap cleanup EXIT
mkdir -m 700 "$work/gpg"
export GNUPGHOME="$work/gpg"
test_passphrase='ephemeral-test-only'
gpg --batch --pinentry-mode loopback --passphrase-fd 3 \
  --quick-generate-key 'Disposable CI Test Key <test@example.invalid>' rsa2048 sign 0 \
  3<<<"$test_passphrase" >/dev/null 2>&1
fingerprint="$(gpg --batch --with-colons --list-secret-keys | awk -F: '$1 == "fpr" {print $10; exit}')"
[[ -n "$fingerprint" ]]
private_key="$(gpg --batch --pinentry-mode loopback --passphrase-fd 3 --export-secret-keys "$fingerprint" 3<<<"$test_passphrase" | base64 | tr -d '\n')"
printf 'temporary package test\n' > "$work/test-package"
STREAMBRIDGE_LINUX_SIGNING_ENABLED=false bash scripts/release/sign-linux-artifact.sh "$work/test-package"
[[ ! -e "$work/test-package.asc" ]]
if STREAMBRIDGE_LINUX_SIGNING_ENABLED=true bash scripts/release/sign-linux-artifact.sh "$work/test-package" >/dev/null 2>&1; then
  echo 'Missing-key validation unexpectedly succeeded.' >&2; exit 1
fi
STREAMBRIDGE_LINUX_SIGNING_ENABLED=true \
STREAMBRIDGE_LINUX_GPG_PRIVATE_KEY_BASE64="$private_key" \
STREAMBRIDGE_LINUX_GPG_PASSPHRASE="$test_passphrase" \
STREAMBRIDGE_LINUX_GPG_FINGERPRINT="$fingerprint" \
  bash scripts/release/sign-linux-artifact.sh "$work/test-package"
gpg --batch --verify "$work/test-package.asc" "$work/test-package" >/dev/null 2>&1
printf 'tampered\n' >> "$work/test-package"
if gpg --batch --verify "$work/test-package.asc" "$work/test-package" >/dev/null 2>&1; then
  echo 'Modified artifact unexpectedly verified.' >&2; exit 1
fi
echo 'Isolated Linux signing, disabled-mode, missing-key and tamper tests passed.'
