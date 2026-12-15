"""Render the same folded F at tray, window and installer sizes."""
from PIL import Image, ImageDraw


def mark(size, recording=False):
    scale = max(8, (size + 63) // 64)
    side = 64 * scale
    image = Image.new("RGBA", (side, side))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, side - 1, side - 1), 18 * scale,
                           fill="#bb2336" if recording else "#ff653b")
    if recording:
        draw.rounded_rectangle(tuple(n * scale for n in (18, 18, 46, 46)), 5 * scale, fill="white")
    else:
        for color, points in [
            ("#fff9ec", (12,51,23,17,25,14,29,13,55,13,45,24,31,24,29,30,45,30,35,41,25,41,22,51)),
            ("#482444", (28,51,46,32,39,51)),
        ]:
            draw.polygon([n * scale for n in points], fill=color)
    return image.resize((size, size), Image.Resampling.LANCZOS)
