# Upstream baseline and branding changes

StreamBridge Desktop is a port of **Nuvio Desktop**. The application code is
upstream's; this document records exactly what it was ported from and every
identity change made on top, so a future upstream release can be merged without
re-deriving the rebrand by hand.

## Baseline

| Field | Value |
| --- | --- |
| Upstream repository | https://github.com/NuvioMedia/NuvioDesktop |
| Upstream branch | `Dev` |
| Baseline commit | `1ece6d7a` |
| Upstream version at baseline | `0.1.39-alpha` (`VERSION_CODE=39`) |
| Upstream license | GNU GPL v3.0 |
| Port type | directory-for-directory copy with an isolated rebrand |
| Local branch | `arena/655430b5-streambridgedesktop` |

The upstream tree was copied wholesale — no feature, screen, or workflow was
reimplemented. Feature parity therefore follows from the code being upstream's,
not from a rewrite; the checklist below is what was spot-checked on top of that.

## How the rebrand is kept reproducible

Two scripts own the whole identity layer, so nothing depends on remembering
hand edits:

```bash
# 1. Stage a newer upstream tree, then re-apply the rebrand, assets and audit.
scripts/sync-upstream.sh 1ece6d7a            # dry run: list what would change
scripts/sync-upstream.sh <new-commit> --apply

# 2. Or run the steps by hand:
python3 scripts/rebrand/apply_rebrand.py apply    # mechanical identity pass
python3 scripts/branding/generate_streambridge_assets.py
python3 scripts/rebrand/apply_rebrand.py audit    # exit 1 on any invariant break
```

`apply` is the mechanical pass (identifier renames, product-word replacement,
packaging and deep-link edits) and is meant to run on a *fresh upstream tree*.
The curated tree goes beyond what a text rewrite can infer — tracking-brand enum
names, attribution resource keys, asset renames, the native bridges — so `audit`
is the authoritative check: it verifies the protected tokens, the required brand
files, the dual scheme registrations, the brand copy anchors, and that no visible
upstream product name survives. The audit runs in `sync-upstream.sh` after every
apply.

Files whose content is StreamBridge-only (`README.md`, `NOTICE`,
`UPSTREAM-BASELINE.md`, `branding/`, `scripts/rebrand/`,
`scripts/branding/`, `.github/workflows/desktop-release.yml`) are excluded from
the rsync in `scripts/sync-upstream.sh` and survive a sync untouched.

### Tokens that must keep the upstream spelling

These are machine-readable, not visible branding, and changing them breaks
behaviour or binary compatibility:

| Token | Why it stays |
| --- | --- |
| `https://api.nuvio.tv`, `/.well-known/nuvio`, service id `nuvio` | StreamBridge accounts are served by the upstream backend; the discovery document is part of its contract. |
| `nuvio_engine` / `libnuvio_engine.{so,dylib,dll}`, `com.nuvio.engine.*` | Native engine ABI (prebuilt binaries in `composeApp/libs` and `native/*/engine`). Asset names and `.gitattributes` LFS rules must match upstream byte-for-byte. |
| `window.nuvioNative*`, `com.nuvio.player.mpvgl`, `nuvio.animated`, `nuvio.macos.arch` | JS/WebView bridge names, Core Animation identifiers and the Gradle property that selects the macOS libmpv runtime. They are internal, not user-visible. |
| `NUVIO_*` Gradle properties / env names, `NUVIO_*` workflow secret references | Read by `composeApp/build.gradle.kts`, `androidApp/build.gradle.kts` and the Android/iOS workflows; renaming them silently drops the runtime configuration. |
| `com.nuvio.media.*` Keychain/Keystore service names | Existing installs must keep reading their stored credentials. |
| `nuvio.app_icon` preference store | Keeps the user's selected app icon across the rebrand. |
| `NUVIO_LOG` / `NUVIO_ERR` / `NUVIO_BRIDGE_DEBUG` etc. in the native bridges | Internal log macros and developer env switches; they never reach the UI. |
| `NuvioEngine`, `NuvioEngineConfig`, `NuvioEngineRuntime`, `NuvioEngineStats`, `NuvioEventType`, `NuvioStream`, `NuvioStreamStats`, `NuvioTorrentProfile`, `NuvioUploadMode`, `NuvioEvent`, `NuvioTorrentFile` in Kotlin, and `androidx.media3.common.NuvioEngineConfig` | Class names inside the prebuilt `lib-nuvio-engine-android-0.1.6.aar`, `nuvio-engine-jvm-0.1.6.jar` and `lib-common-release.aar`. Renaming the call sites breaks linking; `apply_rebrand.py audit` pins them. |
| `com.nuvio.tv.libass.*` JNI symbols | libass AAR is prebuilt against that package. |
| `com.nuvio.app` (Kotlin package, Android `applicationId`, manifest `android:name`) | Per the port's constraints the mobile package id must not change, so the StreamBridge mobile app and its stores keep working. |
| `nuvio.*` Gradle properties, `nuvio_*` preference keys, `nuvio.composeapp.generated.resources`, `rootProject.name = "Nuvio"` | Build/resource wiring; renaming them changes where existing installs look for settings, and the root project name decides the generated `Res` package that 2211 imports reference. |
| `com.nuvio.app.nowplaying.*` intent action strings | Shared with the Android foreground service manifest entries. |
| `__NUVIO_PLAYER_FONT_FACES__`, `/composeResources/nuvio.composeapp.generated.resources/font/` | Baked into the native player's generated HTML/CSS. |
| `com.nuvio.app` in `SentryInitializer.addInAppInclude` | Refers to the Kotlin package, not the product. |
| `nuvio.tv`, `nuvioapp.space` inside help/FAQ links for third-party providers | Those pages belong to upstream; repointing them would create dead links. |
| `NuvioMedia`, `Nuvio Desktop (upstream)` rows, `LICENSE`, upstream copyright headers | GPL attribution that must not be removed. |

## Identity decisions

