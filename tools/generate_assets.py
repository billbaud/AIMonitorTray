from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw


def make_icon_image(size: int) -> Image.Image:
    """Square icon: dark-green circle with white inner ring."""
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    pad = max(3, size // 10)
    inner = max(2, size // 3)
    outline = max(1, size // 32)
    ring = max(2, size // 14)

    draw.ellipse(
        (pad, pad, size - pad, size - pad),
        fill="#2d7a5c",
        outline=(0, 0, 0, 180),
        width=outline,
    )
    draw.ellipse(
        (inner, inner, size - inner, size - inner),
        outline=(255, 255, 255, 220),
        width=ring,
    )
    return image


def make_wide_icon_image(width: int, height: int) -> Image.Image:
    """Wide rectangular icon: square icon centred in the rectangle."""
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    sq = make_icon_image(height)
    x = (width - height) // 2
    image.paste(sq, (x, 0), sq)
    return image


# ---------------------------------------------------------------------------
# Scale definitions
# ---------------------------------------------------------------------------

# (scale_suffix, multiplier)  — suffix "" means the 100 % base image
SCALES: list[tuple[str, float]] = [
    ("", 1.0),
    (".scale-125", 1.25),
    (".scale-150", 1.50),
    (".scale-200", 2.00),
    (".scale-400", 4.00),
]

# Square assets: (asset_name, base_size_px)
SQUARE_ASSETS: list[tuple[str, int]] = [
    ("Square44x44Logo", 44),
    ("Square150x150Logo", 150),
    ("Square310x310Logo", 310),
    ("StoreLogo", 50),
]

# Wide assets: (asset_name, base_width_px, base_height_px)
WIDE_ASSETS: list[tuple[str, int, int]] = [
    ("Wide310x150Logo", 310, 150),
    ("SplashScreen", 620, 300),
]


def main() -> None:
    root = Path(__file__).resolve().parents[1]

    # ---- development assets (app icon for PyInstaller / tray) ----
    assets_dir = root / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    icon_256 = make_icon_image(256)
    icon_256.save(assets_dir / "app.png")
    icon_256.save(
        assets_dir / "app.ico",
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (256, 256)],
    )
    print(f"Dev assets written to {os.fspath(assets_dir)}")

    # ---- MSIX package assets (scale variants for Store submission) ----
    msix_assets_dir = root / "packaging" / "msix" / "Assets"
    msix_assets_dir.mkdir(parents=True, exist_ok=True)

    # Square / StoreLogo scale variants
    for asset_name, base_size in SQUARE_ASSETS:
        for suffix, multiplier in SCALES:
            px = round(base_size * multiplier)
            img = make_icon_image(px)
            filename = f"{asset_name}{suffix}.png"
            img.save(msix_assets_dir / filename)

    # Wide scale variants
    for asset_name, base_w, base_h in WIDE_ASSETS:
        for suffix, multiplier in SCALES:
            w = round(base_w * multiplier)
            h = round(base_h * multiplier)
            img = make_wide_icon_image(w, h)
            filename = f"{asset_name}{suffix}.png"
            img.save(msix_assets_dir / filename)

    # Partner Center Store listing logo (300 × 300)
    store_300 = make_icon_image(300)
    store_300.save(msix_assets_dir / "StoreListingLogo.png")

    print(f"MSIX assets written to {os.fspath(msix_assets_dir)}")


if __name__ == "__main__":
    main()
