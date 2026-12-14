# 母版 SVG 编写规范

## 骨架

```svg
<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">
  <!-- 1. 满幅底色（铺满，不要留白） -->
  <rect width="1024" height="1024" fill="url(#bg)"/>

  <!-- 2. 主体图形，居中，四周留 ~8% 安全边距 -->
  <path d="..." fill="#fff"/>

  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#3B82F6"/>
      <stop offset="1" stop-color="#1D4ED8"/>
    </linearGradient>
  </defs>
</svg>
```

## 三条硬规矩

1. **满幅**：底色 `rect` 必须 `width=1024 height=1024`。母版不要自己画圆角、不要自己留边框留白——这些由脚本按平台套蒙版。
2. **居中 + 安全边距**：主体视觉重心在 (512,512)，四周至少 8%（≈82px）空间，防止小尺寸被裁/被 squircle 吃到。
3. **纯矢量优先**：用 path / rect / circle / gradient，避免 `<image>` 位图。确实要位图时把位图嵌成 base64 并保证 ≥1024，否则小尺寸会糊。

## 想自己留白/圆角怎么办

如果你就是要「艺术化」的圆角或异形，母版可以自己画，但打包时用 `--mask none`，否则会二次蒙版导致边缘发脏。

## 渐变与透明

- 渐变用 `linearGradient`/`radialGradient`，id 唯一。
- 母版整体应不透明（iOS 要求）；若某些区域透明，脚本会按 `--ios-bg` flatten 掉，桌面端则保留透明。

## 自检清单

- [ ] 1024×1024，viewBox 正确
- [ ] 底色铺满，无自发留白/圆角（除非有意）
- [ ] 主体居中，四边 ≥82px 安全区
- [ ] 无外链资源、无位图拉伸
- [ ] 浏览器直接打开预览正常
