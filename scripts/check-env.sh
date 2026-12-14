#!/usr/bin/env bash
# Report which icon toolchain pieces are available on this machine.
set -u

echo "== SVG rasterizers (need at least one) =="
for c in inkscape rsvg-convert resvg magick; do
  if command -v "$c" >/dev/null 2>&1; then echo "  [ok]      $c"; else echo "  [missing] $c"; fi
done

echo "== Python =="
if command -v python3 >/dev/null 2>&1; then
  echo "  [ok]      $(python3 --version 2>&1)"
  python3 -c "import PIL; print('  [ok]      Pillow', PIL.__version__)" 2>/dev/null \
    || echo "  [missing] Pillow  -> pip install pillow"
else
  echo "  [missing] python3"
fi

echo "== macOS-only (optional; Python encoder used otherwise) =="
for c in sips iconutil; do
  if command -v "$c" >/dev/null 2>&1; then echo "  [ok]      $c"; else echo "  [missing] $c (fine on non-Mac)"; fi
done

echo
echo "Ready if: one rasterizer ok + python3 ok. .ico/.icns/.png encoders are built in."
