#!/usr/bin/env python3
"""Generate every StreamBridge brand asset from the canonical marks in ``branding/``.

The upstream project ships one set of icon/wordmark files per placement (Compose
resources, Android launcher mipmaps and splash drawables, iOS app icon sets,
desktop window/installer icons).  StreamBridge keeps the exact same file names and
geometry so that the upstream code that references them needs no changes; only
the artwork behind those names is replaced here.

Inputs (checked in, never modified by this script):

    branding/streambridge-mark-transparent.png   1024x1024 RGBA glyph, no plate
    branding/streambridge-launcher-1024.png      1024x1024 RGB launcher plate
    branding/fonts/Manrope-VariableFont.ttf      SIL OFL 1.1, for the wordmark

Outputs are byte-for-byte reproducible for a given Pillow/FreeType build, so the
script can be re-run after a brand refresh instead of hand-editing binaries.

Usage:  python3 scripts/branding/generate_streambridge_assets.py
"""

from __future__ import annotations

import colorsys
import io
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BRANDING = ROOT / "branding"
MARK_SOURCE = BRANDING / "streambridge-mark-transparent.png"
LAUNCHER_SOURCE = BRANDING / "streambridge-launcher-1024.png"
WORDMARK_FONT = BRANDING / "fonts" / "Manrope-VariableFont.ttf"

COMPOSE_DRAWABLE = ROOT / "composeApp/src/commonMain/composeResources/drawable"
DESKTOP_ICONS = ROOT / "composeApp/src/desktopMain/resources/icons"
ANDROID_RES = ROOT / "composeApp/src/androidMain/res"
IOS_ASSETS = ROOT / "iosApp/iosApp/Assets.xcassets"
ANDROID_NOTIFICATION = ANDROID_RES / "drawable/ic_notification_small.xml"

# The desktop app icon file names are referenced from composeApp/build.gradle.kts.
DESKTOP_MAIN_ICON = "streambridge-app-icon-transparent"

# Matches the upstream wordmark canvas: 1085x344 with the 344px glyph flush to
# the left edge and the wordmark centred in the remaining width.
WORDMARK_CANVAS = (1085, 344)

# Colorways kept at parity with the upstream set.  Each entry is the gradient the
# launcher plate is tinted with; the "original" colorway uses the shipped launcher
# artwork unchanged.
COLORWAYS = {
    "original": None,            # shipped launcher artwork, unmodified
    "arctic_blue": ("#7BE7FF", "#2F7BFF"),
    "emerald": ("#5CF0B0", "#0FA98A"),
    "rose_gold": ("#FFC0A8", "#E0728A"),
    "copper": ("#FFD9A0", "#C4703A"),
    "graphite": ("#E8ECF2", "#7C8794"),
}
GOLD_COLORWAY = ("#FFE9A8", "#E0A93B")  # AppTheme.GOLD wordmark only

ICON_SHORTLIST = ["original", "arctic_blue", "emerald", "rose_gold", "copper", "graphite"]

ANDROID_DENSITIES = {
    "mdpi": 48,
    "hdpi": 72,
    "xhdpi": 96,
    "xxhdpi": 144,
    "xxxhdpi": 192,
}
ADAPTIVE_FOREGROUND_DP = 108  # 108dp adaptive icon layer, 432px at xxxhdpi
MONOCHROME_DP = 108


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #

