from pathlib import Path
from PIL import Image, ImageDraw, ImageSequence

INPUT_DIR = Path("gifs_raw")
OUTPUT_DIR = Path("gifs_stamps")
OUTPUT_DIR.mkdir(exist_ok=True)

MAX_WIDTH = 280
BORDER = 14
TOOTH_H = 7
TOOTH_STEP = 14
FRAME_STEP = 2
COLORS = 255
PAPER_COLOR = (247, 243, 232, 255)
OUTLINE_COLOR = (20, 20, 20, 255)
OUTLINE_W = 2
PAD = 2

def make_zigzag_points(w, h):
    inner_w = w - PAD * 2
    inner_h = h - PAD * 2
    nx = max(4, round(inner_w / TOOTH_STEP))
    ny = max(4, round(inner_h / TOOTH_STEP))
    sx, sy = inner_w / nx, inner_h / ny

    pts = []
    for i in range(nx):
        pts.append((PAD + i * sx, PAD))
        pts.append((PAD + (i + 0.5) * sx, PAD + TOOTH_H))
    for i in range(ny):
        pts.append((w - PAD, PAD + i * sy))
        pts.append((w - PAD - TOOTH_H, PAD + (i + 0.5) * sy))
    for i in range(nx):
        pts.append((w - PAD - i * sx, h - PAD))
        pts.append((w - PAD - (i + 0.5) * sx, h - PAD - TOOTH_H))
    for i in range(ny):
        pts.append((PAD, h - PAD - i * sy))
        pts.append((PAD + TOOTH_H, h - PAD - (i + 0.5) * sy))
    return pts

def rgba_to_gif_frame(im):
    alpha = im.getchannel("A")
    p = im.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=COLORS)
    transparent = Image.eval(alpha, lambda a: 255 if a <= 128 else 0)
    p.paste(255, transparent)
    return p

for path in INPUT_DIR.iterdir():
    if path.suffix.lower() != ".gif":
        continue

    img = Image.open(path)
    orig_w, orig_h = img.size
    if orig_w > MAX_WIDTH:
        new_w = MAX_WIDTH
        new_h = max(1, round(orig_h * MAX_WIDTH / orig_w))
    else:
        new_w, new_h = orig_w, orig_h

    w, h = new_w + (BORDER + PAD) * 2, new_h + (BORDER + PAD) * 2
    pts = make_zigzag_points(w, h)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)

    frames = []
    durations = []

    for i, raw_frame in enumerate(ImageSequence.Iterator(img)):
        dur = raw_frame.info.get("duration", 100)
        if i % FRAME_STEP != 0:
            durations[-1] += dur
            continue

        frame = raw_frame.convert("RGBA")
        if (new_w, new_h) != (orig_w, orig_h):
            frame = frame.resize((new_w, new_h), Image.LANCZOS)

        paper = Image.new("RGBA", (w, h), PAPER_COLOR)
        paper.paste(frame, (BORDER + PAD, BORDER + PAD), frame)

        stamp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        stamp.paste(paper, (0, 0), mask)
        ImageDraw.Draw(stamp).line(pts + [pts[0]], fill=OUTLINE_COLOR, width=OUTLINE_W)

        frames.append(rgba_to_gif_frame(stamp))
        durations.append(max(20, dur))

    out = OUTPUT_DIR / path.name
    frames[0].save(
        out,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=img.info.get("loop", 0),
        transparency=255,
        disposal=2,
        optimize=True,
    )
    print(f"Готово: {out}")