| Surface | Upstream | StreamBridge |
| --- | --- | --- |
| Product name | Nuvio Desktop | StreamBridge Desktop |
| Motto | — | Your Media, Your Way |
| Author credit | — | Made with ❤️ by Saif |
| URL scheme | `nuvio://` | `streambridge://`, with `nuvio://` still registered and parsed |
| Party/invite host | `https://nuvio.tv/party/<code>` | `https://streambridgeapp.pages.dev/party/<code>` |
| Account/site links | `nuvio.tv/{link,terms,privacy}` | `streambridgeapp.pages.dev/{link,terms,privacy}` |
| Desktop bundle id | `com.nuvio.media.desktop` | `com.streambridge.desktop` |
| Installer/package name | `Nuvio` | `StreamBridge` (`packageName`, `vendor`, `menuGroup`, DEB maintainer `sascio@users.noreply.github.com`) |
| Linux desktop entry | `nuvio.desktop` | `streambridge.desktop`, WM class `com-streambridge-app-MainKt`, `Exec=/opt/StreamBridge/bin/StreamBridge`, icon `/opt/StreamBridge/lib/StreamBridge.png` (jpackage `packageName` decides the install root, so the entry, DEB/RPM verifiers, AppImage and Flatpak all agree on `/opt/StreamBridge`) |
| Flatpak | `com.nuvio.media.desktop` | `com.streambridge.desktop`, command `streambridge`, install root `/app/opt/StreamBridge` |
| Release artefacts | `Nuvio-…` | `StreamBridge-Desktop-{macOS,Windows-x64,Linux-x86_64}-<version>.*`, `StreamBridge-<packageVersion>.{dmg,msi}` |
| App data roots (desktop) | `Nuvio`, `Library/{Application Support,Caches}/Nuvio` | `StreamBridge`, `Library/{Application Support,Caches}/StreamBridge`; `%LOCALAPPDATA%\StreamBridge`, mpv shader cache under it |
| Updater repository | `NuvioMedia/NuvioDesktop` | `sascio/StreamBridgeDesktop` (`StreamBridgeBrand.UPDATE_REPOSITORY_*`) |
| Android/iOS label | Nuvio | StreamBridge (package ids and `applicationId` unchanged) |
| iOS bundle ids | `com.nuvio.app[.…]` | `com.streambridge.app[.DownloadsWidgetExtension\|.SubtitleTests]` |
| Sentry release/tag | `com.nuvio.media.desktop@…` | `com.streambridge.desktop@…` |
| Discord RPC activity | "Browsing/Watching Nuvio" | "Browsing/Watching StreamBridge" |
| Tracking brand enum | `TrackingBrand.NUVIO` | `TrackingBrand.STREAMBRIDGE` (label already "StreamBridge") |
| Attribution resource keys | `settings_licenses_attributions_nuvio_*` | `…_upstream_*`, title stays "Nuvio Desktop (upstream)"; show-attribution row added to the desktop DATA & SERVICES list |
| CI secrets | `NUVIO_*` | `STREAMBRIDGE_DESKTOP_LOCAL_PROPERTIES_BASE64`, `STREAMBRIDGE_MACOS_SIGNING_IDENTITY`, `STREAMBRIDGE_MACOS_NOTARY_KEYCHAIN_PROFILE` |

`branding/streambridge-*.png` are the canonical marks; every icon placement in
the tree (Compose resources, Android mipmaps + splash + notification icon, iOS
app icon sets, desktop `.png/.ico/.icns`) is regenerated from them.

## Change list

Generated by diffing this tree against the pristine upstream checkout at
`1ece6d7a`. Files listed under *Renamed* are the same content under a new name;
everything else is an in-place edit. `scripts/linux/nuvio-flatpak.yml`,
`nuvio-launcher.sh`, and `com.nuvio.media.desktop.metainfo.xml` are upstream's
Linux packaging files, replaced by their `streambridge-*` equivalents.

<!-- BEGIN generated file list -->

### Renamed (same content, new product name) (16)

**Android host tests** — 1 file(s)

- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/core/ui/NuvioScreenHeaderTest.kt`

**Android platform code** — 3 file(s)

- `composeApp/src/androidMain/kotlin/com/nuvio/app/NuvioApplication.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/NuvioExoPlayerPerformanceHelper.kt`
- `composeApp/src/androidMain/res/drawable/ic_notification_small.xml`

**Desktop platform code** — 3 file(s)

- `composeApp/src/desktopMain/resources/icons/nuvio-app-icon-transparent.icns`
- `composeApp/src/desktopMain/resources/icons/nuvio-app-icon-transparent.ico`
- `composeApp/src/desktopMain/resources/icons/nuvio-app-icon-transparent.png`

**Packaging and release scripts** — 3 file(s)

- `scripts/linux/com.nuvio.media.desktop.metainfo.xml`
- `scripts/linux/nuvio-flatpak.yml`
- `scripts/linux/nuvio-launcher.sh`

**Shared application code** — 2 file(s)

- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/NuvioFocusable.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/navigation/NuvioNavigator.kt`

**iOS project** — 4 file(s)

- `iosApp/iosApp/Assets.xcassets/NuvioTabHome.imageset`
- `iosApp/iosApp/Assets.xcassets/NuvioTabLibrary.imageset`
- `iosApp/iosApp/Assets.xcassets/NuvioTabProfile.imageset`
- `iosApp/iosApp/Assets.xcassets/NuvioTabSearch.imageset`


### Added for StreamBridge (28)

**Android host tests** — 1 file(s)

- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/core/ui/StreamBridgeScreenHeaderTest.kt`

**Android platform code** — 7 file(s)

- `composeApp/src/androidMain/kotlin/com/nuvio/app/StreamBridgeApplication.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/StreamBridgeExoPlayerPerformanceHelper.kt`
- `composeApp/src/androidMain/res/drawable-hdpi`
- `composeApp/src/androidMain/res/drawable-mdpi`
- `composeApp/src/androidMain/res/drawable-xhdpi`
- `composeApp/src/androidMain/res/drawable-xxhdpi`
- `composeApp/src/androidMain/res/drawable-xxxhdpi`

**Brand assets** — 1 file(s)

- `branding`

**Desktop platform code** — 3 file(s)

- `composeApp/src/desktopMain/resources/icons/streambridge-app-icon-transparent.icns`
- `composeApp/src/desktopMain/resources/icons/streambridge-app-icon-transparent.ico`
- `composeApp/src/desktopMain/resources/icons/streambridge-app-icon-transparent.png`

**NOTICE** — 1 file(s)

- `NOTICE`

**Packaging and release scripts** — 7 file(s)

- `scripts/__pycache__`
- `scripts/branding`
- `scripts/linux/com.streambridge.desktop.metainfo.xml`
- `scripts/linux/streambridge-flatpak.yml`
- `scripts/linux/streambridge-launcher.sh`
- `scripts/rebrand`
- `scripts/sync-upstream.sh`

**Shared application code** — 3 file(s)

- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/brand`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/StreamBridgeFocusable.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/navigation/StreamBridgeNavigator.kt`

**UPSTREAM-BASELINE.md** — 1 file(s)

- `UPSTREAM-BASELINE.md`

**iOS project** — 4 file(s)

- `iosApp/iosApp/Assets.xcassets/StreamBridgeTabHome.imageset`
- `iosApp/iosApp/Assets.xcassets/StreamBridgeTabLibrary.imageset`
- `iosApp/iosApp/Assets.xcassets/StreamBridgeTabProfile.imageset`
- `iosApp/iosApp/Assets.xcassets/StreamBridgeTabSearch.imageset`


### Modified in place (610)

**Android Play Store flavour code** — 1 file(s)

- `composeApp/src/androidPlaystore/kotlin/com/nuvio/app/features/updater/AppUpdaterPlatform.android.kt`

**Android app module** — 8 file(s)

- `androidApp/src/androidTest/kotlin/com/nuvio/android/LibraryTrackingUiTest.kt`
- `androidApp/src/androidTest/kotlin/com/nuvio/android/MdbListSettingsUiTest.kt`
- `androidApp/src/androidTest/kotlin/com/nuvio/android/SubtitlePlaybackTest.kt`
- `androidApp/src/androidTest/kotlin/com/nuvio/android/SubtitleSettingsTest.kt`
- `androidApp/src/benchmark/res/values/strings.xml`
- `androidApp/src/debug/AndroidManifest.xml`
- `androidApp/src/debug/res/values/strings.xml`
- `androidApp/src/main/AndroidManifest.xml`

**Android build flavour code** — 1 file(s)

- `composeApp/src/androidFull/kotlin/com/nuvio/app/features/updater/AppUpdaterPlatform.android.kt`

**Android host tests** — 21 file(s)

- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/StreamOrientationTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/core/ui/FloatingNavigationBarGestureTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/core/ui/MixedDirectionTextTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/core/ui/SliderTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/details/RatingsVisibilityTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/details/components/RatingStarsTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/p2p/P2pStreamingEngineAndroidTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/player/MpvErrorLogTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/player/NextEpisodeCardTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/player/OpeningOverlayTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/player/PlayerEngineSwitchTrackPreferenceTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/player/PlayerGestureOverlayTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/player/PlayerNextEpisodeTransitionTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/profiles/AvatarPickerTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/settings/SettingsPagesTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/settings/SubtitleAppearanceUiTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/shuffle/EpisodeShuffleSheetTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/streams/ProviderFilterRowTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/streams/StreamBackgroundSettingsTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/features/trailer/TrailerPlayerTest.kt`
- `composeApp/src/androidHostTest/kotlin/com/nuvio/app/navigation/PosterNavigationTest.kt`

