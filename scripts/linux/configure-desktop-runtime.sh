#!/usr/bin/env bash
# Materialise local.properties for a desktop release build.
#
# Nothing here is required for a correct build: the Gradle build already defaults
# the backend URL and key to StreamBridge's own deployment, and Sentry, Trakt,
# Simkl and MDBList are all optional at runtime. A release therefore builds
# without any secret. When a secret is present it is used, and the property names
# actually configured are reported (never the values) so the build log proves
# what a given artefact contains.

set -euo pipefail

report=()

if [[ -n "${LOCAL_PROPERTIES_BASE64:-}" ]]; then
    decoded="$(mktemp)"
    if ! printf '%s' "${LOCAL_PROPERTIES_BASE64}" | base64 --decode >"${decoded}" 2>/dev/null; then
        rm -f "${decoded}"
        echo "LOCAL_PROPERTIES_BASE64 is set but is not valid base64." >&2
        echo "Recreate it with: base64 -w0 local.properties  (macOS: base64 -i local.properties)" >&2
        exit 1
    fi
    if ! grep -Eq '^[[:space:]]*[A-Za-z0-9_.-]+[[:space:]]*=' "${decoded}"; then
        rm -f "${decoded}"
        echo "LOCAL_PROPERTIES_BASE64 decoded, but contains no KEY=value lines." >&2
        echo "Encode the properties file itself, not a single value." >&2
        exit 1
    fi
    mv "${decoded}" local.properties
    # sdk.dir and signing material are runner-specific and are supplied separately.
    sed -i -E '/^[[:space:]]*(sdk\.dir|NUVIO_RELEASE_(STORE_FILE|STORE_PASSWORD|KEY_ALIAS|KEY_PASSWORD)|NUVIO_MACOS_(SIGNING_IDENTITY|NOTARY_APPLE_ID|NOTARY_TEAM_ID|NOTARY_PASSWORD|NOTARY_KEYCHAIN_PROFILE|NOTARY_KEYCHAIN_PATH))[[:space:]]*=/d' local.properties
    report+=("local.properties from LOCAL_PROPERTIES_BASE64")
else
    : >local.properties
    report+=("no LOCAL_PROPERTIES_BASE64: backend defaults from the Gradle build are used")
fi

# Optional credentials can also be provided directly by CI.
for pair in "MDBLIST_CLIENT_ID:MDBLIST_CLIENT_ID" "TMDB_API_KEY:TMDB_API_KEY"; do
    env_name="${pair%%:*}"
    property="${pair##*:}"
    value="${!env_name:-}"
    if [[ -n "${value}" ]] && ! grep -Eq "^${property}=" local.properties; then
        printf '%s=%s\n' "${property}" "${value}" >>local.properties
        report+=("${property} from ${env_name}")
    fi
done

for property_name in NUVIO_SUPABASE_URL NUVIO_SUPABASE_ANON_KEY TRAKT_CLIENT_ID TRAKT_CLIENT_SECRET \
    SIMKL_CLIENT_ID MDBLIST_CLIENT_ID TMDB_API_KEY; do
    if grep -Eq "^${property_name}=.+" local.properties; then
        report+=("${property_name}=configured")
    else
        report+=("${property_name}=default-or-absent")
    fi
done

if [[ -n "${SENTRY_DESKTOP_DSN:-}" ]] || grep -Eq '^SENTRY_DESKTOP_DSN=.+' local.properties; then
    report+=("SENTRY_DESKTOP_DSN=configured")
else
    report+=("SENTRY_DESKTOP_DSN=absent (crash reporting disabled)")
fi

printf '%s\n' "${report[@]}"
printf '%s\n' "${report[@]}" >>"${GITHUB_STEP_SUMMARY:-/dev/null}"
