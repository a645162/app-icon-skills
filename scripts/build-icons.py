#!/usr/bin/env python3
"""Build Windows .ico, macOS .icns and iOS 1024 PNG from one 1024x1024 SVG master."""
from __future__ import annotations

import argparse
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]
# mac icon slot type -> pixel size (PNG payload)
ICNS_SLOTS = {
    "icp4": 16, "icp5": 32, "icp6": 64,
    "ic07": 128, "ic08": 256, "ic09": 512, "ic10": 1024,
    "ic11": 32, "ic12": 64, "ic13": 256, "ic14": 512,
}
RENDER_SIZES = sorted({16, 24, 32, 48, 64, 128, 256, 512, 1024})


def find_renderer() -> list[str]:
    for cand in ("inkscape", "rsvg-convert", "resvg", "magick"):
        if shutil.which(cand):
            return [cand]
    sys.exit("No SVG rasterizer found (need inkscape / rsvg-convert / resvg / magick).")


def rasterize(renderer: str, svg: Path, out_png: Path, size: int) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    if renderer == "inkscape":
        cmd = [renderer, str(svg), f"--export-filename={out_png}", "-w", str(size), "-h", str(size)]
    elif renderer == "rsvg-convert":
        cmd = [renderer, "-w", str(size), "-h", str(size), "-o", str(out_png), str(svg)]
    elif renderer == "resvg":
        cmd = [renderer, "--width", str(size), "--height", str(size), str(svg), str(out_png)]
    else:  # magick
        cmd = [renderer, "-background", "none", "-density", "384", str(svg),
               "-resize", f"{size}x{size}", str(out_png)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not out_png.exists():
        sys.exit(f"render failed ({renderer}) at {size}px:\n{r.stderr.strip()}")


def master_inner(svg_text: str) -> str:
    t = re.sub(r"<\?xml.*?\?>", "", svg_text, flags=re.S)
    t = re.sub(r"<!DOCTYPE.*?>", "", t, flags=re.S)
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    start = t.index("<svg")
    start = t.index(">", start) + 1
    end = t.rindex("</svg>")
    return t[start:end]


def wrap_masked(inner: str, mask: str, inset: int, radius: int) -> str:
    if mask == "rounded":
        shape = (f'<rect x="{inset}" y="{inset}" width="{1024 - 2 * inset}" '
                 f'height="{1024 - 2 * inset}" rx="{radius}" ry="{radius}"/>')
    elif mask == "circle":
        shape = '<circle cx="512" cy="512" r="412"/>'
    else:
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">{inner}</svg>'
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">'
        f'<defs><clipPath id="iconMask">{shape}</clipPath></defs>'
        f'<g clip-path="url(#iconMask)"><svg x="0" y="0" width="1024" height="1024" '
        f'viewBox="0 0 1024 1024">{inner}</svg></g></svg>'
    )


def write_ico(pngs: dict[int, bytes], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    entries, blobs, offset = [], [], 6 + 16 * len(pngs)
    for size in sorted(pngs):
        data = pngs[size]
        dim = 0 if size >= 256 else size
        entries.append(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset))
        blobs.append(data)
        offset += len(data)
    out.write_bytes(struct.pack("<HHH", 0, 1, len(pngs)) + b"".join(entries) + b"".join(blobs))


def write_icns(pngs: dict[int, bytes], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    body = bytearray()
    for slot, size in ICNS_SLOTS.items():
        data = pngs[size]
        body += slot.encode("ascii") + struct.pack(">I", len(data) + 8) + data
    out.write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + bytes(body))


def resolve_icns_encoder(pref: str) -> str:
    if pref != "auto":
        return pref
    if shutil.which("iconutil"):
        return "iconutil"
    try:
        import icnsutil  # noqa: F401
        return "icnsutil"
    except ImportError:
        return "builtin"


def encode_icnsutil(png_dir: Path, name: str, out: Path) -> None:
    try:
        import icnsutil
    except ImportError:
        sys.exit("--icns-encoder icnsutil needs the package: pip install icnsutil")
    f = icnsutil.IcnsFile()
    for slot, size in ICNS_SLOTS.items():
        f.add_media(slot, file=str(png_dir / f"{name}-{size}.png"), force=True)
    f.write(str(out), toc=True)


