# StreamBridge brand assets

Everything the desktop app shows as its identity is derived from the three
canonical marks in [`branding/`](../../branding) by
`scripts/branding/generate_streambridge_assets.py`.

```bash
python3 scripts/branding/generate_streambridge_assets.py
```

The script rewrites, in place, every placement the upstream tree already had:

| Placement | Files |
| --- | --- |
| Compose in-app art | `composeApp/src/commonMain/composeResources/drawable/app_icon_*.png`, `app_logo_wordmark*.png` |
| Window + installer icons | `composeApp/src/desktopMain/resources/icons/streambridge-app-icon-transparent.{png,ico,icns}` and the per-colorway `app-icon-*-transparent.*` |
| Android launcher | `composeApp/src/androidMain/res/mipmap-*/ic_launcher*.webp`, `drawable-nodpi/ic_splash_logo*.webp`, `drawable-*/ic_notification_small.png` |
| iOS app icons | `iosApp/iosApp/Assets.xcassets/AppIcon*.appiconset/app-icon-1024.png` |

File names, canvas sizes, colourway names, and aspect ratios are kept identical to
upstream, so no code outside this generator depends on the rebrand.

Requirements: Python 3.11+, Pillow, NumPy. The wordmark is set in **Manrope**
(SIL Open Font License 1.1, `branding/fonts/OFL-Manrope.txt`).