**Android platform code** — 105 file(s)

- `composeApp/src/androidMain/kotlin/com/nuvio/app/core/auth/DeviceSessionRegistration.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/core/ui/AsyncImage.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/core/ui/DesktopScrollbar.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/core/ui/FloatingNavigationBar.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/core/ui/NativeBottomSheet.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/autosync/AutoSyncLibassSubtitles.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/autosync/AutoSyncPlatform.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/autosync/AutoSyncPlayerCoordinator.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/autosync/AutoSyncPlayerEngineController.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/p2p/P2pStreamingEngine.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/AudioOutputKey.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/MatroskaChapterLoader.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/MpvErrorLog.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/MpvSurfaceView.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/PlatformExoPlayback.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/PlaybackErrorMessages.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/PlayerEngine.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/PlayerLibassCompat.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/PlayerNowPlayingController.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/PlayerNowPlayingService.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/PlayerSidecarSubtitles.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/PlayerSubtitleRouting.android.kt`
- `composeApp/src/androidMain/kotlin/com/nuvio/app/features/player/RewrappableExtractor.kt`
- `composeApp/src/androidMain/res/drawable-nodpi/ic_splash_logo.webp`
- `composeApp/src/androidMain/res/drawable-nodpi/ic_splash_logo_arctic_blue.webp`
- `composeApp/src/androidMain/res/drawable-nodpi/ic_splash_logo_copper.webp`
- `composeApp/src/androidMain/res/drawable-nodpi/ic_splash_logo_emerald.webp`
- `composeApp/src/androidMain/res/drawable-nodpi/ic_splash_logo_graphite.webp`
- `composeApp/src/androidMain/res/drawable-nodpi/ic_splash_logo_rose_gold.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_arctic_blue.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_arctic_blue_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_copper.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_copper_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_emerald.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_emerald_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_graphite.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_graphite_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_monochrome.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_rose_gold.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_rose_gold_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-hdpi/ic_launcher_round.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_arctic_blue.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_arctic_blue_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_copper.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_copper_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_emerald.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_emerald_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_graphite.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_graphite_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_monochrome.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_rose_gold.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_rose_gold_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-mdpi/ic_launcher_round.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_arctic_blue.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_arctic_blue_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_copper.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_copper_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_emerald.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_emerald_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_graphite.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_graphite_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_monochrome.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_rose_gold.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_rose_gold_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xhdpi/ic_launcher_round.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_arctic_blue.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_arctic_blue_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_copper.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_copper_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_emerald.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_emerald_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_graphite.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_graphite_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_monochrome.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_rose_gold.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_rose_gold_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxhdpi/ic_launcher_round.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_arctic_blue.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_arctic_blue_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_copper.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_copper_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_emerald.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_emerald_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_graphite.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_graphite_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_monochrome.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_rose_gold.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_rose_gold_foreground.webp`
- `composeApp/src/androidMain/res/mipmap-xxxhdpi/ic_launcher_round.webp`
- `composeApp/src/androidMain/res/values-bn/strings.xml`
- `composeApp/src/androidMain/res/values-es/strings.xml`
- `composeApp/src/androidMain/res/values-v31/themes.xml`
- `composeApp/src/androidMain/res/values/colors.xml`
- `composeApp/src/androidMain/res/values/strings.xml`
- `composeApp/src/androidMain/res/values/themes.xml`

**Baseline profile** — 1 file(s)

- `baselineprofile/src/main/kotlin/com/nuvio/baselineprofile/BaselineProfileGenerator.kt`

**Build configuration** — 1 file(s)

- `composeApp/build.gradle.kts`

**CI and repository metadata** — 10 file(s)

- `.gitattributes`
- `.github/ISSUE_TEMPLATE/config.yml`
- `.github/workflows/android-release.yml`
- `.github/workflows/close-stale-issues.yml`
- `.github/workflows/close-unlabeled-issues.yml`
- `.github/workflows/desktop-release.yml`
- `.github/workflows/ios-test-build.yml`
- `.github/workflows/stale-needs-info.yml`
- `.github/workflows/triage-needs-info.yml`
- `.gitignore`

**CONTRIBUTING.md** — 1 file(s)

- `CONTRIBUTING.md`

**Desktop platform code** — 49 file(s)

