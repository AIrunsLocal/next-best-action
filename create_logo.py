"""Generate Surface Copilot+ PC logo for the demo header."""

from PIL import Image, ImageDraw, ImageFont
import os


def _font(size, bold=False):
    names = (
        ["arialbd.ttf", "segoeui.ttf", "segoeuib.ttf"] if bold
        else ["arial.ttf", "segoeui.ttf"]
    )
    for name in names:
        for prefix in ["", "C:/Windows/Fonts/"]:
            try:
                return ImageFont.truetype(prefix + name, size)
            except (IOError, OSError):
                continue
    return ImageFont.load_default()


def create_surface_logo(output_path):
    """Create a Surface Copilot+ PC branded logo image."""
    W, H = 320, 80
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Microsoft-style 4-square logo
    sq = 14
    gap = 3
    lx, ly = 10, 14
    colors = [(243, 83, 37), (129, 188, 6), (5, 166, 240), (255, 186, 8)]  # MS colors
    positions = [(0, 0), (1, 0), (0, 1), (1, 1)]
    for (gx, gy), color in zip(positions, colors):
        x0 = lx + gx * (sq + gap)
        y0 = ly + gy * (sq + gap)
        draw.rectangle([x0, y0, x0 + sq, y0 + sq], fill=color)

    # "Surface" text
    font_surface = _font(22, bold=True)
    draw.text((52, 8), "Surface", fill=(50, 50, 50, 255), font=font_surface)

    # "Copilot+ PC" text below
    font_copilot = _font(16, bold=False)
    draw.text((52, 36), "Copilot+ PC", fill=(100, 100, 100, 255), font=font_copilot)

    # Small sparkle/star icon next to Copilot+
    sx, sy = 168, 38
    star_color = (100, 100, 100, 255)
    draw.polygon([(sx, sy - 6), (sx + 2, sy - 2), (sx + 6, sy),
                  (sx + 2, sy + 2), (sx, sy + 6), (sx - 2, sy + 2),
                  (sx - 6, sy), (sx - 2, sy - 2)], fill=star_color)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.save(output_path)
    print(f"  ✓ Logo saved: {output_path}")
    return output_path


if __name__ == "__main__":
    create_surface_logo(os.path.join(os.path.dirname(__file__), "assets", "surface_logo.png"))
