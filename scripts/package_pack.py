#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把标准化的 24 枚 GIF + 三件套打成微信表情包交付目录与 zip。"""

import argparse
import json
import re
import shutil
import sys
import zipfile
from datetime import date
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("缺少 Pillow，请先执行: python -m pip install pillow", file=sys.stderr)
    sys.exit(2)

from make_contact_sheet import make_static, make_animated, sticker_files, word_of


def find_one(folder: Path, keywords, suffixes):
    if not folder.is_dir():
        return None
    for p in sorted(folder.iterdir()):
        if p.is_file() and p.suffix.lower() in suffixes and any(k.lower() in p.name.lower() for k in keywords):
            return p
    return None


def copy_asset(src: Path, dst: Path, fallback=None):
    if src and src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return True
    if fallback and fallback.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fallback, dst)
        return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="含 01_词.gif … 24_词.gif 的素材目录")
    ap.add_argument("--out", required=True, help="交付父目录")
    ap.add_argument("--name", required=True, help="专辑名，例如 海峡旅者24节气")
    ap.add_argument("--theme", default="", help="主题说明")
    ap.add_argument("--banner-copy", default="", help="横幅文案，写入上传说明")
    args = ap.parse_args()

    src = Path(args.src).expanduser().resolve()
    out_parent = Path(args.out).expanduser().resolve()
    pack = out_parent / f"{args.name}_24枚_微信表情包"
    if pack.exists():
        shutil.rmtree(pack)
    (pack / "配套素材").mkdir(parents=True)
    (pack / "预览").mkdir(parents=True)

    files = sticker_files(src)
    if len(files) != 24:
        print(f"源目录 GIF 数量 {len(files)}，应为 24；请先标准化命名为 01_词.gif … 24_词.gif", file=sys.stderr)
        return 2

    manifest_files = []
    for p in files:
        shutil.copy2(p, pack / p.name)
        im = Image.open(p)
        manifest_files.append({
            "file": p.name,
            "word": word_of(p),
            "frames": getattr(im, "n_frames", 1),
            "size": list(im.size),
            "kb": round(p.stat().st_size / 1024, 1),
        })

    assets_src = src / "配套素材" if (src / "配套素材").is_dir() else src
    cover = find_one(assets_src, ["封面", "cover"], {".png"})
    icon = find_one(assets_src, ["头像", "icon"], {".png"})
    banner = find_one(assets_src, ["横幅", "banner"], {".jpg", ".jpeg"})
    missing = []
    if not copy_asset(cover, pack / "配套素材" / "封面_240x240.png"):
        missing.append("封面")
    if not copy_asset(icon, pack / "配套素材" / "头像_50x50.png"):
        missing.append("头像")
    if not copy_asset(banner, pack / "配套素材" / "横幅_750x400.jpg"):
        missing.append("横幅")

    # 预览：优先复制现成的，缺失则用脚本生成
    static_src = src / "预览" / "24格总览.png"
    if static_src.exists():
        shutil.copy2(static_src, pack / "预览" / "24格总览.png")
    else:
        make_static(files, pack / "预览" / "24格总览.png")
    anim_src = src / "预览" / "24格动图预览.gif"
    if anim_src.exists():
        shutil.copy2(anim_src, pack / "预览" / "24格动图预览.gif")
    else:
        make_animated(files, pack / "预览" / "24格动图预览.gif")

    manifest_path = src / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        manifest = {
            "pack_name": args.name,
            "theme": args.theme,
            "character": "海峡旅者 Q版王文锋",
            "created_at": str(date.today()),
            "specs": {"count": 24, "width": 240, "height": 240, "frames": 21, "max_kb": 500,
                       "format": "GIF", "transparent": True, "cover": "240x240 PNG",
                       "icon": "50x50 PNG", "banner": "750x400 JPG"},
            "assets": {}, "upload": {},
        }
    manifest["pack_name"] = args.name
    if args.theme:
        manifest["theme"] = args.theme
    manifest["files"] = manifest_files
    manifest["assets"] = {
        "cover": "配套素材/封面_240x240.png",
        "icon": "配套素材/头像_50x50.png",
        "banner": "配套素材/横幅_750x400.jpg",
        "contact_sheet": "预览/24格总览.png",
        "animated_preview": "预览/24格动图预览.gif",
    }
    manifest.setdefault("upload", {})
    manifest["upload"].setdefault("album_name", args.name)
    manifest["upload"].setdefault("copyright", "王文锋")
    manifest["upload"].setdefault("region", "全球")
    manifest["upload"].setdefault("price", "免费")
    manifest["upload"].setdefault("status", "未提交")
    (pack / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"{args.name} · 24枚微信表情包",
        "",
        f"主题：{args.theme or '—'}",
        "规格：240×240 透明 GIF，每枚 21 帧循环，单枚≤500KB",
        "人物：黑短发+黑框圆眼镜 Q 版，脸/发型/眼镜/头身比固定，服装按主题变化",
        "配套：封面240×240、头像50×50、横幅750×400（横幅含主题宣传文字）",
    ]
    if args.banner_copy:
        lines.append(f"横幅文案：{args.banner_copy}")
    if missing:
        lines.append("缺失素材：" + "、".join(missing))
    lines += ["", "24 枚清单："]
    for item in manifest_files:
        lines.append(f"{item['file'][:2]}  {item['word']}  {item['frames']}帧  {item['kb']}KB")
    (pack / "上传说明.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    zp = out_parent / f"{pack.name}.zip"
    if zp.exists():
        zp.unlink()
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in pack.rglob("*"):
            if p.is_file():
                z.write(p, p.relative_to(pack))
    print(f"交付目录: {pack}")
    print(f"压缩包: {zp} ({zp.stat().st_size / 1024 / 1024:.1f}MB)")
    if missing:
        print("缺少素材: " + "、".join(missing), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
