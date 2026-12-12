# FG-wechat-sticker-studio

微信表情包套装工厂：把一个主题做成一套 **24 枚可上架的微信动态表情**。

默认人物为海峡旅者 Q 版 IP；默认用本地 MiniMax H3 图生视频，后期抽帧、抠像、加字、合成透明 GIF。适合把固定 IP 批量做成微信表情专辑，不适合单张表情、静态插画或非微信平台贴纸。

## 核心流程

```text
主题策划 → 24 格文案 → 首帧 → 3 条 H3 样片 → 24 条 H3
→ 抽帧/抠像/字效 → 240×240 透明 GIF → 封面/头像/横幅
→ 24 格预览 → 校验/打包 → 微信表情开放平台上传
```

## 3 道硬闸门

| 闸门 | 时机 | 必须确认 |
|---|---|---|
| G1 文案闸门 | 24 个词、动作、道具、背景、字效排版定稿后 | 用户确认《24 格文案板》，才可生成首帧 |
| G2 样片闸门 | 先跑 3 条 H3 样片后 | 人物没变形、背景没漂移、动作能循环，才可跑满 24 条 |
| G3 成片闸门 | 24 枚 GIF + 三件套 + 24 格预览完成后 | 用户确认全套，才可打包和上传 |

任何一道闸门未过，不进入下一阶段。

## 标准规格

| 素材 | 规格 |
|---|---|
| GIF | 240×240，透明底，单枚 ≤500KB；默认 21 帧，平台实测 27–43 帧、≤500KB 也可提交 |
| 封面 | 240×240 PNG，透明底、无文字、半身 |
| 头像 | 50×50 PNG，透明底、无文字、裁到胸口 |
| 横幅 | 750×400 JPG，主题背景 + 主题宣传文字 |
| 人物 | 黑短发、黑框圆眼镜、圆脸、约 3.6 头身固定；服装按主题变 |

文字规范：多彩 3D 大字、深色粗描边、渐变；8 种排版轮换，禁止相邻两枚同排版，禁止统一米色圆角条。

## 目录

```text
.
├── SKILL.md
├── agents/
│   └── openai.yaml
├── references/
│   ├── ip-lock.md
│   ├── theme-library.md
│   ├── typography.md
│   ├── platform-spec.md
│   └── wechat-upload.md
├── templates/
│   ├── copyboard.md
│   ├── manifest.json
│   └── review-sheet.html
└── scripts/
    ├── validate_pack.py
    ├── make_contact_sheet.py
    └── package_pack.py
```

## 快速开始

1. 读 `SKILL.md`，确认边界、输入和 3 道闸门。
2. 从 `references/theme-library.md` 选主题，按 `templates/copyboard.md` 填 24 格文案。
3. 过 G1 后做首帧，按 `SKILL.md` 的 H3 基线跑 3 条样片。
4. 过 G2 后跑满 24 条，按下文命令生成预览、校验、打包。
5. 过 G3 后按 `references/wechat-upload.md` 上传微信表情开放平台，提交前截图确认。

## 脚本

```bash
# 生成 24 格静态总览 + 24 格动图预览
python scripts/make_contact_sheet.py --pack-dir "<包目录>" --animated

# 校验 24 枚 GIF、三件套、预览
python scripts/validate_pack.py --pack-dir "<包目录>"

# 严格 21 帧模式（默认非 21 帧只 warning）
python scripts/validate_pack.py --pack-dir "<包目录>" --strict-frames

# 标准化打包：manifest、上传说明、zip
python scripts/package_pack.py \
  --src "<素材目录>" \
  --out "<交付目录>" \
  --name "<专辑名>" \
  --theme "<主题>" \
  --banner-copy "<横幅文案>"
```

## 环境

- Python 3.10+
- Pillow（生成 24 格总览与 GIF 处理）
- 本地 H3：ComfyUI 服务 `http://127.0.0.1:8188`，生成入口 `D:\AI\ComfyUI-H3\tools\h3_generate.py`
- 微信表情开放平台账号与“表情形象”审核通过状态

## 已验证

- 24 节气、好男人、AI 赋能三套真实素材包均通过 `validate_pack.py`。
- 24 格静态总览、动图预览、标准化打包均用真实包跑通。
- `quick_validate.py` 对 Skill 源目录与安装副本均通过。

## 已知限制

- 不承诺平台过审；审核结果以微信表情开放平台为准。
- 现有“表情形象”未通过时，专辑仍可能被卡，提交前先整改。
- H3 首帧只接受 ComfyUI `input` 目录下的纯 ASCII 文件名。
