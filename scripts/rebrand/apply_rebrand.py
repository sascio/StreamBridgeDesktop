#!/usr/bin/env python3
"""StreamBridge rebrand tooling.

Two subcommands:

``apply``  mechanical identity pass over a *freshly synced upstream tree*
           (``scripts/sync-upstream.sh`` runs this). It renames identifiers and
           product-word literals, applies the packaging/deep-link edits, and
           protects the machine-readable tokens that must keep their upstream
           spelling. It is deliberately conservative: anything it cannot decide
           safely is left alone and listed for review.

``audit``  invariant check over the *current* tree. This is the authoritative
           check (CI-friendly, exit 1 on failure): it verifies the protected
           upstream tokens, that no visible upstream product name leaks into
           user-facing surfaces, that the brand assets and attribution files
           exist, and that both URL schemes stay registered. Because the tree is
           curated by hand beyond what a text rewrite can infer, auditing
           invariants is meaningful where diffing against a re-applied text pass
           is not.

Run:  python3 scripts/rebrand/apply_rebrand.py audit
      python3 scripts/rebrand/apply_rebrand.py apply
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

def read(path: Path) -> str:
    """Read as UTF-8 regardless of platform default encoding.

    Windows would otherwise decode repository files as cp1252, which both hides
    tokens containing non-ASCII text and fails outright on some files.
    """
    return path.read_text(encoding="utf-8", errors="replace")


ROOT = Path(__file__).resolve().parents[2]

TEXT_SUFFIXES = {
    ".kt", ".kts", ".xml", ".svg", ".html", ".css", ".js", ".json", ".yml",
    ".yaml", ".sh", ".py", ".md", ".properties", ".txt", ".plist", ".pbxproj",
    ".mm", ".cpp", ".h", ".def", ".gradle", ".toml", ".cfg", ".ini", ".xcconfig",
}

# Hand-authored for StreamBridge, or a submodule checkout; never rewritten.
SKIP_DIRS = {".git", "build", "node_modules", "vendor", "branding", "vendor-artifacts", ".gradle", ".kotlin"}

# Lines that legitimately keep the upstream name.
KEEP_MARKERS = (
    "attributions_upstream",
    "attributions_nuvio",
    "api.nuvio.tv",
    "NuvioMedia",
    "Nuvio Desktop (upstream)",
    "NUVIO_",
    "nuvio-bot",
    "com.nuvio",
    "com/nuvio",
    "nuvio_engine",
    "libnuvio_engine",
    "nuvio.composeapp.generated.resources",
    "nuvio.",
    "nuvio_",
    "_nuvio",
    "nuvio-",
    "-nuvio",
)

IDENTIFIER = re.compile(r"\bNuvio(?=[A-Z])")
PRODUCT_WORD = re.compile(r"(?<![A-Za-z0-9_.:/-])(Nuvio|nuvio)(?![A-Za-z0-9_/-])")
DOMAIN_TAIL = re.compile(r"^\.(tv|app|space|me|com|dev)\b")

# Tokens whose spelling is part of a binary ABI, a network contract, or a
# licence obligation. `audit` fails when one disappears.
PRESERVED_TOKENS: list[tuple[str, str]] = [
    # Account backend and the discovery document it serves.
    ("composeApp/src/commonMain/kotlin/com/nuvio/app/core/network/ServerDiscovery.kt", "/.well-known/nuvio"),
    ("composeApp/src/commonMain/kotlin/com/nuvio/app/core/network/ServerDiscovery.kt", "https://api.nuvio.tv"),
    ("composeApp/src/commonMain/kotlin/com/nuvio/app/core/network/ServerDiscovery.kt", 'payload.service.equals("nuvio"'),
    # Sentry treats the Kotlin package, not the product name, as in-app code.
    ("composeApp/src/desktopMain/kotlin/com/nuvio/app/core/diagnostics/SentryInitializer.kt", 'options.addInAppInclude("com.nuvio.app")'),
    # Native web player: placeholder and font resource paths are baked into the HTML.
    ("composeApp/src/desktopMain/kotlin/com/nuvio/app/features/player/desktop/NativePlayerBridge.kt", "__NUVIO_PLAYER_FONT_FACES__"),
    ("composeApp/src/desktopMain/kotlin/com/nuvio/app/features/player/desktop/NativePlayerBridge.kt", "/composeResources/nuvio.composeapp.generated.resources/font/"),
    # Native engine library names are the shipped binary ABI.
    ("composeApp/src/desktopMain/kotlin/com/nuvio/app/features/p2p/DesktopEngineLibrary.kt", '"libnuvio_engine.dylib"'),
    ("composeApp/src/desktopMain/kotlin/com/nuvio/app/features/p2p/DesktopEngineLibrary.kt", '"nuvio_engine.dll"'),
    ("composeApp/src/desktopMain/kotlin/com/nuvio/app/features/p2p/DesktopEngineLibrary.kt", '"libnuvio_engine.so"'),
    # Gradle wiring for the vendored engine payloads.
    ("composeApp/build.gradle.kts", "libs/nuvio-libass-release.aar"),
    ("composeApp/build.gradle.kts", "libs/nuvio-engine-jvm-0.1.6.jar"),
    # Local preference namespace: existing installs keep their settings.
    ("composeApp/src/desktopMain/kotlin/com/nuvio/app/features/settings/AppIconPlatform.desktop.kt", 'DesktopStorage.store("nuvio_app_icon")'),
    # CI smoke-test system property.
    ("composeApp/src/desktopMain/kotlin/com/nuvio/app/Main.kt", "nuvio.desktop.smokePlayerUrl"),
    # Repository secrets consumed by the Android/iOS workflows.
    (".github/workflows/android-release.yml", "NUVIO_RELEASE_STORE_FILE"),
    (".github/workflows/desktop-release.yml", "NUVIO_SUPABASE_URL"),
    # GPL attribution that must not be removed.
    ("composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/LicensesAttributionsPage.kt", "https://github.com/NuvioMedia/NuvioDesktop"),
    ("composeApp/src/commonMain/composeResources/values/strings.xml", "Nuvio Desktop (upstream)"),
    ("NOTICE", "github.com/NuvioMedia/NuvioDesktop"),
]

# Types that live in vendored, prebuilt binaries and therefore cannot be
# renamed: the Kotlin source must keep importing the upstream names or the app
# will not link. `audit` fails if one of these drifts to a rebranded name.
BINARY_CONTRACT_IMPORTS: list[tuple[str, str]] = [
    # media3 fork shipped as lib-common-release.aar (androidx.media3.common)
    ("composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/StreamBridgeExoPlayerPerformanceHelper.kt",
     "import androidx.media3.common.NuvioEngineConfig"),
    # native P2P engine: lib-nuvio-engine-android-0.1.6.aar
    ("composeApp/src/androidMain/kotlin/com/nuvio/app/features/p2p/P2pStreamingEngine.android.kt",
     "import com.nuvio.engine.NuvioEngine"),
    ("composeApp/src/androidMain/kotlin/com/nuvio/app/features/p2p/P2pStreamingEngine.android.kt",
     "import com.nuvio.engine.NuvioEngineConfig"),
    ("composeApp/src/androidMain/kotlin/com/nuvio/app/features/p2p/P2pStreamingEngine.android.kt",
     "import com.nuvio.engine.NuvioTorrentProfile"),
    ("composeApp/src/androidMain/kotlin/com/nuvio/app/features/p2p/P2pStreamingEngine.android.kt",
     "import com.nuvio.engine.NuvioUploadMode"),
    # native P2P engine: nuvio-engine-jvm-0.1.6.jar
    ("composeApp/src/desktopMain/kotlin/com/nuvio/app/features/p2p/DesktopEngineConfig.kt",
     "import com.nuvio.engine.NuvioEngineConfig"),
    ("composeApp/src/desktopMain/kotlin/com/nuvio/app/features/p2p/P2pStreamingEngine.desktop.kt",
     "import com.nuvio.engine.NuvioEngineRuntime"),
    # the iOS app-icon bridge is compiled from iosApp/iosApp/AppIconBridge.m
    ("iosApp/iosApp/AppIconBridge.m", "bool StreamBridgeSupportsAlternateAppIcons(void)"),
    ("composeApp/src/nativeInterop/cinterop/AppIconBridge.h", "bool StreamBridgeSupportsAlternateAppIcons(void)"),
    # the desktop player bridge exports JNI symbols under the Kotlin package path
    ("composeApp/src/desktopMain/native/linux/player_bridge.cpp",
     "Java_com_nuvio_app_features_player_desktop_NativePlayerBridge_"),
]

# Identity that must exist for the port to be intact.
REQUIRED_FILES = [
    "NOTICE",
    "UPSTREAM-BASELINE.md",
    "LICENSE",
    "branding/streambridge-mark-transparent.png",
    "branding/streambridge-launcher-1024.png",
    "branding/streambridge-wordmark-1600.png",
    "scripts/branding/generate_streambridge_assets.py",
    "scripts/sync-upstream.sh",
    "composeApp/src/commonMain/kotlin/com/nuvio/app/core/brand/StreamBridgeBrand.kt",
    "composeApp/src/desktopMain/resources/icons/streambridge-app-icon-transparent.icns",
    "composeApp/src/desktopMain/resources/icons/streambridge-app-icon-transparent.ico",
    "composeApp/src/desktopMain/resources/icons/streambridge-app-icon-transparent.png",
    "scripts/linux/streambridge-flatpak.yml",
    "scripts/linux/streambridge-launcher.sh",
    "scripts/linux/com.streambridge.desktop.metainfo.xml",
]

# Both schemes have to stay registered so pre-rebrand links keep working.
SCHEME_REGISTRATIONS = [
    ("androidApp/src/main/AndroidManifest.xml", 'android:scheme="streambridge"'),
    ("androidApp/src/main/AndroidManifest.xml", 'android:scheme="nuvio"'),
    ("androidApp/src/main/AndroidManifest.xml", 'android:scheme="stremio"'),
    ("iosApp/iosApp/Info.plist", "<string>streambridge</string>"),
    ("iosApp/iosApp/Info.plist", "<string>nuvio</string>"),
    ("composeApp/build.gradle.kts", "<string>streambridge</string>"),
    ("scripts/linux/linux-shortcut-definition.sh", "x-scheme-handler/streambridge"),
    ("scripts/linux/linux-shortcut-definition.sh", "x-scheme-handler/nuvio"),
]

BRAND_COPY = [
    ("README.md", "Your Media, Your Way"),
    ("README.md", "Made with \u2764\ufe0f by Saif"),
    ("composeApp/src/commonMain/kotlin/com/nuvio/app/core/brand/StreamBridgeBrand.kt", 'TAGLINE: String = "Your Media, Your Way"'),
    ("composeApp/src/commonMain/kotlin/com/nuvio/app/core/brand/StreamBridgeBrand.kt", 'CREDIT: String = "Made with'),
    ("composeApp/src/commonMain/composeResources/values/strings.xml", "<string name=\"app_brand_name\">StreamBridge</string>"),
]

# A *visible* upstream name is one inside a user-facing literal or text node.
# Identifiers (`MaterialTheme.nuvio`, `nuvioTrackFocusPresence`) are internal and
# intentionally unchanged; they are not user-visible.
ALLOWED_VISIBLE = re.compile(
    r"""
    api\.nuvio\.tv | NuvioMedia | Nuvio\ Desktop\ \(upstream\)
  | nuvio\.tv | nuvioapp\.space
  | nuvio\.desktop | nuvio\.composeapp\.generated\.resources | nuvio\.animated
  | nuvio\.macos | nuvio\.simkl | nuvio\.downloads | nuvio\.player
  | nuvio_engine | libnuvio_engine | nuvio_ | _nuvio | nuvio- | well-known/nuvio
  | com\.nuvio | com/nuvio | com\.streambridge
  | window\.nuvioNative | nuvioNative | NuvioiOSPlayer | nuvioMode
  | trakt\.tv/users/nuvio | ^"nuvio"$ | UPSTREAM_NAME
  | x-scheme-handler/nuvio | UPSTREAM_NAME
  """,
    re.VERBOSE,
)

KOTLIN_LITERAL = re.compile(r'"(?:[^"\\\n]|\\.)*"')
XML_TEXT = re.compile(r">([^<>]+)<")


def visible_strings(path: Path):
    """Yield (line number, literal or None) for user-facing strings in a file.

    A ``None`` literal means the whole line is skipped, which lets the audit
    allow a declaration (for example the upstream attribution constant) without
    whitelisting every literal in the file.
    """
    suffix = path.suffix
    for lineno, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        stripped = line.lstrip()
        if suffix in {".kt", ".kts"}:
            if stripped.startswith("//") or stripped.startswith("*"):
                continue
            if "UPSTREAM_NAME" in line:
                yield lineno, None
                continue
            for match in KOTLIN_LITERAL.finditer(line):
                yield lineno, match.group(0)
        elif suffix in {".xml", ".plist", ".pbxproj", ".xcconfig", ".mm", ".cpp", ".h",
                        ".sh", ".json", ".yml", ".yaml", ".js", ".html", ".css", ".md"}:
            if stripped.startswith(("//", "#", "*")):
                continue
            for match in XML_TEXT.finditer(line):
                yield lineno, match.group(0)
            for match in KOTLIN_LITERAL.finditer(line):
                yield lineno, match.group(0)
        else:
            yield lineno, line


def iter_text_files():
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        yield path


def rewrite_product_words(text: str) -> str:
    out = []
    for line in text.splitlines(keepends=True):
        if any(marker in line for marker in KEEP_MARKERS):
            out.append(line)
            continue

        def replace(match: re.Match[str]) -> str:
            if DOMAIN_TAIL.match(line[match.end():]):
                return match.group(0)
            return "StreamBridge"

        out.append(PRODUCT_WORD.sub(replace, line))
    return "".join(out)


# Edits the generic passes cannot express (they depend on surrounding text).
EXACT_EDITS: dict[str, list[tuple[str, str]]] = {
    "composeApp/src/desktopMain/kotlin/com/nuvio/app/core/storage/DesktopStorage.kt": [
        ("Library/Application Support/Nuvio", "Library/Application Support/StreamBridge"),
        ("Library/Caches/Nuvio", "Library/Caches/StreamBridge"),
        ('.resolve("Nuvio/Cache")', '.resolve("StreamBridge/Cache")'),
    ],
    "composeApp/src/desktopMain/kotlin/com/nuvio/app/core/diagnostics/DesktopSentryMetadata.kt": [
        ("com.nuvio.media.desktop@", "com.streambridge.desktop@"),
    ],
    "composeApp/build.gradle.kts": [
        ('packageName = "Nuvio"', 'packageName = "StreamBridge"'),
        ('vendor = "Nuvio Media"', 'vendor = "StreamBridge"'),
        ('bundleID = "com.nuvio.media.desktop"', 'bundleID = "com.streambridge.desktop"'),
        ("<string>com.nuvio.media.desktop</string>", "<string>com.streambridge.desktop</string>"),
        ('menuGroup = "Nuvio"', 'menuGroup = "StreamBridge"'),
        ('debMaintainer = "contact@nuvio.tv"', 'debMaintainer = "sascio@users.noreply.github.com"'),
        ("icons/nuvio-app-icon-transparent", "icons/streambridge-app-icon-transparent"),
        ('"nuvio://auth/trakt"', '"streambridge://auth/trakt"'),
        ('"nuvio://auth/simkl"', '"streambridge://auth/simkl"'),
    ],
    "androidApp/src/main/AndroidManifest.xml": [
        ('android:host="nuvio.tv"', 'android:host="streambridgeapp.pages.dev"'),
    ],
    "iosApp/iosApp/Info.plist": [
        ("<string>com.nuvio.app.auth</string>", "<string>com.streambridge.app.auth</string>"),
    ],
    "iosApp/Configuration/Config.xcconfig": [
        ("PRODUCT_NAME=Nuvio", "PRODUCT_NAME=StreamBridge"),
        (
            "PRODUCT_BUNDLE_IDENTIFIER=com.nuvio.app.Nuvio$(TEAM_ID)",
            "PRODUCT_BUNDLE_IDENTIFIER=com.streambridge.app$(TEAM_ID)",
        ),
    ],
    "composeApp/src/commonMain/kotlin/com/nuvio/app/core/deeplink/AppUrlBridge.kt": [
        ('if (scheme != "nuvio") return null',
         'if (scheme != STREAMBRIDGE_URL_SCHEME && scheme != LEGACY_APP_URL_SCHEME) return null'),
        ('append("nuvio://meta?type=")', 'append("$STREAMBRIDGE_URL_SCHEME://meta?type=")'),
        ('fun buildDownloadsDeepLinkUrl(): String = "nuvio://downloads"',
         'fun buildDownloadsDeepLinkUrl(): String = "$STREAMBRIDGE_URL_SCHEME://downloads"'),
        ('if (host == "nuvio.tv" && pathSegments.firstOrNull() == "party")',
         'if (host == STREAMBRIDGE_PARTY_HOST && pathSegments.firstOrNull() == "party")'),
    ],
    "composeApp/src/commonMain/kotlin/com/nuvio/app/features/party/PartyRepository.kt": [
        ('if (ServerConfigurationRepository.active.value.isCustom) "nuvio://party/$code" else "https://nuvio.tv/party/$code"',
         'if (ServerConfigurationRepository.active.value.isCustom) {\n'
         '        "$STREAMBRIDGE_URL_SCHEME://party/$code"\n'
         '    } else {\n'
         '        "$STREAMBRIDGE_SITE_URL/party/$code"\n'
         '    }'),
    ],
    "composeApp/src/commonMain/kotlin/com/nuvio/app/core/auth/DeviceLinkAuthRepository.kt": [
        ('"https://nuvio.tv/link"', '"https://streambridgeapp.pages.dev/link"'),
    ],
    "composeApp/src/commonMain/kotlin/com/nuvio/app/features/auth/AuthScreen.kt": [
        ('"https://nuvio.tv/terms"', '"https://streambridgeapp.pages.dev/terms"'),
    ],
    "composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/AboutSettingsPage.kt": [
        ('"https://nuvio.tv/privacy-policy"', '"https://streambridgeapp.pages.dev/privacy"'),
    ],
    "composeApp/src/desktopMain/kotlin/com/nuvio/app/features/settings/MacAppIconUpdater.kt": [
        ("Contents/Resources/nuvio-app-icon.icns", "Contents/Resources/streambridge-app-icon-transparent.icns"),
    ],
    "composeApp/src/desktopMain/kotlin/com/nuvio/app/features/settings/AppIconPlatform.desktop.kt": [
        ("appHome?.parent?.resolve(\"Nuvio.exe\")", "appHome?.parent?.resolve(\"StreamBridge.exe\")"),
    ],
    "scripts/linux/nuvio-launcher.sh": [
        ("exec /opt/Nuvio/Nuvio", "exec /opt/StreamBridge/StreamBridge"),
    ],
}

APP_CONSTANTS = {
    "composeApp/src/commonMain/kotlin/com/nuvio/app/features/party/PartyRepository.kt": (
        "fun normalizePartyCode(input: String): String =",
        '''/** Product URL scheme; the upstream legacy scheme is still accepted for older links. */
const val STREAMBRIDGE_URL_SCHEME = "streambridge"

/** StreamBridge website; also hosts the party invite redirect. */
const val STREAMBRIDGE_SITE_URL = "https://streambridgeapp.pages.dev"

fun normalizePartyCode(input: String): String =''',
    ),
    "composeApp/src/commonMain/kotlin/com/nuvio/app/core/deeplink/AppUrlBridge.kt": (
        "internal object AppDeepLinkRepository {",
        '''/** Party invite host shipped by StreamBridge (streambridgeapp.pages.dev). */
private const val STREAMBRIDGE_PARTY_HOST = "streambridgeapp.pages.dev"

/** Upstream URL scheme; parsed for backward compatibility with pre-rebrand links. */
private const val LEGACY_APP_URL_SCHEME = "nuvio"

internal object AppDeepLinkRepository {''',
    ),
}


def rebrand_text(relative: str, text: str) -> str:
    text = IDENTIFIER.sub("StreamBridge", text)
    text = rewrite_product_words(text)
    for old, new in EXACT_EDITS.get(relative, []):
        if old != new:
            text = text.replace(old, new)
    anchor = APP_CONSTANTS.get(relative)
    if anchor and "STREAMBRIDGE_URL_SCHEME" not in text:
        old, block = anchor
        text = text.replace(old, block, 1)
    return text


GENERATED_PATHS = ("baselineProfiles/", "baseline-prof.txt", "startup-prof.txt",
                   "native/macos/runtime/", "native/windows/runtime/", "composeResources/build")


def iter_source_files():
    """Application sources where a visible upstream name must not survive."""
    for sub in ("composeApp/src", "androidApp/src", "iosApp", "scripts/linux"):
        base = ROOT / sub
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
                continue
            relative = path.relative_to(ROOT).as_posix()
            if any(marker in relative for marker in GENERATED_PATHS):
                continue
            yield path


def audit() -> int:
    problems: list[str] = []

    for relative, token in PRESERVED_TOKENS:
        path = ROOT / relative
        if not path.is_file():
            problems.append(f"missing file {relative}")
        elif token not in read(path):
            problems.append(f"{relative}: protected token lost -> {token!r}")

    for relative, token in BINARY_CONTRACT_IMPORTS:
        path = ROOT / relative
        if not path.is_file():
            problems.append(f"missing file {relative}")
        elif token not in read(path):
            problems.append(f"{relative}: binary-contract symbol lost -> {token!r}")

    for relative in REQUIRED_FILES:
        if not (ROOT / relative).is_file():
            problems.append(f"missing required file {relative}")

    for relative, token in SCHEME_REGISTRATIONS:
        path = ROOT / relative
        if not path.is_file():
            problems.append(f"missing file {relative}")
        elif token not in read(path):
            problems.append(f"{relative}: scheme registration lost -> {token!r}")

    for relative, token in BRAND_COPY:
        path = ROOT / relative
        if not path.is_file() or token not in read(path):
            problems.append(f"{relative}: brand copy missing -> {token!r}")

    seen: set[str] = set()
    for path in iter_source_files():
        relative = str(path.relative_to(ROOT))
        for lineno, text in visible_strings(path):
            if text is None:
                continue
            if not re.search(r"(Nuvio|nuvio)", text):
                continue
            if ALLOWED_VISIBLE.search(text):
                continue

            # "-free" identifiers such as `nuvioNative` or `nuvioMode` are code, not copy.
            if not re.search(r"(Nuvio|nuvio)(?=$|[\s.,:;!?'\")}\]]|\\n|%|/)", text.replace('nuvioNative', '').replace('nuvioMode', '')):
                continue
            key = f"{relative}:{text.strip()}"
            if key in seen:
                continue
            seen.add(key)
            problems.append(f"{relative}:{lineno}: visible upstream name -> {text.strip()[:110]}")

    if problems:
        print(f"Rebrand audit failed ({len(problems)} problem(s)):")
        for problem in problems:
            print("  ", problem)
        return 1

    print(f"Rebrand audit passed: {len(PRESERVED_TOKENS)} protected tokens, "
          f"{len(BINARY_CONTRACT_IMPORTS)} binary-contract symbols, "
          f"{len(REQUIRED_FILES)} required files, "
          f"{len(SCHEME_REGISTRATIONS)} scheme registrations, "
          f"{len(BRAND_COPY)} brand-copy anchors, 0 visible upstream names.")
    return 0


def apply() -> int:
    touched: list[str] = []
    for path in iter_text_files():
        relative = str(path.relative_to(ROOT))
        original = read(path)
        updated = rebrand_text(relative, original)
        if updated != original:
            touched.append(relative)
            path.write_text(updated, encoding="utf-8")

    print(f"Applied the mechanical rebrand to {len(touched)} file(s).")
    for name in sorted(touched)[:40]:
        print("  ", name)
    if len(touched) > 40:
        print(f"   ... and {len(touched) - 40} more")
    print()
    print("Next: review `git diff`, then run "
          "`python3 scripts/rebrand/apply_rebrand.py audit` and "
          "`python3 scripts/branding/generate_streambridge_assets.py`.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", default="audit", choices=("apply", "audit"))
    args = parser.parse_args()
    return apply() if args.command == "apply" else audit()


if __name__ == "__main__":
    sys.exit(main())
