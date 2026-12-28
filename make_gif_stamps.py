from pathlib import Path
from PIL import Image, ImageDraw, ImageSequence

INPUT_DIR = Path("gifs_raw")
OUTPUT_DIR = Path("gifs_stamps")
OUTPUT_DIR.mkdir(exist_ok=True)

BORDER = 24
TOOTH_H = 10
TOOTH_STEP = 18
PAPER_COLOR = (247, 243, 232, 255)

def make_zigzag_mask(w, h):
    nx = max(4, round(w / TOOTH_STEP))
    ny = max(4, round(h / TOOTH_STEP))
    sx, sy = w / nx, h / ny

    pts = []
    for i in range(nx):
        pts.append((i * sx, 0))
        pts.append(((i + 0.5) * sx, TOOTH_H))
    for i in range(ny):
        pts.append((w, i * sy))
        pts.append((w - TOOTH_H, (i + 0.5) * sy))
    for i in range(nx):
        pts.append((w - i * sx, h))
        pts.append((w - (i + 0.5) * sx, h - TOOTH_H))
    for i in range(ny):
        pts.append((0, h - i * sy))
        pts.append((TOOTH_H, h - (i + 0.5) * sy))

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    return mask

def rgba_to_gif_frame(im):
    alpha = im.getchannel("A")
    p = im.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=255)
    transparent = Image.eval(alpha, lambda a: 255 if a <= 128 else 0)
    p.paste(255, transparent)
    return p

for path in INPUT_DIR.iterdir():
    if path.suffix.lower() != ".gif":
        continue

    img = Image.open(path)
    w, h = img.width + BORDER * 2, img.height + BORDER * 2
    mask = make_zigzag_mask(w, h)

    frames = []
    durations = []

    for raw_frame in ImageSequence.Iterator(img):
        frame = raw_frame.convert("RGBA")
        paper = Image.new("RGBA", (w, h), PAPER_COLOR)
        paper.paste(frame, (BORDER, BORDER), frame)

        stamp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        stamp.paste(paper, (0, 0), mask)

        frames.append(rgba_to_gif_frame(stamp))
        durations.append(raw_frame.info.get("duration", 100))

    out = OUTPUT_DIR / path.name
    frames[0].save(
        out,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=img.info.get("loop", 0),
        transparency=255,
        disposal=2,
    )
    print(f"Готово: {out}")