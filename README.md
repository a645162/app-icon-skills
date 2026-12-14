# app-icon-skills

One SVG master → Windows `.ico` + macOS `.icns` + iOS 1024 PNG, with per-platform mask variants.

- `SKILL.md` — 何时用、怎么用（skill 主文档）
- `reference/` — 三平台规范、母版编写规范
- `assets/templates/` — 满幅/圆角/圆形模板
- `assets/demo/lightning.svg` — 演示母版
- `scripts/build-icons.py` — 构建脚本
- `scripts/check-env.sh` — 环境自检

## 一键构建

```bash
python3 scripts/build-icons.py \
  --master assets/demo/lightning.svg \
  --out build --name demo --platforms win,mac,ios --ios-bg "#2563EB"
```

## 安装为 Qoder Skill

```bash
ln -s "$PWD" ~/.qoder-cn/skills/app-icon-skills
```
