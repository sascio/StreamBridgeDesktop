#!/usr/bin/env bash
# Optional detached OpenPGP signature for a final Linux release artifact.
set -euo pipefail
artifact="${1:?expected artifact path}"
mode="${STREAMBRIDGE_LINUX_SIGNING_ENABLED:-false}"
case "$mode" in
  false) echo "Linux signing disabled; artifact remains unsigned."; exit 0 ;;
  true) ;;
  *) echo "STREAMBRIDGE_LINUX_SIGNING_ENABLED must be true or false." >&2; exit 1 ;;
esac
for name in STREAMBRIDGE_LINUX_GPG_PRIVATE_KEY_BASE64 STREAMBRIDGE_LINUX_GPG_PASSPHRASE STREAMBRIDGE_LINUX_GPG_FINGERPRINT; do
  if [[ -z "${!name:-}" ]]; then echo "Linux signing enabled but $name is missing." >&2; exit 1; fi
done
[[ -f "$artifact" && -s "$artifact" ]] || { echo "Linux artifact missing or empty." >&2; exit 1; }
fingerprint="${STREAMBRIDGE_LINUX_GPG_FINGERPRINT^^}"
[[ "$fingerprint" =~ ^([0-9A-F]{40}|[0-9A-F]{64})$ ]] || { echo "Expected a full OpenPGP fingerprint." >&2; exit 1; }
export GNUPGHOME
GNUPGHOME="$(mktemp -d)"
chmod 700 "$GNUPGHOME"
cleanup() { gpgconf --kill gpg-agent >/dev/null 2>&1 || true; rm -rf "$GNUPGHOME"; }
trap cleanup EXIT
if ! printf '%s' "$STREAMBRIDGE_LINUX_GPG_PRIVATE_KEY_BASE64" | base64 --decode | gpg --batch --import >/dev/null 2>&1; then
  echo "Unable to import the Linux signing key." >&2; exit 1
fi
# Require exactly the intended primary key, not a matching unrelated imported key.
mapfile -t primary_fingerprints < <(gpg --batch --with-colons --list-secret-keys 2>/dev/null | awk -F: '$1 == "sec" { primary=1; next } primary && $1 == "fpr" { print toupper($10); primary=0 }')
if [[ "${#primary_fingerprints[@]}" -ne 1 || "${primary_fingerprints[0]}" != "$fingerprint" ]]; then
  echo "Imported primary key does not match the configured signing fingerprint." >&2; exit 1
fi
signature="${artifact}.asc"
rm -f "$signature"
if ! gpg --batch --yes --pinentry-mode loopback --passphrase-fd 3 \
  --local-user "$fingerprint" --armor --detach-sign --output "$signature" "$artifact" \
  3<<<"$STREAMBRIDGE_LINUX_GPG_PASSPHRASE"; then
  rm -f "$signature"; echo "Linux artifact signing failed." >&2; exit 1
fi
if ! gpg --batch --verify "$signature" "$artifact"; then
  rm -f "$signature"; echo "Linux artifact signature verification failed." >&2; exit 1
fi
echo "Detached signature verified for $(basename "$artifact")."
