---
name: app-icon-skills
description: Generate application icons for Windows (.ico), macOS (.icns), and iOS (1024 opaque PNG) from a single 1024x1024 SVG master by applying per-platform mask variants. Use when the user needs app/desktop icons, asks about ico/icns/AppIcon sets, mentions icon rounded corners, squircle masks, transparent icons that the OS must not auto-round, full-bleed iOS icons, macOS 26 Icon Composer / Liquid Glass, or wants to replace a one-click icon tool that lacks masking.
---

# app-icon-skills — 一份 SVG 母版，三平台图标

核心思路：**母版永远画满幅方形（1024×1024，主体 + 底色铺满）**，圆角/留白/不透明这些平台差异全部交给脚本套「蒙版变体」完成。这样一份母版就能同时喂给 Windows、macOS、iOS，且改一次全部更新。

## 先判断该用哪个变体

| 平台 | 需求 | 变体 | 原因 |
|---|---|---|---|
| Windows `.ico` | 圆角、透明底 | `--mask rounded` | ico **不会**自动加圆角，必须画进图里；透明区域保留 |
| macOS 传统 `.icns` | 自带圆角 + 留白 | `--mask rounded --inset 100 --radius 185` | 1024 画布里内容约 824，圆角约 185 |
| macOS 26+ Liquid Glass | 满幅方形交给 Icon Composer | `--mask none` | Xcode 自带 Icon Composer 生成动态玻璃效果 |
| iOS `AppIcon` | 满幅、不透明、无圆角 | `--mask none`（脚本强制去 alpha） | 系统自己裁圆角；带 alpha 会被 App Store 拒绝 |

> 默认 `rounded / inset=100 / radius=185`，一套图同时满足 Windows 和传统 macOS。iOS 一定要单独出。

## 快速开始

```bash
# 三平台全套（推荐）
python3 scripts/build-icons.py \
  --master assets/demo/lightning.svg \
  --out build --name demo \
  --platforms win,mac,ios \
  --ios-bg "#2563EB"

# 先看环境是否齐
bash scripts/check-env.sh
```

产物：
- `build/demo.ico` —— 16/24/32/48/64/128/256，全部按目标尺寸**矢量重渲染**后以 PNG 内嵌
- `build/demo.icns` —— icp4…ic14 完整 11 槽 iconset；编码器 `--icns-encoder builtin|icnsutil|iconutil|auto`，**默认 `builtin`（纯 Python，即使系统有官方工具也不用）**
- `build/demo-ios-1024.png` —— 满幅不透明，可直接放进 `AppIcon.appiconset`
- `build/png/` —— 各档 PNG，方便肉眼核对

## 母版 SVG 怎么写

见 `reference/svg-authoring.md`。三条硬规矩：
1. `width/height/viewBox` 都是 `0 0 1024 1024`；
2. **铺满**：底色矩形 `width=1024 height=1024`，不要自己留白、不要自己画圆角（除非明确要 `--mask none`）；
3. 主体图形居中，四周留约 8% 安全边距，别贴边。

可直接抄模板：
- `assets/templates/full-bleed-square.svg` —— 满幅方形（母版标准）
- `assets/templates/rounded-square.svg` —— 圆角 + 透明底（脚本渲染出的桌面效果参考）
- `assets/templates/circle.svg` —— 圆形（`--mask circle` 参考）

## 平台约束速查

`reference/platforms.md` 有完整说明，关键是：
- **Windows**：7 档尺寸；256 用 PNG 压缩；圆角必须自带。
- **macOS 传统**：严格 10 档 iconset；内容 824 / 圆角 185 是惯例。
- **macOS 26+**：交满幅，用 Xcode Icon Composer。
- **iOS**：满幅、不透明、无圆角；一张 1024 PNG 交给 Xcode 26 自动降采样。

## 没有 macOS 工具时

`check-env.sh` 会告诉你缺什么。`icns` 只是块容器，**默认 `builtin` 纯 Python 写入器，不去调用 macOS 工具**；需要时才用 `--icns-encoder` 显式切换：
- `builtin`（默认）：零依赖，产物可被 Pillow / icnsutil 读取；
- `icnsutil`：`pip install icnsutil`，纯 Python，支持 ARGB/RLE 与 `TOC` 块；
- `iconutil`：仅 macOS，苹果官方，需显式指定；
- `auto`：显式指定时才按 iconutil → icnsutil → builtin 顺位取第一个可用。

无论如何只需一个 SVG 渲染器（`inkscape` / `resvg` / `rsvg-convert` / `magick` 任一）。真机 `icns` 校验建议最终在 Mac 上双击预览确认。

## 常见坑

- iOS 图带 alpha → 上传失败。脚本会强制 flatten，别手动改回去。
- 母版自己画了圆角 → 再套 rounded 蒙版会出现「圆角套圆角」的双层边；这种情况用 `--mask none`。
- 小尺寸发糊 → 不要把 1024 缩到 16，脚本是按每个尺寸独立渲染的，保持矢量。
- macOS 26 图标发灰 → 那是没交给 Icon Composer，不要用传统 icns 蒙版硬套。