- `composeApp/src/desktopMain/kotlin/com/nuvio/app/Main.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/controller/DesktopControllerInput.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/controller/audio/DesktopControllerSound.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/core/auth/DeviceSessionRegistration.desktop.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/core/diagnostics/DesktopSentryMetadata.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/core/diagnostics/SentryInitializer.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/core/storage/DesktopStorage.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/core/ui/AnimatedSkiaImage.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/core/ui/AsyncImage.desktop.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/core/ui/DesktopCardPrefetchOptions.desktop.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/core/ui/DesktopScrollbar.desktop.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/core/ui/FloatingNavigationBar.desktop.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/core/ui/NativeBottomSheet.desktop.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/core/ui/SkiaGifDecoder.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/autosync/AutoSyncPlatform.desktop.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/discordrpc/DiscordActivity.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/discordrpc/DiscordPresenceManager.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/home/components/CollectionCardRemoteImage.desktop.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/p2p/DesktopEngineConfig.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/p2p/P2pStreamingEngine.desktop.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/player/LinuxKeepAwakeController.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/player/LinuxScreenSaverInhibitor.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/player/PlayerEngine.desktop.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/player/desktop/DesktopWindowChrome.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/player/desktop/NativePlayerBridge.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/player/desktop/NativePlayerController.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/settings/AppIconPlatform.desktop.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/settings/MacAppIconUpdater.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/settings/WindowsAppShortcutIconUpdater.kt`
- `composeApp/src/desktopMain/kotlin/com/nuvio/app/features/updater/AppUpdaterPlatform.desktop.kt`
- `composeApp/src/desktopMain/resources/icons/app-icon-arctic_blue-transparent.icns`
- `composeApp/src/desktopMain/resources/icons/app-icon-arctic_blue-transparent.ico`
- `composeApp/src/desktopMain/resources/icons/app-icon-arctic_blue-transparent.png`
- `composeApp/src/desktopMain/resources/icons/app-icon-copper-transparent.icns`
- `composeApp/src/desktopMain/resources/icons/app-icon-copper-transparent.ico`
- `composeApp/src/desktopMain/resources/icons/app-icon-copper-transparent.png`
- `composeApp/src/desktopMain/resources/icons/app-icon-emerald-transparent.icns`
- `composeApp/src/desktopMain/resources/icons/app-icon-emerald-transparent.ico`
- `composeApp/src/desktopMain/resources/icons/app-icon-emerald-transparent.png`
- `composeApp/src/desktopMain/resources/icons/app-icon-graphite-transparent.icns`
- `composeApp/src/desktopMain/resources/icons/app-icon-graphite-transparent.ico`
- `composeApp/src/desktopMain/resources/icons/app-icon-graphite-transparent.png`
- `composeApp/src/desktopMain/resources/icons/app-icon-original-transparent.icns`
- `composeApp/src/desktopMain/resources/icons/app-icon-original-transparent.ico`
- `composeApp/src/desktopMain/resources/icons/app-icon-original-transparent.png`
- `composeApp/src/desktopMain/resources/icons/app-icon-rose_gold-transparent.icns`
- `composeApp/src/desktopMain/resources/icons/app-icon-rose_gold-transparent.ico`
- `composeApp/src/desktopMain/resources/icons/app-icon-rose_gold-transparent.png`
- `composeApp/src/desktopMain/resources/player-ui/controls.css`

**Desktop tests** — 8 file(s)

- `composeApp/src/desktopTest/kotlin/com/nuvio/app/WindowsTouchRootsTest.kt`
- `composeApp/src/desktopTest/kotlin/com/nuvio/app/core/ui/AnimatedImagePlaybackTest.kt`
- `composeApp/src/desktopTest/kotlin/com/nuvio/app/core/ui/DesktopJellyNavigationTest.kt`
- `composeApp/src/desktopTest/kotlin/com/nuvio/app/core/ui/DesktopWindowInsetsTest.kt`
- `composeApp/src/desktopTest/kotlin/com/nuvio/app/features/p2p/DesktopEngineTest.kt`
- `composeApp/src/desktopTest/kotlin/com/nuvio/app/features/player/LinuxScreenSaverDbusMarshallingTest.kt`
- `composeApp/src/desktopTest/kotlin/com/nuvio/app/features/settings/HomescreenCatalogRowSpaceKeyTest.kt`
- `composeApp/src/desktopTest/kotlin/com/nuvio/app/features/updater/LinuxUpdateInstallTest.kt`

**Documentation** — 1 file(s)

- `docs/subtitle-autosync.md`

**Native player bridge (C++/ObjC)** — 3 file(s)

- `composeApp/src/desktopMain/native/linux/player_bridge.cpp`
- `composeApp/src/desktopMain/native/macos/player_bridge.mm`
- `composeApp/src/desktopMain/native/windows/player_bridge.cpp`

**Packaging and release scripts** — 9 file(s)

- `scripts/debug_logs.sh`
- `scripts/linux/build-appimage.sh`
- `scripts/linux/linux-shortcut-definition.sh`
- `scripts/linux/patch-linux-deb.sh`
- `scripts/linux/patch-linux-rpm.sh`
- `scripts/linux/test-linux-deb-tools.sh`
- `scripts/linux/verify-linux-deb.sh`
- `scripts/linux/verify-linux-rpm.sh`
- `scripts/prepare-ios-dependencies.sh`

**Plugin runtime code** — 2 file(s)

- `composeApp/src/fullCommonMain/kotlin/com/nuvio/app/features/plugins/PluginSettingsDialog.kt`
- `composeApp/src/fullCommonMain/kotlin/com/nuvio/app/features/plugins/PluginsSettingsScreen.kt`

**README.md** — 1 file(s)

- `README.md`

**Shared application code** — 210 file(s)

