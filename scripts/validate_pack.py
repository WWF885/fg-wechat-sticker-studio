#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""微信表情包成品校验：24 枚 GIF + 三件套。"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("缺少 Pillow，请先执行: python -m pip install pillow", file=sys.stderr)
    sys.exit(2)


def find_asset(folder: Path, keywords, suffixes):
    for p in sorted(folder.glob("*")):
        if p.suffix.lower() not in suffixes:
            continue
        name = p.name.lower()
        if any(k.lower() in name for k in keywords):
            return p
    return None


def alpha_range(im):
    if im.mode in ("RGBA", "LA"):
        return im.getchannel("A").getextrema()
    if im.mode == "P" and "transparency" in im.info:
        return (0, 255)
    rgba = im.convert("RGBA")
    return rgba.getchannel("A").getextrema()


def check_image(path: Path, want_size, want_format=None, need_alpha=False):
    errors = []
    info = {"file": path.name, "exists": path.exists()}
    if not path.exists():
        return info, [f"缺少文件: {path}"]
    try:
        im = Image.open(path)
        info.update({"size": list(im.size), "mode": im.mode, "format": im.format})
        if want_size:
            allowed = want_size if isinstance(want_size, (list, tuple)) and want_size and isinstance(want_size[0], (list, tuple)) else [want_size]
            allowed = [tuple(x) for x in allowed]
            if tuple(im.size) not in allowed:
                errors.append(f"{path.name} 尺寸 {im.size}，应为 {' / '.join(str(x) for x in allowed)}")
        if want_format and (im.format or "").upper() != want_format.upper():
            errors.append(f"{path.name} 格式 {im.format}，应为 {want_format}")
        if need_alpha:
            lo, hi = alpha_range(im)
            info["alpha"] = [lo, hi]
            if lo >= 255:
                errors.append(f"{path.name} 没有透明像素")
    except Exception as exc:
        errors.append(f"{path.name} 无法读取: {exc}")
    return info, errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack-dir", required=True)
    ap.add_argument("--count", type=int, default=24)
    ap.add_argument("--size", type=int, default=240)
    ap.add_argument("--frames", type=int, default=21)
    ap.add_argument("--strict-frames", action="store_true", help="帧数不等于 --frames 时直接判失败")
    ap.add_argument("--max-kb", type=int, default=500)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    root = Path(args.pack_dir).expanduser().resolve()
    result = {"pack_dir": str(root), "ok": False, "errors": [], "warnings": [], "gifs": [], "assets": {}}
    if not root.is_dir():
        print(f"目录不存在: {root}", file=sys.stderr)
        return 2

    gifs = sorted([p for p in root.glob("*.gif") if re.match(r"^\d{2}_.+\.gif$", p.name, re.I)])
    if len(gifs) != args.count:
        result["errors"].append(f"GIF 数量 {len(gifs)}，应为 {args.count}")

    frame_mismatch = []
    for p in gifs:
        item = {"file": p.name, "kb": round(p.stat().st_size / 1024, 1)}
        try:
            im = Image.open(p)
            item["size"] = list(im.size)
            item["frames"] = getattr(im, "n_frames", 1)
            item["mode"] = im.mode
            lo, hi = alpha_range(im)
            item["alpha"] = [lo, hi]
            if tuple(im.size) != (args.size, args.size):
                result["errors"].append(f"{p.name} 尺寸 {im.size}，应为 {args.size}x{args.size}")
            if item["frames"] != args.frames:
                msg = f"{p.name} 帧数 {item['frames']}（默认 {args.frames} 帧）"
                if args.strict_frames:
                    result["errors"].append(msg)
                else:
                    frame_mismatch.append(item["frames"])
            if item["frames"] < 1 or item["frames"] > 60:
                result["errors"].append(f"{p.name} 帧数 {item['frames']} 超出 1–60 的安全范围")
            if item["kb"] > args.max_kb:
                result["errors"].append(f"{p.name} 体积 {item['kb']}KB，超过 {args.max_kb}KB")
            if lo >= 255:
                result["errors"].append(f"{p.name} 没有透明像素")
        except Exception as exc:
            result["errors"].append(f"{p.name} 无法读取: {exc}")
        result["gifs"].append(item)

    if frame_mismatch and not args.strict_frames:
        result["warnings"].append(
            f"{len(frame_mismatch)} 枚帧数非默认 {args.frames} 帧（{min(frame_mismatch)}–{max(frame_mismatch)} 帧），"
            "单枚≤500KB 可先按平台实测提交；需要严格统一时加 --strict-frames"
        )

    assets = root / "配套素材"
    cover = find_asset(assets, ["封面", "cover"], {".png"})
    icon = find_asset(assets, ["头像", "icon"], {".png"})
    banner = find_asset(assets, ["横幅", "banner"], {".jpg", ".jpeg"})

    checks = [
        ("cover", cover, (240, 240), "PNG", True),
        ("icon", icon, (50, 50), "PNG", True),
        ("banner", banner, [(750, 400), (1500, 800), (2250, 1200)], "JPEG", False),
    ]
    for key, path, size, fmt, alpha in checks:
        if path is None:
            result["errors"].append(f"缺少 {key} 素材")
            result["assets"][key] = {"exists": False}
            continue
        info, errs = check_image(path, size, fmt, alpha)
        result["assets"][key] = info
        result["errors"].extend(errs)
        if key == "banner" and info.get("size") and tuple(info["size"]) != (750, 400):
            result["warnings"].append(f"横幅是 {info['size']}，平台标准为 750×400；当前 1–3 倍高清版可传，但导出时优先 750×400")

    preview = root / "预览"
    if not (preview / "24格总览.png").exists():
        result["warnings"].append("缺少 预览/24格总览.png")
    if not (preview / "24格动图预览.gif").exists():
        result["warnings"].append("缺少 预览/24格动图预览.gif")

    result["ok"] = not result["errors"]
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"包目录: {root}")
        print(f"GIF: {len(gifs)} 枚")
        if result["gifs"]:
            ks = [g["kb"] for g in result["gifs"]]
            print(f"体积: {min(ks):.1f}–{max(ks):.1f} KB")
        for key, path, *_ in checks:
            print(f"{key}: {path.name if path else '缺失'}")
        if result["errors"]:
            print("\n未通过:")
            for e in result["errors"]:
                print("  - " + e)
        if result["warnings"]:
            print("\n提醒:")
            for w in result["warnings"]:
                print("  - " + w)
        print("\n结果: " + ("通过" if result["ok"] else "未通过"))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
