#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 24 格静态总览与 24 格动图预览。"""

import argparse
import re
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("缺少 Pillow，请先执行: python -m pip install pillow", file=sys.stderr)
    sys.exit(2)


def load_font(size):
    for p in (
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/arphic/uming.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def sticker_files(root: Path):
    files = [p for p in root.glob("*.gif") if re.match(r"^\d{2}_.+\.gif$", p.name, re.I)]
    return sorted(files, key=lambda p: int(p.name[:2]))


def word_of(path: Path):
    m = re.match(r"^\d{2}_(.+)\.gif$", path.name, re.I)
    return m.group(1) if m else path.stem


def flatten(im, size, bg=(255, 255, 255, 255)):
    im = im.convert("RGBA")
    canvas = Image.new("RGBA", im.size, bg)
    canvas.alpha_composite(im)
    return canvas.convert("RGB").resize((size, size), Image.LANCZOS)


def make_static(files, out, cell=250, cols=6):
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * cell), (245, 247, 250))
    draw = ImageDraw.Draw(sheet)
    font = load_font(max(14, cell // 14))
    for i, p in enumerate(files):
        im = Image.open(p)
        thumb = flatten(im, cell - 12)
        x = (i % cols) * cell + 6
        y = (i // cols) * cell + 6
        sheet.paste(thumb, (x, y))
        label = f"{p.name[:2]} {word_of(p)}"
        draw.rectangle([x, y + cell - 34, x + cell - 12, y + cell - 12], fill=(255, 255, 255))
        draw.text((x + 4, y + cell - 32), label, font=font, fill=(20, 28, 40))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, "PNG")
    print(f"静态总览: {out} ({sheet.width}x{sheet.height})")


def make_animated(files, out, cell=180, cols=6, duration=80):
    rows = (len(files) + cols - 1) // cols
    width, height = cols * cell, rows * cell
    images = [Image.open(p) for p in files]
    max_frames = max(getattr(im, "n_frames", 1) for im in images)
    frames = []
    font = load_font(max(12, cell // 12))
    for t in range(max_frames):
        canvas = Image.new("RGBA", (width, height), (245, 247, 250, 255))
        draw = ImageDraw.Draw(canvas)
        for i, im in enumerate(images):
            n = getattr(im, "n_frames", 1)
            im.seek(t % n)
            thumb = flatten(im, cell - 10)
            x = (i % cols) * cell + 5
            y = (i // cols) * cell + 5
            canvas.paste(thumb, (x, y))
            draw.text((x + 4, y + 4), f"{i + 1:02d}", font=font, fill=(20, 28, 40, 220))
        palette = getattr(getattr(Image, "Palette", None), "ADAPTIVE", None)
        if palette is not None:
            frames.append(canvas.convert("P", palette=palette, colors=128))
        else:
            frames.append(canvas.convert("P", colors=128))
    out.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=duration, loop=0, optimize=True, disposal=2)
    print(f"动图预览: {out} ({width}x{height}, {len(frames)} 帧, {out.stat().st_size / 1024:.0f}KB)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack-dir", required=True)
    ap.add_argument("--outdir", default="")
    ap.add_argument("--cell", type=int, default=250)
    ap.add_argument("--animated", action="store_true")
    ap.add_argument("--anim-cell", type=int, default=180)
    args = ap.parse_args()

    root = Path(args.pack_dir).expanduser().resolve()
    files = sticker_files(root)
    if not files:
        print("没有找到 01_词.gif … 24_词.gif", file=sys.stderr)
        return 2
    outdir = Path(args.outdir).expanduser().resolve() if args.outdir else root / "预览"
    make_static(files, outdir / "24格总览.png", cell=args.cell)
    if args.animated:
        make_animated(files, outdir / "24格动图预览.gif", cell=args.anim_cell)
    return 0


if __name__ == "__main__":
    sys.exit(main())
