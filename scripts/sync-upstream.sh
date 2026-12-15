#!/usr/bin/env bash
#
# Sync StreamBridge Desktop with a newer Nuvio Desktop baseline.
#
# The port is a directory-for-directory copy of upstream with an isolated,
# documented rebrand on top.  Nothing here rewrites upstream code by hand: the
# rebrand is reproducible from `UPSTREAM-BASELINE.md` plus
# `scripts/branding/generate_streambridge_assets.py`, so an upstream sync is:
#
#   1. stage the new upstream tree in vendor-artifacts/upstream,
#   2. overwrite the application sources from it (keeping the StreamBridge-only
#      files listed below),
#   3. re-apply the mechanical rebrand (scripts/rebrand/apply_rebrand.py apply),
#   4. rebuild the brand assets,
#   5. run the rebrand audit (scripts/rebrand/apply_rebrand.py audit) and review
#      `git diff` for the handful of identity files that carry
#      StreamBridge-specific copy.
#
# Usage:
#   scripts/sync-upstream.sh <upstream-ref> [--apply]
#
# Without --apply the script only reports what would change.
set -euo pipefail

UPSTREAM_REPOSITORY="${UPSTREAM_REPOSITORY:-https://github.com/NuvioMedia/NuvioDesktop.git}"
UPSTREAM_BRANCH="${UPSTREAM_BRANCH:-Dev}"
WORK_DIR="vendor-artifacts/upstream"

# Files that exist only in StreamBridge and must survive a sync.
STREAMBRIDGE_ONLY_FILES=(
    "composeApp/src/commonMain/kotlin/com/nuvio/app/core/brand/StreamBridgeBrand.kt"
)

# Files where StreamBridge intentionally diverges from upstream in content.
# A sync must leave these as they are instead of taking the upstream version.
STREAMBRIDGE_OWNED_FILES=(
    "README.md"
    "NOTICE"
    "UPSTREAM-BASELINE.md"
    "branding/README.md"
    "scripts/branding/generate_streambridge_assets.py"
    "scripts/branding/README.md"
    "scripts/sync-upstream.sh"
    "scripts/rebrand/apply_rebrand.py"
    ".github/workflows/desktop-release.yml"
)

usage() {
    echo "Usage: $0 <upstream-ref> [--apply]" >&2
    exit 2
}

[[ $# -ge 1 ]] || usage
UPSTREAM_REF="$1"
APPLY="false"
[[ "${2:-}" == "--apply" ]] && APPLY="true"

if [[ ! -d "$WORK_DIR/.git" ]]; then
    mkdir -p "$(dirname "$WORK_DIR")"
    git clone --filter=blob:none --branch "$UPSTREAM_BRANCH" "$UPSTREAM_REPOSITORY" "$WORK_DIR"
fi

git -C "$WORK_DIR" fetch --tags origin "$UPSTREAM_BRANCH"
git -C "$WORK_DIR" checkout --detach "$UPSTREAM_REF"
UPSTREAM_COMMIT="$(git -C "$WORK_DIR" rev-parse HEAD)"
echo "Upstream baseline: $UPSTREAM_REPOSITORY@$UPSTREAM_COMMIT"

DRY_RUN=()
[[ "$APPLY" == "true" ]] || DRY_RUN=(--dry-run)

RSYNC_EXCLUDES=(
    --exclude=.git
    --exclude=vendor-artifacts
    --exclude=branding
    --exclude=NOTICE
    --exclude=README.md
    --exclude=UPSTREAM-BASELINE.md
    --exclude=.github/workflows/desktop-release.yml
)
for owned in "${STREAMBRIDGE_ONLY_FILES[@]}" "${STREAMBRIDGE_OWNED_FILES[@]}"; do
    RSYNC_EXCLUDES+=(--exclude="$owned")
done

echo "--- files that would change ---"
rsync --itemize-changes --recursive "${RSYNC_EXCLUDES[@]}" "$WORK_DIR"/ ./ | head -n 200

if [[ "$APPLY" != "true" ]]; then
    echo
    echo "Dry run only. Re-run with --apply to stage the upstream tree and re-apply the rebrand."
    exit 0
fi

rsync --recursive "${RSYNC_EXCLUDES[@]}" "$WORK_DIR"/ ./

# Re-stage the upstream Git LFS payloads the desktop player needs.
if command -v git-lfs >/dev/null 2>&1; then
    (cd "$WORK_DIR" && git lfs pull --include="composeApp/src/desktopMain/native/**" --exclude="")
fi

python3 scripts/rebrand/apply_rebrand.py apply
python3 scripts/branding/generate_streambridge_assets.py
python3 scripts/rebrand/apply_rebrand.py audit

cat > UPSTREAM-BASELINE.md <<EOF
# Upstream baseline

StreamBridge Desktop is a faithful branding port of **Nuvio Desktop**.

| Field | Value |
| --- | --- |
| Repository | https://github.com/NuvioMedia/NuvioDesktop |
| Branch | \`$UPSTREAM_BRANCH\` |
| Baseline commit | \`$UPSTREAM_COMMIT\` |
| Upstream version | see \`composeApp/Configuration/DesktopVersion.properties\` |
| License | GPL-3.0 (see \`LICENSE\`, upstream notices retained) |

Regenerate this file with \`scripts/sync-upstream.sh <ref> --apply\`.
EOF

echo "Upstream tree staged. Review 'git status' and 'git diff' before committing."
