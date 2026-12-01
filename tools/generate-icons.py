#!/usr/bin/env python3
"""Regenerate Catatan Pengeluaran binary image assets at build time (CI).

Why this exists: the GitHub snapshot-push connector only accepts UTF-8 text
files, so PNGs cannot be pushed directly. This script draws every derived PNG
from scratch with Pillow primitives (no font, no external asset), so the
repository stays text-only and CI regenerates the images before the build.

Brand green is #0E7A4D (matches www/index.html and the adaptive-icon
background in android/app/src/main/res/values/ic_launcher_background.xml).
The glyph is a white wallet: rounded-rect body, a green fold bar, and a
green clasp circle.

Outputs (matching the layout Capacitor expects):
- android/app/src/main/res/mipmap-*/ic_launcher.png,
  ic_launcher_round.png (direct resize of the master icon)
- android/app/src/main/res/mipmap-*/ic_launcher_foreground.png
  (white wallet glyph extracted from the master icon, scaled so the glyph is
  57.4% of the canvas width and centred on transparency, matching the
  adaptive-icon foreground generated for the local build)
- android/app/src/main/res/drawable*/splash.png (green with a centred white
  wallet glyph, 11 sizes)

Requires: Pillow (pip install pillow). Run from the repo root.
"""

import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GREEN = (14, 122, 77, 255)  # #0E7A4D
WHITE = (255, 255, 255, 255)
TRANSPARENT = (0, 0, 0, 0)

MASTER_SIZE = 512

# density -> (launcher px, foreground px)
DENSITIES = {
    "mdpi": (48, 108),
    "hdpi": (72, 162),
    "xhdpi": (96, 216),
    "xxhdpi": (144, 324),
    "xxxhdpi": (192, 432),
}

# splash drawable dir -> (width, height)
SPLASHES = {
    "drawable": (480, 320),
    "drawable-land-hdpi": (800, 480),
    "drawable-land-mdpi": (480, 320),
    "drawable-land-xhdpi": (1280, 720),
    "drawable-land-xxhdpi": (1600, 960),
    "drawable-land-xxxhdpi": (1920, 1280),
    "drawable-port-hdpi": (480, 800),
    "drawable-port-mdpi": (320, 480),
    "drawable-port-xhdpi": (720, 1280),
    "drawable-port-xxhdpi": (960, 1600),
    "drawable-port-xxxhdpi": (1280, 1920),
}

FOREGROUND_SCALE = 0.574  # glyph width relative to the foreground canvas
SPLASH_GLYPH_SCALE = 0.45  # glyph width relative to the splash's short side


def draw_wallet(size, accent):
    """Draw the white wallet glyph on a transparent canvas of `size` px.

    `accent` is the colour of the fold bar and clasp circle (green on the
    master icon and splash, where they read as cut-outs on the white body).
    Returns the layer with the glyph drawn on it.
    """
    layer = Image.new("RGBA", (size, size), TRANSPARENT)
    d = ImageDraw.Draw(layer)
    s = size / 512.0

    def xy(x, y):
        return (round(x * s), round(y * s))

    # Wallet body: white rounded rectangle.
    d.rounded_rectangle(
        [xy(102, 169), xy(410, 343)], radius=round(30 * s), fill=WHITE
    )
    # Fold bar across the upper part of the body.
    d.rectangle([xy(122, 215), xy(390, 235)], fill=accent)
    # Clasp circle on the right side of the body.
    cx, cy = xy(358, 282)
    r = round(23 * s)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=accent)
    return layer


def extract_white(image):
    """Return an RGBA image holding only the pure-white pixels of `image`."""
    white = Image.new("RGBA", image.size, TRANSPARENT)
    px = image.load()
    wpx = white.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = px[x, y]
            if a == 255 and r == 255 and g == 255 and b == 255:
                wpx[x, y] = WHITE
    return white


def main() -> int:
    # Master icon: solid green canvas + wallet glyph.
    master = Image.new("RGBA", (MASTER_SIZE, MASTER_SIZE), GREEN)
    glyph = draw_wallet(MASTER_SIZE, GREEN)
    master.alpha_composite(glyph)

    res_dir = os.path.join(ROOT, "android", "app", "src", "main", "res")

    # Adaptive-icon foreground: the white wallet shape alone, centred.
    white = extract_white(master)
    glyph_only = white.crop(white.getchannel("A").getbbox())

    # Launcher icons.
    for density, (launcher_px, fg_px) in DENSITIES.items():
        d = os.path.join(res_dir, f"mipmap-{density}")
        os.makedirs(d, exist_ok=True)
        resized = master.resize((launcher_px, launcher_px), Image.LANCZOS)
        resized.save(os.path.join(d, "ic_launcher.png"))
        resized.save(os.path.join(d, "ic_launcher_round.png"))
        fg_w = max(1, round(fg_px * FOREGROUND_SCALE))
        fg_h = max(1, round(fg_w * glyph_only.height / glyph_only.width))
        fg = glyph_only.resize((fg_w, fg_h), Image.LANCZOS)
        canvas = Image.new("RGBA", (fg_px, fg_px), TRANSPARENT)
        canvas.paste(fg, ((fg_px - fg_w) // 2, (fg_px - fg_h) // 2), fg)
        canvas.save(os.path.join(d, "ic_launcher_foreground.png"))

    # Splash screens: green background + centred wallet glyph.
    for dirname, (w, h) in SPLASHES.items():
        d = os.path.join(res_dir, dirname)
        os.makedirs(d, exist_ok=True)
        splash = Image.new("RGBA", (w, h), GREEN)
        target_w = max(1, round(min(w, h) * SPLASH_GLYPH_SCALE))
        target_h = max(1, round(target_w * glyph_only.height / glyph_only.width))
        mark = glyph_only.resize((target_w, target_h), Image.LANCZOS)
        splash.paste(mark, ((w - target_w) // 2, (h - target_h) // 2), mark)
        splash.convert("RGB").save(os.path.join(d, "splash.png"))

    print(f"generated icons + splash for {len(DENSITIES)} densities, "
          f"{len(SPLASHES)} splash sizes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
