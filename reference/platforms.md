# 三平台图标规范（要点版）

## Windows — `.ico`

- 多帧容器，一次塞进 16/24/32/48/64/128/256 七档。
- **不会自动圆角**：系统原样显示图片形状，圆角/透明都得画进图里（所以用 `--mask rounded`）。
- 256 及以下每帧建议用 PNG 压缩（Vista+ 支持），比 BMP 帧小很多。
- 透明通道保留，边缘要干净（矢量重渲染避免白边）。
- 校验：Windows 资源管理器「查看 → 大图标」或在属性里换图标看效果。

## macOS — 传统 `.icns`

- 严格 iconset，槽位：
  - `icon_16x16` `icon_16x16@2x`(32) `icon_32x32` `icon_32x32@2x`(64)
  - `icon_128x128` `icon_128x128@2x`(256) `icon_256x256` `icon_256x256@2x`(512)
  - `icon_512x512` `icon_512x512@2x`(1024)
- 惯例构图：1024 画布内，内容约 **824×824** 居中，圆角半径约 **185**。
- 有 `iconutil` 时：`iconutil -c icns AppIcon.iconset -o app.icns`。
- 没有 macOS 工具也行：`.icns` 只是「`icns` 头 + 若干 `类型/长度/负载` 块」，可用 `--icns-encoder` 切换实现——
  - `iconutil`：苹果官方，macOS 才能用；
  - `icnsutil`（`pip install icnsutil`，纯 Python）：读写完整 icns，支持 ARGB/RLE 与 `TOC` 块；
  - `builtin`：本仓库自带零依赖写入器，交叉验证可被 Pillow / icnsutil 读取；**默认就用它**，即使机器上有官方工具也不调用；
  - `auto`：显式要求时才按 iconutil → icnsutil → builtin 顺位取第一个可用的。
- 注意：`icnsutil` 的 `add_media` **不会自动补全尺寸**，每个槽要显式给图（本脚本已按 11 槽逐个写入）。
- 最终务必在 macOS 实物/预览里看，Linux 生成的 icns 结构正确但观感需真机确认。

## macOS 26+ — Liquid Glass

- 从 macOS 26 起图标反向：**交满幅方形**给 Xcode 的 **Icon Composer**，由系统生成玻璃层、明暗、阴影。
- 不要再用传统 icns 蒙版硬套，否则会发灰、缺立体感。
- 流程：满幅 1024 母版 → 拖进 Icon Composer → 导出 `.icon` / `.icns` 资源。

## iOS / iPadOS — AppIcon

- 必须 **满幅、不透明、无自带圆角**，系统统一裁 squircle。
- 带 alpha 通道会被 App Store Connect 拒绝。
- Xcode 26：`AppIcon.appiconset` 里放一张 **1024×1024 PNG**，勾选 single size，Xcode 自动生成全部尺寸。
- 设计上：主体居中留安全边距（约 8%），别把关键元素放到会被裁掉的四角。

## 安全边距经验值

| 用途 | 内容占比 | 说明 |
|---|---|---|
| Windows ico | ~90% | 可稍满，桌面辨识度高 |
| macOS 传统 | ~80%（824/1024） | 留白是系统惯例 |
| macOS 26 | 100%（满幅） | 交给 Icon Composer |
| iOS | ~88% | 四角会被 squircle 裁掉 |

## 渲染与编码实现（本 skill 的取舍）

- 渲染：`inkscape` > `rsvg-convert` > `resvg` > `magick`，按尺寸独立矢量渲染，避免缩放糊。
- `.ico`：纯 Python 直接写 ICONDIR + 每帧 PNG 内嵌。
- `.icns`：有 `iconutil` 用它（最权威）；否则纯 Python 写 `icns` 头 + `icp4…ic10` PNG 槽。
- iOS：渲染后 flatten 到不透明背景，存 RGB PNG。
