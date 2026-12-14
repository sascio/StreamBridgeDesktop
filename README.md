<div align="center">

  <img src="branding/streambridge-wordmark-1600.png" alt="StreamBridge" width="420" />

  <p>
    <strong>Your Media, Your Way</strong>
  </p>

  <p>
    A free, open-source desktop media app for Windows, macOS, and Linux.
    <br />
    Bring your own sources. StreamBridge turns them into a library with artwork, ratings, subtitles, and your place saved on every screen.
  </p>

  [GitHub releases](https://github.com/sascio/StreamBridgeDesktop/releases/latest) · [Mobile &amp; TV app](https://github.com/sascio/MyBridge) · [License](./LICENSE)

  <p>Made with ❤️ by Saif</p>

</div>

## ⚠️ Alpha Software - Slow Development - Testers Only

StreamBridge Desktop is currently in alpha and is intended only for testers. It is under development and is not suitable for daily use.

Expect breaking changes with every update. Features, settings, stored data, and compatibility may change or stop working without notice. Do not rely on this build as your primary media app, and report any issues you encounter during testing.

## About this repository

StreamBridge Desktop is a faithful port of the open-source [Nuvio Desktop](https://github.com/NuvioMedia/NuvioDesktop) project (GPL-3.0): same architecture, feature set, UI, layout, animations, and workflows. Only the product identity — application name, icon set, window title, package metadata, deep-link scheme, storage directories, and user-facing copy — has been changed.

- Upstream baseline: `NuvioMedia/NuvioDesktop@1ece6d7a` (branch `Dev`, release `0.1.39-alpha`)
- Branding-only change list: [`UPSTREAM-BASELINE.md`](./UPSTREAM-BASELINE.md)
- Upstream attribution and license notices: [`NOTICE`](./NOTICE)
- Re-sync with upstream: `./scripts/sync-upstream.sh` (dry-run by default)

Release CI is configured for Windows (x64), macOS (arm64/x86_64), and Linux (x86_64). Whether a given artefact has actually been built and smoke-tested is tracked in [`UPSTREAM-BASELINE.md`](./UPSTREAM-BASELINE.md#verification-status); a target is only listed there as verified once a build has succeeded. Android and iOS sources are present from upstream but are not part of the StreamBridge Desktop release; the StreamBridge mobile app lives in [`sascio/MyBridge`](https://github.com/sascio/MyBridge).

## Get StreamBridge Desktop

Download the latest build from [GitHub Releases](https://github.com/sascio/StreamBridgeDesktop/releases/latest).

- Windows: MSI installer
- macOS: DMG installer
- Linux: DEB, RPM, Flatpak, or AppImage

## Build from source

```bash
git clone https://github.com/sascio/StreamBridgeDesktop.git
cd StreamBridgeDesktop
```

### Requirements

- JDK 21 (the Gradle toolchain resolves it automatically)
- Android SDK for the Android targets; Xcode for the iOS targets
- Windows: Visual Studio C++ build tools (native player bridge)
- macOS: Xcode command line tools (native player bridge)
- Linux: Clang, GTK 3, and `libmpv` build dependencies

### Run the app

```bash
./gradlew :composeApp:run
```

On Windows PowerShell:

```powershell
.\gradlew.bat :composeApp:run
```

### Package the app

Build a release package for the current host:

```bash
./gradlew :composeApp:packageReleaseDistributionForCurrentOS
```

For platform-specific packaging:

Windows PowerShell:

```powershell
.\gradlew.bat :composeApp:packageReleaseMsi --rerun-tasks
```

macOS:

```bash
./scripts/build-macos-release-dmgs.sh --package-only
```

Linux:

```bash
./gradlew :composeApp:packageReleaseDeb
```

Release CI (`.github/workflows/desktop-release.yml`) produces
`StreamBridge-Desktop-{macOS,Windows-x64,Linux-x86_64}-<version>.*` artefacts.
Every repository secret is optional: without them the build is unsigned and uses
the compiled-in backend defaults. `STREAMBRIDGE_DESKTOP_LOCAL_PROPERTIES_BASE64`
overrides the backend and service credentials, and the macOS signing/notarization
values are only required when notarization is explicitly switched on. See
[`UPSTREAM-BASELINE.md`](./UPSTREAM-BASELINE.md#release-prerequisites).

The app is built with Kotlin Multiplatform and Compose Multiplatform.

## License

StreamBridge Desktop is distributed under the [GNU General Public License v3.0](./LICENSE), the same license as the upstream project. Upstream copyright notices are preserved in [`NOTICE`](./NOTICE).