- `composeApp/src/commonMain/kotlin/com/nuvio/app/App.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/AppGate.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/AppShellComponents.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/CatalogDestination.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/DetailsDestinations.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/DownloadsDestinations.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/MainAppContent.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/MainTabsDestination.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/PlayerDestination.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/SettingsDestinations.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/StreamDestination.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/controller/ControllerFocusEngine.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/controller/ControllerHintToolbar.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/controller/ControllerModels.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/controller/ControllerNavigationHost.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/controller/PlatformVirtualKeyboard.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/controller/audio/ControllerSoundPlayer.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/auth/DeviceLinkAuthRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/deeplink/AppUrlBridge.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/i18n/LocalizedUiText.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/network/SupabaseProvider.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/poster/CustomPosterUrlResolver.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/sync/SyncManager.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/ArtworkBackdrop.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/AsyncImage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/BottomSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/CardDepthEffect.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/CardDepthStyleRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/Chip.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/Components.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/ContinueWatchingActionSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/DesktopNavigationBar.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/DesktopScrollbar.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/Dialog.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/DropdownChip.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/FloatingNavigationBar.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/FloatingPrompt.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/LoadingIndicator.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/Menu.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/NativeBottomSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/NativeTabBridge.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/NavigationBar.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/NetworkOfflineCard.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/PlatformInsets.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/PosterActionSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/PosterCardDimensions.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/PosterCardStyleCompose.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/PosterCardStyleRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/PosterLift.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/PosterZoomActionOverlay.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/ProgressBar.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/ShelfComponents.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/Slider.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/Theme.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/TokenPreview.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/Tokens.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/TrackingListPickerDialog.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/TypeScale.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/core/ui/jelly/JellyNavigationBar.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/addons/AddonsScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/addons/TrackingAddonConsentDialog.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/auth/AuthScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/auth/ServerConnectionDialogs.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/autosync/AutoSyncPlatform.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/autosync/AutoSyncPreferencesRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/autosync/AutoSyncSubtitleCueParser.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/autosync/AutoSyncSubtitleHttp.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/autosync/AutomaticSubtitleSync.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/catalog/CatalogScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/collection/CollectionEditorScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/collection/CollectionManagementScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/collection/FolderDetailRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/collection/FolderDetailScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/debrid/DebridApiClients.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/MetaDetailsScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/PersonDetailScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/TmdbEntityBrowseScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/CommentDetailSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/DesktopDetailHero.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/DetailCastSection.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/DetailFloatingHeader.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/DetailHero.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/DetailPosterRailSection.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/DetailProductionSection.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/DetailSeriesContent.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/DetailTrailersSection.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/EpisodeWatchedActionSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/RatingSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/TabletDetailHero.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/details/components/TrailerPlayerPopup.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/downloads/DownloadActionSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/downloads/DownloadArtwork.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/downloads/DownloadRows.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/downloads/DownloadsScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/home/HomeScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/home/components/HomeCatalogSection.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/home/components/HomeCollectionRowSection.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/home/components/HomeContinueWatchingSection.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/home/components/HomeHeroSection.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/home/components/HomePosterCard.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/home/components/HomePosterHoverPreview.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/home/components/HomeStateCards.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/home/components/PosterGrid.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/library/LibraryListManagementDialog.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/library/LibraryRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/library/LibrarySavedContent.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/library/LibraryScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/library/LibrarySortEffect.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/library/TrackingMembershipFeedback.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/library/TrackingMembershipRemovalConfirmation.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/mdblist/MdbListLibraryModels.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/mdblist/MdbListNetworkEngine.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/membership/ProfileBackground.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/party/PartyDetails.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/party/PartyRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/party/PartyScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/AddonSubtitleLoader.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/AutoPlaybackEngineResolver.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/FoldControls.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/InfusePlayback.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/OpeningOverlay.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerControlActions.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerControls.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerEpisodesPanel.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerLoadingStatus.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerNextEpisodeAutoPlay.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerOverlays.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerRuntimeAutoSync.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerScreenRuntimeEffects.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerScreenRuntimeEngineSwitchTrackPreference.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerScreenRuntimeParty.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerScreenRuntimeServerTracks.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerScreenRuntimeSourceActions.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerScreenRuntimeSubtitleActions.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerScreenRuntimeTrackActions.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerScreenRuntimeUi.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/PlayerSidePanel.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/skip/NextEpisodeCard.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/player/skip/SubmitIntroDialog.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/profiles/AvatarRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/profiles/ProfileBackgroundBackdrop.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/profiles/ProfileEditScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/profiles/ProfileModels.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/profiles/ProfilePinEntry.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/profiles/ProfilePopupContent.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/profiles/ProfileRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/profiles/ProfileSelectionRouting.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/profiles/ProfileSelectionScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/profiles/ProfileSwitcherTab.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/search/SearchDiscoverContent.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/search/SearchScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/servers/ServerProvider.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/servers/ServerWatched.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/servers/mediabrowser/MediaBrowserClient.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/servers/mediabrowser/MediaBrowserProvider.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/servers/plex/PlexClient.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/servers/silo/SiloClient.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/servers/silo/SiloModels.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/AboutSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/AccountSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/AdvancedSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/AppIconPicker.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/AppearanceSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/AppearanceThemePicker.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/CustomThemeEditor.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/CustomThemePreview.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/DebridSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/HomescreenSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/LayoutSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/LicensesAttributionsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/MdbListLibraryListsPicker.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/MediaServerSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/MediaServersSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/MetaScreenSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/NavigationBarPreview.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/NavigationBarSettingsSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/PlexSignInSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/PosterCustomizationSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/ServerSignInParts.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/ServerSignInSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/SettingsAttribution.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/SettingsComponents.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/SettingsFullScreenPages.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/SettingsScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/SettingsSearch.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/SiloSignInSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/StreamsSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/SupporterMembershipCard.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/SupportersContributorsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/ThemeColorPicker.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/TrackingAdaptivePicker.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/TrackingProviderCards.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/settings/TrackingSettingsPage.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/shuffle/EpisodeShuffleSheet.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/simkl/SimklApplicationAdapters.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/streams/StreamBadgeChip.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/streams/StreamModels.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/streams/StreamsScreen.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/streams/StreamsTabletLayout.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/tracking/TrackingMedia.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/tracking/TrackingSources.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/trailer/TrailerPlayer.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/trakt/TraktSettingsRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/updater/AppUpdater.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/watched/WatchedItemsStore.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/watched/WatchedRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/watching/domain/WatchingPolicies.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/watchprogress/WatchProgressModels.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/watchprogress/WatchProgressRepository.kt`
- `composeApp/src/commonMain/kotlin/com/nuvio/app/features/watchprogress/WatchProgressSourceCoordinator.kt`

**Shared unit tests** — 26 file(s)

- `composeApp/src/commonTest/kotlin/com/nuvio/app/core/auth/DeviceSessionRegistrationTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/core/deeplink/AppUrlBridgeTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/core/poster/CustomPosterUrlResolverTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/debrid/PremiumizeDeviceAuthTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/home/HomeScreenTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/library/LibraryRepositoryTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/mdblist/MdbListMobileParityTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/membership/ProfileBackgroundTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/player/InfusePlaybackTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/profiles/ProfileSelectionRoutingTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/servers/mediabrowser/MediaBrowserRequestTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/servers/plex/PlexAccountClientTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/settings/TrackingSettingsPresentationTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/simkl/SimklPkceTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/simkl/SimklSettingsPolicyTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/tracking/TrackingSourcesTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/trakt/TraktSettingsRepositoryTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/updater/AppUpdateAssetSelectionTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/updater/AppUpdaterRepositoryTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/watched/WatchedItemsStoreTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/watched/WatchedModelsTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/watched/WatchedRepositoryTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/watchprogress/ContinueWatchingEnrichmentCacheTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/watchprogress/WatchProgressIdentityTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/watchprogress/WatchProgressSourceCoordinatorTest.kt`
- `composeApp/src/commonTest/kotlin/com/nuvio/app/features/watchprogress/WatchProgressSourceProjectionTest.kt`

**Store listing metadata** — 2 file(s)

- `store-beta.json`
- `store.json`

**User-facing copy (all locales)** — 121 file(s)

