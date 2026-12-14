"""Generate the application icon in PNG, ICO and ICNS formats.

The icon is a rounded gradient tile with a white map pin and three CSV rows
below it: coordinates turning into a table.

Run from the repository root:

    python tools/generate_icon.py
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PACKAGE = ROOT / "src" / "coords_to_csv"
LINUX_PACKAGING = ROOT / "packaging" / "linux"

CANVAS = 2048
FINAL_SIZE = 1024
PACKAGE_SIZE = 256
TILE_RADIUS = 420

GRADIENT_START = (79, 70, 229)  # indigo-600
GRADIENT_END = (6, 182, 212)  # cyan-500
WHITE = (255, 255, 255, 245)
SHADOW = (15, 23, 42, 90)


def lerp(
    start: tuple[int, int, int],
    end: tuple[int, int, int],
    position: float,
) -> tuple[int, int, int]:
    """Linearly interpolate two RGB colors."""
    return tuple(round(a + (b - a) * position) for a, b in zip(start, end, strict=True))


def diagonal_gradient(size: int) -> Image.Image:
    """Build a top-left to bottom-right gradient."""
    small = 512
    gradient = Image.new("RGB", (small, small))
    pixels = gradient.load()
    for y in range(small):
        for x in range(small):
            pixels[x, y] = lerp(
                GRADIENT_START,
                GRADIENT_END,
                (x + y) / (2 * (small - 1)),
            )
    return gradient.resize((size, size), Image.Resampling.BICUBIC)


def rounded_mask(width: int, height: int, radius: int) -> Image.Image:
    """Build an anti-aliased rounded-rectangle mask."""
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, width - 1, height - 1],
        radius=radius,
        fill=255,
    )
    return mask


def pin_shape() -> tuple[list[tuple[float, float]], tuple[float, float, float]]:
    """Return the pin outline and its inner hole."""
    center_x = CANVAS / 2
    circle_center = (center_x, 760)
    circle_radius = 250
    tail_tip = (center_x, 1240)
    tail_half_width = 190

    outline: list[tuple[float, float]] = []
    for degree in range(160, 381, 4):
        radians = math.radians(degree)
        outline.append(
            (
                circle_center[0] + circle_radius * math.cos(radians),
                circle_center[1] + circle_radius * math.sin(radians),
            )
        )
    outline.append((center_x + tail_half_width, circle_center[1] + 70))
    outline.append(tail_tip)
    outline.append((center_x - tail_half_width, circle_center[1] + 70))
    return outline, (center_x, circle_center[1], 100)


def draw_pin(layer: Image.Image, offset: tuple[int, int] = (0, 0)) -> None:
    """Draw the pin on a transparent layer."""
    outline, hole = pin_shape()
    shifted = [(x + offset[0], y + offset[1]) for x, y in outline]
    draw = ImageDraw.Draw(layer)
    draw.polygon(shifted, fill=WHITE)
    draw.ellipse(
        [
            hole[0] - hole[2] + offset[0],
            hole[1] - hole[2] + offset[1],
            hole[0] + hole[2] + offset[0],
            hole[1] + hole[2] + offset[1],
        ],
        fill=(43, 126, 220, 255),
    )


def draw_table(layer: Image.Image) -> None:
    """Draw three rows of a CSV table below the pin."""
    draw = ImageDraw.Draw(layer)
    columns = 3
    cell_width = 160
    cell_height = 96
    gap_x = 30
    gap_y = 42
    total_width = columns * cell_width + (columns - 1) * gap_x
    start_x = (CANVAS - total_width) / 2
    start_y = 1370

    for row in range(3):
        for column in range(columns):
            left = start_x + column * (cell_width + gap_x)
            top = start_y + row * (cell_height + gap_y)
            draw.rounded_rectangle(
                [left, top, left + cell_width, top + cell_height],
                radius=24,
                fill=(255, 255, 255, 210),
            )


def build_icon() -> Image.Image:
    """Render the master icon at the supersampled canvas size."""
    background = diagonal_gradient(CANVAS)

    highlight = Image.new("RGBA", (CANVAS, CANVAS), (255, 255, 255, 0))
    highlight_draw = ImageDraw.Draw(highlight)
    highlight_draw.ellipse(
        [-CANVAS * 0.25, -CANVAS * 0.35, CANVAS * 0.75, CANVAS * 0.45],
        fill=(255, 255, 255, 46),
    )
    background = Image.alpha_composite(
        background.convert("RGBA"),
        highlight.filter(ImageFilter.GaussianBlur(80)),
    )

    shadow = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    draw_pin(shadow, offset=(0, 26))
    shadow = shadow.filter(ImageFilter.GaussianBlur(30))
    shadow_alpha = shadow.getchannel("A").point(lambda value: value * 90 // 255)
    shadow_color = Image.new("RGBA", (CANVAS, CANVAS), (15, 23, 42, 255))
    shadow_color.putalpha(shadow_alpha)
    background = Image.alpha_composite(background, shadow_color)

    content = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    draw_pin(content)
    draw_table(content)
    icon = Image.alpha_composite(background, content)

    icon.putalpha(rounded_mask(CANVAS, CANVAS, TILE_RADIUS))
    return icon.resize((FINAL_SIZE, FINAL_SIZE), Image.Resampling.LANCZOS)


def save_assets(icon: Image.Image) -> None:
    """Write every platform-specific icon file."""
    ASSETS.mkdir(parents=True, exist_ok=True)
    PACKAGE.mkdir(parents=True, exist_ok=True)
    LINUX_PACKAGING.mkdir(parents=True, exist_ok=True)

    icon.save(ASSETS / "icon.png", format="PNG", optimize=True)

    small = icon.resize((PACKAGE_SIZE, PACKAGE_SIZE), Image.Resampling.LANCZOS)
    small.save(ASSETS / "icon-256.png", format="PNG", optimize=True)
    small.save(PACKAGE / "icon.png", format="PNG", optimize=True)
    small.save(LINUX_PACKAGING / "coords-to-csv.png", format="PNG", optimize=True)

    icon.save(
        ASSETS / "icon.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    icon.save(ASSETS / "icon.icns", format="ICNS")

    print(f"Wrote icons to {ASSETS} and {PACKAGE}")


def main() -> None:
    """Generate the icon set."""
    save_assets(build_icon())


if __name__ == "__main__":
    main()