def build_iconset(pngs: dict[int, bytes], dest: Path) -> Path:
    spec = {
        16: ["icon_16x16.png"], 32: ["icon_16x16@2x.png", "icon_32x32.png"],
        64: ["icon_32x32@2x.png"], 128: ["icon_128x128.png"],
        256: ["icon_128x128@2x.png", "icon_256x256.png"],
        512: ["icon_256x256@2x.png", "icon_512x512.png"],
        1024: ["icon_512x512@2x.png"],
    }
    dest.mkdir(parents=True, exist_ok=True)
    for size, names in spec.items():
        for n in names:
            (dest / n).write_bytes(pngs[size])
    return dest


def flatten_ios(src_png: Path, out_png: Path, bg: str) -> None:
    from PIL import Image
    im = Image.open(src_png).convert("RGBA")
    if im.getchannel("A").getextrema()[0] >= 255:
        im.convert("RGB").save(out_png)
        return
    canvas = Image.new("RGB", im.size, bg)
    canvas.paste(im, mask=im.getchannel("A"))
    canvas.save(out_png)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--master", required=True, type=Path)
    ap.add_argument("--out", type=Path, default=Path("build"))
    ap.add_argument("--name", default="app")
    ap.add_argument("--platforms", default="win,mac,ios")
    ap.add_argument("--mask", choices=["rounded", "circle", "none"], default="rounded")
    ap.add_argument("--inset", type=int, default=100)
    ap.add_argument("--radius", type=int, default=185)
    ap.add_argument("--ios-bg", default="#FFFFFF")
    ap.add_argument("--icns-encoder", choices=["auto", "iconutil", "icnsutil", "builtin"],
                    default="builtin",
                    help="default builtin (pure Python, no system tools); auto = iconutil > icnsutil > builtin")
    args = ap.parse_args()

    if not args.master.exists():
        sys.exit(f"master not found: {args.master}")
    platforms = {p.strip() for p in args.platforms.split(",") if p.strip()}
    renderer = find_renderer()[0]
    args.out.mkdir(parents=True, exist_ok=True)

    inner = master_inner(args.master.read_text(encoding="utf-8"))
    masked_svg = wrap_masked(inner, args.mask, args.inset, args.radius)

    work = Path(tempfile.mkdtemp(prefix="iconforge-"))
    desktop_svg = work / "desktop.svg"
    full_svg = work / "full.svg"
    desktop_svg.write_text(masked_svg, encoding="utf-8")
    full_svg.write_text(wrap_masked(inner, "none", 0, 0), encoding="utf-8")

    png_dir = args.out / "png"
    desktop_pngs: dict[int, bytes] = {}
    for size in RENDER_SIZES:
        p = png_dir / f"{args.name}-{size}.png"
        rasterize(renderer, desktop_svg, p, size)
        desktop_pngs[size] = p.read_bytes()

    if "win" in platforms:
        write_ico({s: desktop_pngs[s] for s in ICO_SIZES}, args.out / f"{args.name}.ico")
        print(f"[ok] {args.out / (args.name + '.ico')}  ({len(ICO_SIZES)} sizes)")

    if "mac" in platforms:
        icns_path = args.out / f"{args.name}.icns"
        encoder = resolve_icns_encoder(args.icns_encoder)
        if encoder == "iconutil" and not shutil.which("iconutil"):
            sys.exit("--icns-encoder iconutil requested but iconutil not found (macOS only)")
        if encoder == "iconutil":
            iconset = build_iconset(desktop_pngs, work / f"{args.name}.iconset")
            subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(icns_path)], check=True)
        elif encoder == "icnsutil":
            encode_icnsutil(png_dir, args.name, icns_path)
        else:
            encoder = "builtin"
            write_icns(desktop_pngs, icns_path)
        print(f"[ok] {icns_path}  (encoder={encoder}, {len(ICNS_SLOTS)} slots)")

    if "ios" in platforms:
        big = work / "ios-full.png"
        rasterize(renderer, full_svg, big, 1024)
        ios_out = args.out / f"{args.name}-ios-1024.png"
        flatten_ios(big, ios_out, args.ios_bg)
        print(f"[ok] {ios_out}  (opaque, full-bleed)")

    print(f"[ok] PNG set -> {png_dir}")
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