- `composeApp/src/commonMain/composeResources/drawable/app_icon_arctic_blue.png`
- `composeApp/src/commonMain/composeResources/drawable/app_icon_arctic_blue_transparent.png`
- `composeApp/src/commonMain/composeResources/drawable/app_icon_copper.png`
- `composeApp/src/commonMain/composeResources/drawable/app_icon_copper_transparent.png`
- `composeApp/src/commonMain/composeResources/drawable/app_icon_emerald.png`
- `composeApp/src/commonMain/composeResources/drawable/app_icon_emerald_transparent.png`
- `composeApp/src/commonMain/composeResources/drawable/app_icon_graphite.png`
- `composeApp/src/commonMain/composeResources/drawable/app_icon_graphite_transparent.png`
- `composeApp/src/commonMain/composeResources/drawable/app_icon_original.png`
- `composeApp/src/commonMain/composeResources/drawable/app_icon_original_transparent.png`
- `composeApp/src/commonMain/composeResources/drawable/app_icon_rose_gold.png`
- `composeApp/src/commonMain/composeResources/drawable/app_icon_rose_gold_transparent.png`
- `composeApp/src/commonMain/composeResources/drawable/app_logo_wordmark.png`
- `composeApp/src/commonMain/composeResources/drawable/app_logo_wordmark_arctic_blue.png`
- `composeApp/src/commonMain/composeResources/drawable/app_logo_wordmark_copper.png`
- `composeApp/src/commonMain/composeResources/drawable/app_logo_wordmark_emerald.png`
- `composeApp/src/commonMain/composeResources/drawable/app_logo_wordmark_gold.png`
- `composeApp/src/commonMain/composeResources/drawable/app_logo_wordmark_graphite.png`
- `composeApp/src/commonMain/composeResources/drawable/app_logo_wordmark_original.png`
- `composeApp/src/commonMain/composeResources/drawable/app_logo_wordmark_rose_gold.png`
- `composeApp/src/commonMain/composeResources/values-ar/strings.xml`
- `composeApp/src/commonMain/composeResources/values-ar/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-ar/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-b+zh+Hant/strings.xml`
- `composeApp/src/commonMain/composeResources/values-b+zh+Hant/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-b+zh+Hant/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-b+zh+Hant/strings_servers.xml`
- `composeApp/src/commonMain/composeResources/values-bg/strings.xml`
- `composeApp/src/commonMain/composeResources/values-bg/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-bg/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-bn/strings.xml`
- `composeApp/src/commonMain/composeResources/values-bn/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-bn/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-cs/strings.xml`
- `composeApp/src/commonMain/composeResources/values-cs/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-de/strings.xml`
- `composeApp/src/commonMain/composeResources/values-de/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-el/strings.xml`
- `composeApp/src/commonMain/composeResources/values-el/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-el/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-es/strings.xml`
- `composeApp/src/commonMain/composeResources/values-es/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-es/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-fr/strings.xml`
- `composeApp/src/commonMain/composeResources/values-fr/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-fr/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-fr/strings_servers.xml`
- `composeApp/src/commonMain/composeResources/values-he/strings.xml`
- `composeApp/src/commonMain/composeResources/values-he/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-he/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-hr/strings.xml`
- `composeApp/src/commonMain/composeResources/values-hr/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-hr/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-hu/strings.xml`
- `composeApp/src/commonMain/composeResources/values-hu/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-hu/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-id/strings.xml`
- `composeApp/src/commonMain/composeResources/values-id/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-in/strings.xml`
- `composeApp/src/commonMain/composeResources/values-in/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-it/strings.xml`
- `composeApp/src/commonMain/composeResources/values-it/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-it/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-iw/strings.xml`
- `composeApp/src/commonMain/composeResources/values-iw/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-iw/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-ja/strings.xml`
- `composeApp/src/commonMain/composeResources/values-ja/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-nb/strings.xml`
- `composeApp/src/commonMain/composeResources/values-nb/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-nl/strings.xml`
- `composeApp/src/commonMain/composeResources/values-nl/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-nl/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-pl/strings.xml`
- `composeApp/src/commonMain/composeResources/values-pl/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-pl/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-pt-rBR/strings.xml`
- `composeApp/src/commonMain/composeResources/values-pt-rBR/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-pt-rBR/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-pt/strings.xml`
- `composeApp/src/commonMain/composeResources/values-pt/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-ro/strings.xml`
- `composeApp/src/commonMain/composeResources/values-ro/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-ru/strings.xml`
- `composeApp/src/commonMain/composeResources/values-ru/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-sk/strings.xml`
- `composeApp/src/commonMain/composeResources/values-sk/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-sk/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_001.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_002.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_004.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_006.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_007.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_009.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_010.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_011.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_014.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_016.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_018.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_023.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_main_024.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-ta/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-tr/strings.xml`
- `composeApp/src/commonMain/composeResources/values-tr/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-tr/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-tr/strings_servers.xml`
- `composeApp/src/commonMain/composeResources/values-uk/strings.xml`
- `composeApp/src/commonMain/composeResources/values-uk/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-ur/strings.xml`
- `composeApp/src/commonMain/composeResources/values-ur/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-vi/strings.xml`
- `composeApp/src/commonMain/composeResources/values-vi/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-vi/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values-zh/strings.xml`
- `composeApp/src/commonMain/composeResources/values-zh/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values-zh/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values/strings.xml`
- `composeApp/src/commonMain/composeResources/values/strings_party.xml`
- `composeApp/src/commonMain/composeResources/values/strings_pip.xml`
- `composeApp/src/commonMain/composeResources/values/strings_servers.xml`

**iOS Full flavour code** — 1 file(s)

- `composeApp/src/iosFull/kotlin/com/nuvio/app/features/p2p/P2pStreamingEngine.ios.kt`

**iOS native interop** — 1 file(s)

- `composeApp/src/nativeInterop/cinterop/AppIconBridge.h`

**iOS platform code** — 17 file(s)

- `composeApp/src/iosMain/kotlin/com/nuvio/app/core/auth/DeviceSessionRegistration.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/core/storage/PlatformLocalAccountDataCleaner.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/core/ui/AsyncImage.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/core/ui/DesktopScrollbar.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/core/ui/FloatingNavigationBar.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/core/ui/NativeBottomSheet.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/core/ui/NativeTabBridge.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/features/autosync/AutoSyncMpvPlatform.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/features/downloads/DownloadsLiveStatusPlatform.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/features/membership/MemberAssetStorage.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/features/player/ExternalPlayerLauncherEffect.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/features/player/ExternalPlayerPlatform.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/features/player/PlayerBridge.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/features/player/PlayerEngine.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/features/player/PlayerPlatformEffects.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/features/settings/AppIconPlatform.ios.kt`
- `composeApp/src/iosMain/kotlin/com/nuvio/app/features/updater/AppUpdaterPlatform.ios.kt`

**iOS project** — 9 file(s)

