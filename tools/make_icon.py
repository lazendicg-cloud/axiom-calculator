"""Generate Axiom's icon from a small Pillow drawing.

This is a build-time helper, not needed to run the calculator.
Run: python tools/make_icon.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


def vertical_gradient(size: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    image = Image.new("RGB", (size, size))
    pixels = image.load()
    for y in range(size):
        t = y / max(1, size - 1)
        color = tuple(round(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        for x in range(size):
            pixels[x, y] = color
    return image


def build_icon(size: int = 1024) -> Image.Image:
    scale = size / 1024
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    margin = round(52 * scale)
    radius = round(232 * scale)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (margin, margin, size - margin, size - margin), radius=radius, fill=255,
    )

    gradient = vertical_gradient(size, (255, 198, 137), (242, 146, 74)).convert("RGBA")
    image.alpha_composite(Image.composite(gradient, Image.new("RGBA", (size, size)), mask))

    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (margin + round(15 * scale), margin + round(15 * scale),
         size - margin - round(15 * scale), size - margin - round(15 * scale)),
        radius=radius - round(15 * scale),
        outline=(255, 232, 207, 140),
        width=max(1, round(7 * scale)),
    )

    font_path = Path(r"C:\Windows\Fonts\seguisb.ttf")
    if not font_path.exists():
        font_path = Path(r"C:\Windows\Fonts\arialbd.ttf")
    font = ImageFont.truetype(str(font_path), round(670 * scale))
    label = "A"
    box = draw.textbbox((0, 0), label, font=font)
    text_width = box[2] - box[0]
    text_height = box[3] - box[1]
    text_x = (size - text_width) / 2 - box[0]
    text_y = (size - text_height) / 2 - box[1] - round(8 * scale)
    draw.text((text_x, text_y), label, font=font, fill=(29, 19, 8, 255))

    dot_x, dot_y, dot_radius = round(760 * scale), round(265 * scale), round(55 * scale)
    draw.ellipse(
        (dot_x - dot_radius, dot_y - dot_radius, dot_x + dot_radius, dot_y + dot_radius),
        fill=(255, 249, 240, 255),
    )

    return image


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    high_resolution = build_icon(1024)
    preview = high_resolution.resize((512, 512), Image.Resampling.LANCZOS)
    preview.save(ASSETS / "axiom.png")
    icon = high_resolution.resize((256, 256), Image.Resampling.LANCZOS)
    icon.save(
        ASSETS / "axiom.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print("Wrote", ASSETS / "axiom.ico")
    print("Wrote", ASSETS / "axiom.png")


if __name__ == "__main__":
    main()