def _hex(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _load_mark() -> Image.Image:
    """The transparent B glyph, autocropped and kept square."""
    mark = Image.open(MARK_SOURCE).convert("RGBA")
    bbox = mark.getchannel("A").getbbox()
    if bbox is not None:
        mark = mark.crop(bbox)
    side = max(mark.size)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.alpha_composite(mark, ((side - mark.width) // 2, (side - mark.height) // 2))
    return canvas


def _glyph_inside(cell: int, fill_ratio: float) -> Image.Image:
    """The glyph fitted into ``cell`` x ``cell`` occupying ``fill_ratio`` of it."""
    mark = _load_mark()
    target = max(1, int(round(cell * fill_ratio)))
    scaled = mark.resize((target, target), Image.LANCZOS)
    canvas = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    canvas.alpha_composite(scaled, ((cell - target) // 2, (cell - target) // 2))
    return canvas


def _gradient(size: tuple[int, int], start: str, end: str) -> Image.Image:
    width, height = size
    top = np.array(_hex(start), dtype=np.float32)
    bottom = np.array(_hex(end), dtype=np.float32)
    # Diagonal ramp, matching the shipped launcher's top-left to bottom-right light.
    ramp = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :] * 0.55
    ramp = ramp + np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None] * 0.45
    pixels = top[None, None, :] * (1.0 - ramp[:, :, None]) + bottom[None, None, :] * ramp[:, :, None]
    return Image.fromarray(pixels.clip(0, 255).astype(np.uint8), "RGB")


def _plate(size: int, colorway: str) -> Image.Image:
    """Launcher plate: the shipped artwork, or the artwork tinted for colorways.

    The shipped plate is used for ``original`` so that no resampling of the
    source art happens.  Other colorways preserve the shipped plate's luminance
    and swap its chroma for the colorway's gradient, which keeps the highlight,
    the bevel and the inner well intact.
    """
    source = Image.open(LAUNCHER_SOURCE).convert("RGB")
    if source.size != (size, size):
        source = source.resize((size, size), Image.LANCZOS)
    gradient = COLORWAYS[colorway]
    if gradient is None:
        return source

    base = np.asarray(source).astype(np.float32) / 255.0
    lum = (base[:, :, 0] * 0.2126 + base[:, :, 1] * 0.7152 + base[:, :, 2] * 0.0722)
    tint = np.asarray(_gradient((size, size), *gradient)).astype(np.float32) / 255.0
    # Preserve the source's own shading: scale the tint by the plate luminance
    # normalised around the source's mean, like a multiply blend with a lift.
    mean = float(lum.mean()) or 0.5
    shaded = tint * (0.45 + 0.85 * (lum / mean))[:, :, None]
    return Image.fromarray((shaded.clip(0.0, 1.0) * 255.0).astype(np.uint8), "RGB")


def _wordmark_lockup(colorway: str, canvas: tuple[int, int], glyph_height: int) -> Image.Image:
    """Glyph + "StreamBridge" wordmark on a transparent canvas.

    The layout copies the upstream lockup: the glyph sits flush left and the
    wordmark is centred on the canvas midline in the remaining width.  The
    upstream canvas (1085x344) is kept so every call site that sizes the lockup
    by height lays out identically to the upstream artwork.
    """
    width, height = canvas
    glyph_target = int(round(glyph_height * 0.88))
    glyph = _glyph_inside(glyph_target, 1.0)

    gap = int(round(width * 0.035))
    available = width - glyph.width - gap

    def fit(font_size: int) -> ImageFont.FreeTypeFont:
        font = ImageFont.truetype(str(WORDMARK_FONT), font_size)
        font.set_variation_by_name("SemiBold")
        return font

    font_size = int(round(glyph_target * 0.62))
    font = fit(font_size)
    measure = ImageDraw.Draw(Image.new("L", (1, 1))).textlength
    while measure("StreamBridge", font=font) > available and font_size > 8:
        font_size -= 2
        font = fit(font_size)

    text_width = int(round(font.getlength("StreamBridge")))
    layer = Image.new("RGBA", canvas, (0, 0, 0, 0))
    layer.alpha_composite(glyph, (0, (height - glyph.height) // 2))
    draw = ImageDraw.Draw(layer)
    draw.text(
        (glyph.width + gap + max(0, (available - text_width) // 2), height // 2),
        "StreamBridge",
        font=font,
        fill=(255, 255, 255, 255),
        anchor="lm",
    )
    return layer


def _write(image: Image.Image, path: Path, optimize: bool = True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, optimize=optimize)


def _write_webp(image: Image.Image, path: Path, quality: int = 92) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="WEBP", quality=quality, method=6)


def _png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


# --------------------------------------------------------------------------- #
# ICO / ICNS writers (no extra dependencies; sizes match upstream containers)
# --------------------------------------------------------------------------- #

ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]
ICNS_SIZES = [
    (b"icp4", 16),
    (b"icp5", 32),
    (b"icp6", 64),
    (b"ic07", 128),
    (b"ic08", 256),
    (b"ic09", 512),
    (b"ic10", 1024),
    (b"ic11", 32),
    (b"ic12", 64),
    (b"ic13", 256),
    (b"ic14", 512),
]


def write_ico(source: Image.Image, path: Path) -> None:
    icons = [source.resize((s, s), Image.LANCZOS).convert("RGBA") for s in ICO_SIZES]
    icons[-1].save(path, format="ICO", sizes=[(s, s) for s in ICO_SIZES], append_images=icons[:-1])


def write_icns(source: Image.Image, path: Path) -> None:
    chunks = bytearray()
    for kind, size in ICNS_SIZES:
        data = _png_bytes(source.resize((size, size), Image.LANCZOS).convert("RGBA"))
        chunks += kind + len(data).to_bytes(4, "big") + data
    toc_entries = bytearray()
    offset = 8
    for kind, size in ICNS_SIZES:
        data = _png_bytes(source.resize((size, size), Image.LANCZOS).convert("RGBA"))
        toc_entries += kind + (len(data) + 8).to_bytes(4, "big") + offset.to_bytes(4, "big")
        offset += len(data) + 8
    toc = b"TOC " + (8 + len(toc_entries)).to_bytes(4, "big") + bytes(toc_entries)
    payload = toc + chunks
    path.write_bytes(b"icns" + (8 + len(payload)).to_bytes(4, "big") + payload)


# --------------------------------------------------------------------------- #
# outputs
# --------------------------------------------------------------------------- #

def generate_compose_resources() -> None:
    # 256px in-app previews (full plate for RGB, glyph-only for the transparent set).
    for colorway in COLORWAYS:
        plate = _plate(256, colorway)
        _write(plate, COMPOSE_DRAWABLE / f"app_icon_{colorway}.png")
        transparent = _glyph_inside(256, 0.86)
        _write(transparent, COMPOSE_DRAWABLE / f"app_icon_{colorway}_transparent.png")

    # Wordmarks consumed by AppBrandWordmark / AppIconResources.
    _write(_wordmark_lockup("original", WORDMARK_CANVAS, 344), COMPOSE_DRAWABLE / "app_logo_wordmark.png")
    for colorway in COLORWAYS:
        _write(
            _wordmark_lockup(colorway, WORDMARK_CANVAS, 344),
            COMPOSE_DRAWABLE / f"app_logo_wordmark_{colorway}.png",
        )
    _write(_wordmark_lockup("gold", WORDMARK_CANVAS, 344), COMPOSE_DRAWABLE / "app_logo_wordmark_gold.png")


def generate_desktop_icons() -> None:
    launcher = Image.open(LAUNCHER_SOURCE).convert("RGBA").resize((1024, 1024), Image.LANCZOS)
    _write(launcher.convert("RGB"), DESKTOP_ICONS / f"{DESKTOP_MAIN_ICON}.png")
    write_ico(launcher, DESKTOP_ICONS / f"{DESKTOP_MAIN_ICON}.ico")
    write_icns(launcher, DESKTOP_ICONS / f"{DESKTOP_MAIN_ICON}.icns")

    # Per-colorway window icons (resources/icons/app-icon-<key>-transparent.*).
    for colorway in ICON_SHORTLIST:
        glyph = _glyph_inside(512, 0.96)
        if colorway != "original":
            glyph = _tinted_glyph(colorway, 512)
        _write(glyph, DESKTOP_ICONS / f"app-icon-{colorway}-transparent.png")
        write_ico(glyph, DESKTOP_ICONS / f"app-icon-{colorway}-transparent.ico")
        write_icns(glyph, DESKTOP_ICONS / f"app-icon-{colorway}-transparent.icns")


def _tinted_glyph(colorway: str, size: int) -> Image.Image:
    glyph = _glyph_inside(size, 0.96)
    tint = _plate(size, colorway).convert("RGBA")
    tint.putalpha(glyph.getchannel("A"))
    # Keep the glyph's own highlights: blend the tint onto the source glyph.
    return Image.alpha_composite(tint, glyph.point(lambda v: v))


def generate_android() -> None:
    launcher = Image.open(LAUNCHER_SOURCE).convert("RGBA")
    for density, size in ANDROID_DENSITIES.items():
        legacy = launcher.resize((size, size), Image.LANCZOS).convert("RGB")
        legacy.save(ANDROID_RES / f"mipmap-{density}/ic_launcher.webp", format="WEBP", quality=95, method=6)
        rounded = _round_legacy(launcher, size)
        rounded.convert("RGBA").save(
            ANDROID_RES / f"mipmap-{density}/ic_launcher_round.webp", format="WEBP", quality=95, method=6
        )
        foreground_px = int(round(size * ADAPTIVE_FOREGROUND_DP / 48))
        foreground = _glyph_inside(foreground_px, 0.62)
        foreground.save(
            ANDROID_RES / f"mipmap-{density}/ic_launcher_foreground.webp", format="WEBP", quality=95, method=6
        )
        mono_px = int(round(size * MONOCHROME_DP / 48))
        mono = _monochrome(_glyph_inside(mono_px, 0.62))
        mono.save(
            ANDROID_RES / f"mipmap-{density}/ic_launcher_monochrome.webp", format="WEBP", quality=95, method=6
        )
        for colorway in ICON_SHORTLIST:
            if colorway == "original":
                continue
            plate = _plate(size, colorway).convert("RGB")
            plate.save(
                ANDROID_RES / f"mipmap-{density}/ic_launcher_{colorway}.webp",
                format="WEBP",
                quality=95,
                method=6,
            )
            tinted = _tinted_glyph(colorway, foreground_px)
            tinted.save(
                ANDROID_RES / f"mipmap-{density}/ic_launcher_{colorway}_foreground.webp",
                format="WEBP",
                quality=95,
                method=6,
            )

    # Android 12 splash icons (1080px canvas, glyph centred).
    splash = _glyph_inside(1080, 0.52)
    _write_webp(splash, ANDROID_RES / "drawable-nodpi/ic_splash_logo.webp")
    for colorway in ICON_SHORTLIST:
        if colorway == "original":
            continue
        _write_webp(_tinted_glyph(colorway, 1080), ANDROID_RES / f"drawable-nodpi/ic_splash_logo_{colorway}.webp")


def _round_legacy(launcher: Image.Image, size: int) -> Image.Image:
    plate = launcher.resize((size, size), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    plate.putalpha(mask.resize((size, size), Image.LANCZOS))
    return plate


def _monochrome(glyph: Image.Image) -> Image.Image:
    solid = Image.new("RGBA", glyph.size, (255, 255, 255, 0))
    solid.putalpha(glyph.getchannel("A"))
    return solid


def generate_ios() -> None:
    launcher = Image.open(LAUNCHER_SOURCE).convert("RGB")
    _write(launcher, IOS_ASSETS / "AppIcon.appiconset/app-icon-1024.png")
    for colorway in ICON_SHORTLIST:
        if colorway == "original":
            continue
        name = "".join(part.capitalize() for part in colorway.split("_"))
        _write(_plate(1024, colorway), IOS_ASSETS / f"AppIcon{name}.appiconset/app-icon-1024.png")


def main() -> None:
    generate_compose_resources()
    generate_desktop_icons()
    generate_android()
    generate_ios()
    print("StreamBridge brand assets regenerated.")


if __name__ == "__main__":
    main()