- `iosApp/Configuration/Config.xcconfig`
- `iosApp/iosApp.xcodeproj/project.pbxproj`
- `iosApp/iosApp/Assets.xcassets/AppIcon.appiconset/app-icon-1024.png`
- `iosApp/iosApp/Assets.xcassets/AppIconArcticBlue.appiconset/app-icon-1024.png`
- `iosApp/iosApp/Assets.xcassets/AppIconCopper.appiconset/app-icon-1024.png`
- `iosApp/iosApp/Assets.xcassets/AppIconEmerald.appiconset/app-icon-1024.png`
- `iosApp/iosApp/Assets.xcassets/AppIconGraphite.appiconset/app-icon-1024.png`
- `iosApp/iosApp/Assets.xcassets/AppIconRoseGold.appiconset/app-icon-1024.png`
- `iosApp/iosApp/Info.plist`

**settings.gradle.kts** — 1 file(s)

- `settings.gradle.kts`


<!-- END generated file list -->

## Verification status

What was actually executed for this port, and what still needs a machine with
build tooling.

### Real builds (`.github/workflows/desktop-build-verify.yml`)

A JDK, Gradle and artifact-repository access were not available in the
environment this port was authored in, so a verification workflow was added that
does what the release workflow does without needing release secrets, and can be
dispatched per platform. Everything below was executed on GitHub-hosted runners
against `arena/655430b5-streambridgedesktop`.

| Check | Result |
| --- | --- |
| `:composeApp:compileKotlinDesktop` + `compileTestKotlinDesktop` (Linux, JDK 25) | **pass** |
| `:composeApp:createReleaseDistributable` (Linux) | **pass** — `app/StreamBridge/bin/StreamBridge` produced |
| Launch the packaged Linux bundle under Xvfb | **pass** — 1392x852 window titled `StreamBridge`, process survives, frame paints (mean 26 / sd 44 on 0-255) |
| Launch with `-Dnuvio.desktop.smokePlayerUrl=<clip>` (libmpv + GTK/WebKit overlay) | **pass** — process and window stay up for the duration |
| Keyboard navigation probe (XTest input, frame diff) | **inconclusive** — reported as a warning; bare Xvfb has no window manager, so focus cannot be granted reliably |
| `:composeApp:compileKotlinDesktop` (Windows x64, JDK 25) | **pass** |
| `:composeApp:desktopJar` (Windows, compiles `player_bridge.cpp` with MSVC + WebView2 SDK) | **pass** |
| `:composeApp:packageReleaseMsi` (Windows, JDK 25) | **pass** — 208 MB installer produced |
| `:composeApp:compileKotlinDesktop` (macOS arm64, including `player_bridge.mm`) | **pass** |
| `:composeApp:createReleaseDistributable` + `packageReleaseDmg` (macOS arm64 and x86_64) | **pass** — both DMGs produced |
| `packageReleaseDeb`, `packageReleaseRpm`, `packageReleaseAppImage`, Flatpak bundle (Linux) | **pass** — all four produced; DEB and RPM pass `scripts/linux/verify-linux-{deb,rpm}.sh` |
| Android / iOS compile | **not run** — the verification workflow covers the desktop targets only |

Defects the first real compile found, all of which made the desktop build fail
outright (so no earlier claim of "buildable" could have held):

1. **Vendored binary renames.** The rebrand had renamed types that live inside
   the prebuilt AARs/JARs in `composeApp/libs`: `NuvioEngine`,
   `NuvioEngineConfig`, `NuvioEngineRuntime`, `NuvioEngineStats`,
   `NuvioEventType`, `NuvioStream`, `NuvioStreamStats`, `NuvioTorrentProfile`,
   `NuvioUploadMode` (`com.nuvio.engine.*`) and
   `androidx.media3.common.NuvioEngineConfig`. This was the real cause of the
   "missing `NuvioEngineConfig` provider": the class was present all along, and
   the call sites had been renamed away from it. `apply_rebrand.py audit` now
   pins ten binary-contract symbols so a rename cannot silently break linking.
2. **iOS app-icon bridge.** `AppIconBridge.h` and the Kotlin cinterop expected
   `StreamBridgeSupportsAlternateAppIcons` / `StreamBridgeSetAlternateAppIconName` /
   `StreamBridgeIsCurrentAlternateAppIcon`, while `iosApp/iosApp/AppIconBridge.m`
   still exported the upstream `Nuvio*` symbols.
3. **Generated resource package.** `settings.gradle.kts` had
   `rootProject.name = "StreamBridge"`, which relocates the generated `Res` class
   to `streambridge.composeapp.generated.resources`; all 2211 resource imports
   reference `nuvio.composeapp.generated.resources`. It is `"Nuvio"` again, with a
   comment explaining why that build-internal name is not branding.
4. **`local.properties` wiring.** `generateRuntimeConfigs` always registered the
   untracked `local.properties` as an `@InputFile` although the task body treats
   it as optional, so every task depending on it failed with "An input file was
   expected to be present but it doesn't exist".
5. **Verification harness.** `xvfb` is not in
   `scripts/linux/install-desktop-build-dependencies.sh`; the smoke job installs
   the headless display and capture tools itself.

### Static checks

| Check | Result |
| --- | --- |
| Every `Res.string` / `Res.drawable` / `Res.font` key resolves to a resource | pass (`scripts/rebrand/verify_resources.py`: 2747 / 51 / 3 accessors over 2932 keys, 56 drawables, 3 fonts) |
| All `composeResources` XML files and the metainfo/`Info.plist` documents parse | pass |
| No visible upstream product name outside the protected-token list | pass (`scripts/rebrand/apply_rebrand.py audit`) |
| Protected tokens / binary-contract symbols / required brand files / scheme registrations / brand copy present | pass (18 / 10 / 15 / 8 / 5 anchors) |
| Kotlin lexer pass over the `.kt`/`.kts` tree (balanced delimiters, terminated literals) | pass |
| Every `.yml` under `.github/` parses, no duplicate mapping keys | pass |
| Every `.json` under the repo parses | pass |
| 21 shell scripts pass `bash -n` | pass |
| `androidApp/src/main/AndroidManifest.xml` registers `streambridge` + legacy `nuvio` + `stremio` | pass |
| Android/iOS compile | **not run** — `desktop-build-verify.yml` only covers the desktop targets |

### What is not verified yet

- **Playback.** The smoke player starts with a real window and does not crash,
  but nothing asserts that frames advance, because the runner has no GPU and no
  audio device. Playback behaviour still needs a pass on real hardware.
- **Navigation and integrations.** The app paints its own window, but the
  headless environment has no window manager and no display server capable of
  granting focus, and the sandbox has no route to the backend, so screen-to-screen
  navigation and the login, catalog, playback, Trakt/Simkl/MDBList sign-in and
  updater flows are untested at runtime.
- **Installer runtime.** Every installer is built and its packaging is verified
  (the DMGs are mounted and their `Info.plist` read; the DEB and RPM are opened
  and their contents and dependencies checked), but none has been installed and
  launched on real Windows, macOS or Linux hardware from this environment.
- **Android and iOS.** Their sources are present but neither has been compiled
  or run.

## Release prerequisites

