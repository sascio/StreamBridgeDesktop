#!/usr/bin/env bash
# Turn a captured build log into GitHub check-run annotations.
#
# The job log itself lives on blob storage; annotations are served by the GitHub
# API, so this is what makes a compile failure reviewable from the PR (and from
# tooling that cannot read job logs). Usage:
#
#   ./gradlew ... 2>&1 | tee gradle.log
#   bash scripts/ci/annotate-build-failure.sh gradle.log      # on failure
#
# Exit status is always 0: the annotator must not mask the real failure.

set -uo pipefail

log="${1:-gradle.log}"
limit="${2:-40}"

if [[ ! -s "$log" ]]; then
    echo "::error::No build log was captured at ${log}."
    exit 0
fi

workspace="${GITHUB_WORKSPACE:-}"
tmp="$(mktemp)"

clean_path() {
    local p="$1"
    p="${p#file://}"
    if [[ -n "$workspace" && "$p" == "$workspace"/* ]]; then
        p="${p#"$workspace"/}"
    fi
    # Normalise Windows separators, then drop any CI checkout prefix.
    p="${p//\\//}"
    p="${p#*/work/*/*/}"
    p="${p#*StreamBridgeDesktop/StreamBridgeDesktop/}"
    printf '%s' "$p"
}

emit() {
    # $1 level, $2 file, $3 line, $4 column, $5 message
    local level="$1" file="$2" line="$3" col="$4" msg="$5"
    msg="$(printf '%s' "$msg" | tr '\r\n\t' '   ' | cut -c1-900)"
    if [[ -n "$file" && "$line" =~ ^[0-9]+$ ]]; then
        if [[ "$col" =~ ^[0-9]+$ ]]; then
            printf '::%s file=%s,line=%s,col=%s::%s\n' "$level" "$file" "$line" "$col" "$msg"
        else
            printf '::%s file=%s,line=%s::%s\n' "$level" "$file" "$line" "$msg"
        fi
    else
        printf '::%s::%s\n' "$level" "$msg"
    fi
}

# 1. Kotlin compiler diagnostics: e: file:///path/Foo.kt:12:5 message
grep -E '^(e|w): file://' "$log" 2>/dev/null | while IFS= read -r entry; do
    level="${entry:0:1}"
    rest="${entry:3}"
    rest="${rest#file://}"
    file="${rest%%:*}"
    remainder="${rest#"$file":}"
    line="${remainder%%:*}"
    remainder="${remainder#"$line"}"
    if [[ "$remainder" == :* ]]; then
        remainder="${remainder:1}"
        col="${remainder%% *}"
        msg="${remainder#"$col"}"
        msg="${msg# }"
    else
        col=""
        msg="${remainder# }"
    fi
    [[ "$level" == "e" ]] && emit error "$(clean_path "$file")" "$line" "$col" "$msg"
done >>"$tmp"

# 2. C/C++/CMake diagnostics: /path/file.cpp:123:45: error: message
grep -E '^[^:]+\.(c|cc|cpp|mm|h|hpp):[0-9]+:[0-9]+: (error|fatal error):' "$log" 2>/dev/null |
    head -n "$limit" | while IFS= read -r entry; do
        file="${entry%%:*}"
        rest="${entry#"$file":}"
        line="${rest%%:*}"
        rest="${rest#"$line":}"
        col="${rest%%:*}"
        rest="${rest#"$col":}"
        emit error "$(clean_path "$file")" "$line" "$col" "${rest# }"
    done >>"$tmp"

# 2b. MSVC diagnostics: file.cpp(123,45): error C2065: ...
grep -E '^[^ ]+\.(cpp|cc|c|h|hpp)\([0-9]+(,[0-9]+)?\): (error|fatal error)' "$log" 2>/dev/null |
    head -n "$limit" | while IFS= read -r entry; do
        file="${entry%%(*}"
        rest="${entry#"$file"}"
        inner="${rest#(}"; inner="${inner%%)*}"
        msg="${rest#*): }"
        [[ "$msg" == "$rest" ]] && msg="${rest#*) }"
        line="${inner%%,*}"; col=""
        [[ "$inner" == *,* ]] && col="${inner#*,}"
        emit error "$(clean_path "$file")" "$line" "$col" "$msg"
    done >>"$tmp"

# 3. Everything else that explains a failure, without file positions.
{
    awk '/\* What went wrong:/{flag=1} flag{print; n++} n>8{exit}' "$log" 2>/dev/null
    grep -E '^(> Task .* FAILED|FAILURE: Build failed|CMake Error)' "$log" 2>/dev/null | head -n 4
    grep -E "Could not (resolve|find|download)|Execution failed for task" "$log" 2>/dev/null | head -n 4
} | awk 'NF' | grep -v '^e: file://' | awk '!seen[$0]++' | head -n 12 | while IFS= read -r entry; do
    emit error "" "" "" "$entry"
done >>"$tmp"

# 4. The tail, so the shape of the failure is visible even if it is unusual.
{
    echo "--- last 25 log lines ---"
    tail -n 25 "$log"
} | while IFS= read -r entry; do
    emit notice "" "" "" "${entry:-<blank>}"
done >>"$tmp"

total="$(wc -l <"$tmp")"
echo "annotate-build-failure: ${total} annotation(s) from ${log} ($(wc -l <"$log") log lines)"
head -n $((limit + 20)) "$tmp"
rm -f "$tmp"
exit 0