`desktop-release.yml` produces the installers. Every secret below is optional:
an unsigned, default-configured build is the normal case, and a build only fails
when a feature was explicitly switched on and its inputs are absent.

| Name | Kind | Needed by | Effect if absent |
| --- | --- | --- | --- |
| `STREAMBRIDGE_DESKTOP_LOCAL_PROPERTIES_BASE64` | secret | `configure-desktop-runtime.sh` | build proceeds with the backend defaults compiled into the app (`https://api.nuvio.tv` and its publishable key, the same public client configuration the upstream app ships). Set it to point the build at a different or self-hosted backend, or to supply `TRAKT_*`, `SIMKL_*`, `MDBLIST_CLIENT_ID`, `TMDB_API_KEY` |
| `SENTRY_AUTH_TOKEN`, `SENTRY_DESKTOP_DSN` | secret | crash reporting | crash reporting stays off; `:desktopSentry:sentryUploadSourceBundleJava` is skipped rather than failing |
| `STREAMBRIDGE_SENTRY_ORG`, `STREAMBRIDGE_SENTRY_PROJECT` | repository variable | Sentry source upload | source upload is skipped. These are StreamBridge's own destination; the upstream `nuviomedia` / `nuvio-desktop` values are never used |
| `MACOS_NOTARIZATION_ENABLED` | repository variable | macOS signing/notarization | unsigned DMG. Setting it to `true` makes the job fail fast unless every Apple credential below is present |
| `MACOS_CERTIFICATE_P12_BASE64`, `MACOS_CERTIFICATE_PASSWORD`, `MACOS_CERTIFICATE_SHA256`, `MACOS_NOTARY_APPLE_ID`, `MACOS_NOTARY_APP_PASSWORD`, `MACOS_NOTARY_TEAM_ID` | secret | macOS signing/notarization | unsigned DMG |
| `STREAMBRIDGE_MACOS_SIGNING_IDENTITY`, `STREAMBRIDGE_MACOS_NOTARY_KEYCHAIN_PROFILE` | secret | macOS signing/notarization | unsigned DMG |

### The native runtime payloads

The native runtime payloads are Git LFS objects, and they were absent from this
repository: the batch API answered `404 Object does not exist on the server` for
each one, so the Windows MSI and the macOS `.app`/DMG could not link.

They are now present. `.github/workflows/recover-runtime-payloads.yml` downloads
all 141 objects referenced by the tree through the LFS batch API, verifies each
one's SHA-256 and size, writes them into `.git/lfs/objects`, and pushes them to
this repository's own LFS store. Re-running it is safe and idempotent; it is
`workflow_dispatch`-only on purpose.

## Out-of-scope repository files

`store.json`, `store-beta.json` and `docs/subtitle-autosync.md` are upstream
release-metadata and provenance files. Their URLs (including
`sascio/MyBridge` PR links) are historical records of the project they were
copied from, not links this repository controls: `sascio/MyBridge` is a separate
repository whose pull requests only reach #323. These files are deliberately
left alone; changing the URLs would falsify the record they exist to preserve.
`composeApp/libs/test.yml` (contents: `jdjdjdjd`) was junk and has been removed.

## Feature parity with the upstream baseline

Compared file-by-file against `NuvioMedia/NuvioDesktop@1ece6d7a`:

- `composeApp/src` — 2317 upstream files, 2322 here. Eight of the nine upstream
  paths that differ are the rebrand renames (five Kotlin sources and three icon
  files), each with a StreamBridge counterpart. The ninth,
  `androidMain/res/drawable/ic_notification_small.xml`, had been dropped
  outright and is now restored.
- 1742 Kotlin files were compared after normalising brand spellings. 1696 are
  identical. The 46 that differ were reviewed individually: every difference is
  branding or StreamBridge identity (product name, site URLs, update repository,
  package and bundle identifiers, brand constants, the added upstream-attribution
  row, the notification-icon path) or the restored notification drawable. No
  feature code was removed, simplified or replaced.
- `scripts/`, `gradle/`, `.github/` and `composeApp/build.gradle.kts` carry no
  missing upstream file; the path differences are the Linux packaging renames
  (`nuvio-*` → `streambridge-*`).
- The player is untouched: libmpv is still the desktop engine, with the vendored
  `com.nuvio.engine.*` and `androidx.media3.common.NuvioEngineConfig` contracts
  pinned by the audit.

## Changes made after the port landed

The port itself is the single import commit; the work below followed it and is
part of the same pull request.

| File | Why |
| --- | --- |
| `composeApp/src/{androidMain,desktopMain,desktopTest,androidHostTest}/**/p2p/*.kt` | Restored the `com.nuvio.engine.*` type names the prebuilt engine binaries actually export. |
| `composeApp/src/androidMain/**/StreamBridgeExoPlayerPerformanceHelper.kt` | Restored `androidx.media3.common.NuvioEngineConfig`, the real provider in `lib-common-release.aar`. |
| `iosApp/iosApp/AppIconBridge.m` | Renamed the exported C symbols to match `AppIconBridge.h` and the Kotlin cinterop. |
| `settings.gradle.kts` | `rootProject.name` back to `Nuvio` so generated resource accessors resolve. |
| `composeApp/build.gradle.kts` | Only register `local.properties` as a task input when it exists. |
| `composeApp/libs/test.yml` | Deleted (9-byte junk file, unreferenced). |
| `scripts/rebrand/apply_rebrand.py` | Added the binary-contract symbol list and UTF-8-correct reads. |
| `scripts/rebrand/verify_resources.py` | New: static check that every generated resource accessor resolves. |
| `scripts/ci/annotate-build-failure.sh` | New: turns Gradle/CMake output into check-run annotations. |
| `.github/workflows/desktop-build-verify.yml` | New: per-platform compile, package, and headless smoke verification. |
| `composeApp/src/androidMain/res/drawable/ic_notification_small.xml` | Restored from the baseline; three Android notification call sites reference it and it had been dropped. |
| `composeApp/build.gradle.kts` | Defaulted the backend configuration to the public client configuration the upstream app ships, so a build with no `local.properties` is not pointed at `https://localhost`. |
| `desktopSentry/build.gradle.kts` | Source-bundle upload is skipped when StreamBridge has no Sentry credentials instead of failing the build; the org/project come from StreamBridge variables rather than the upstream account. |
| `scripts/linux/configure-desktop-runtime.sh` | No secret is mandatory any more; the script reports what is configured by name only. |
| `scripts/linux/verify-linux-deb.sh` | Accepts jpackage's `StreamBridge <email>` Maintainer form while still rejecting a different name or address. |
| `.github/workflows/desktop-release.yml` | Removed the leftover strict secret blocks, added dispatch-input defaults for push runs, and gated release creation on `workflow_dispatch`. |
| `.github/workflows/recover-runtime-payloads.yml` | New: recovers and verifies the Git LFS runtime payloads through the batch API. |

