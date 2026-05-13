#!/usr/bin/env python3
"""
ASCII Video Renderer — basado en el consenso de herramientas profesionales.

Modos:
  rich      — 72 chars gradiente completo, mejor imagen (DEFAULT)
  matrix    — Katakana half-width ordenado por densidad, estética Matrix/cyberpunk
  halfblock — ▀ foreground+background (chafa method), doble resolución vertical
  blocks    — ░▒▓█ (bitmap pixelado)
  classic   — " .:-=+*%#@" (estética retro)
  braille   — ⠿ (máxima resolución en imágenes fijas)

Uso:
  python3 ascii_video.py input.mp4 output.mp4
  python3 ascii_video.py input.mp4 output.mp4 --mode matrix --cols 280
  python3 ascii_video.py input.mp4 output.mp4 --mode rich --cols 220 --contrast 4.0
  python3 ascii_video.py input.mp4 output.mp4 --contrast 3.0
"""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import subprocess, os, sys, tempfile, argparse

# ── Char sets ──────────────────────────────────────────────────────────────────

CLASSIC = " .:-=+*%#@"
RICH    = " .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
BLOCKS  = " ░▒▓█"
# Half-width Katakana (U+FF66-FF9D) ordered by measured pixel density at 10px
# using Source Han Code JP. Gives the Matrix/cyberpunk aesthetic.
MATRIX  = " ｰｨｭｪｮｬﾉﾆｯﾝｧﾚﾑﾐｫﾊｼｩﾕｿｺｴﾍｲﾒﾋﾄﾌｽﾙﾗﾂﾃﾘﾅﾜｦｹﾖｸﾏｱﾛﾓﾇｳﾁｷﾔｾｶｵﾎｻﾈﾀ"

# ── Fonts ──────────────────────────────────────────────────────────────────────

FONT_CANDIDATES = [
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/Monaco.ttf",
    "/Library/Fonts/Courier New.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
]

# CJK-capable monospace fonts (required for matrix mode)
FONT_CJK_CANDIDATES = [
    "/Volumes/Data HD/Users/jardium/Library/Fonts/SourceHanCodeJP-Regular.otf",
    os.path.expanduser("~/Library/Fonts/SourceHanCodeJP-Regular.otf"),
    "/Library/Fonts/SourceHanCodeJP-Regular.otf",
    "/usr/local/share/fonts/SourceHanCodeJP-Regular.otf",
]

def find_font(size, cjk=False):
    candidates = (FONT_CJK_CANDIDATES if cjk else []) + FONT_CANDIDATES
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()

def cell_size(font, ref="M"):
    bbox = font.getbbox(ref)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]

# ── Preprocessing ──────────────────────────────────────────────────────────────

def preprocess(frame_bgr, clahe_clip, stretch=False):
    lab = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clahe_clip, tileGridSize=(8, 8))
    l = clahe.apply(l)
    if stretch:
        lo, hi = int(l.min()), int(l.max())
        if hi > lo:
            l = np.clip((l.astype(np.float32) - lo) * 255 / (hi - lo), 0, 255).astype(np.uint8)
    return cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)

def luminance(rgb):
    return (0.299*rgb[...,0] + 0.587*rgb[...,1] + 0.114*rgb[...,2]).astype(np.uint8)

# ── Half-block renderer ────────────────────────────────────────────────────────
#
# Técnica usada por chafa (el estándar de la industria):
#   - Cada celda se divide en mitad superior e inferior
#   - foreground color = color promedio de la mitad superior
#   - background color = color promedio de la mitad inferior
#   - Carácter: ▀ (U+2580 UPPER HALF BLOCK)
#
# Resultado: doble resolución vertical con un solo tipo de carácter.
# Ideal para video porque minimiza el "flickering" entre frames.

def color_image(frame_bgr, saturation, brightness, gamma):
    """Return RGB image for color sampling — original colors + optional sat/brightness/gamma."""
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    if gamma != 1.0:
        # LUT-based gamma: lifts shadows more than highlights (gamma < 1 = brighter)
        lut = np.array([min(255, int(((i / 255.0) ** gamma) * 255)) for i in range(256)],
                       dtype=np.uint8)
        rgb = cv2.LUT(rgb, lut)
    if saturation != 1.0 or brightness != 1.0:
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
        if saturation != 1.0:
            hsv[:, :, 1] = np.clip(hsv[:, :, 1] * saturation, 0, 255)
        if brightness != 1.0:
            hsv[:, :, 2] = np.clip(hsv[:, :, 2] * brightness, 0, 255)
        rgb = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
    return rgb

def render_halfblock(frame_bgr, cols, font, char_w, char_h, clahe_clip, stretch=False, saturation=1.0, brightness=1.0, gamma=1.0):
    frame     = preprocess(frame_bgr, clahe_clip, stretch)
    h, w      = frame.shape[:2]
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    col_rgb   = color_image(frame_bgr, saturation, brightness, gamma)

    rows       = max(1, int(cols * h / w * char_w / char_h))
    small      = cv2.resize(frame_rgb, (cols, rows * 2), interpolation=cv2.INTER_AREA)
    small_col  = cv2.resize(col_rgb,   (cols, rows * 2), interpolation=cv2.INTER_AREA)

    out  = Image.new("RGB", (cols * char_w, rows * char_h), (0, 0, 0))
    draw = ImageDraw.Draw(out)

    for y in range(rows):
        top_row    = small_col[y * 2,     :]
        bottom_row = small_col[y * 2 + 1, :]

        for x in range(cols):
            top_color = tuple(top_row[x].tolist())
            bot_color = tuple(bottom_row[x].tolist())
            px = x * char_w
            py = y * char_h
            draw.rectangle([px, py, px + char_w - 1, py + char_h - 1], fill=bot_color)
            draw.text((px, py), "▀", fill=top_color, font=font)

    return np.array(out)


# ── Classic / Blocks / Braille renderer ───────────────────────────────────────

DOT_BITS = [(0,0,0),(1,0,1),(2,0,2),(0,1,3),(1,1,4),(2,1,5),(3,0,6),(3,1,7)]

def braille_char(block_lum, threshold):
    bits = 0
    for row, col, bit in DOT_BITS:
        if block_lum[row, col] > threshold:
            bits |= (1 << bit)
    return chr(0x2800 + bits)

def render_classic_blocks(frame_bgr, cols, font, char_w, char_h,
                           char_set, clahe_clip, stretch=False, saturation=1.0, brightness=1.0, gamma=1.0, bg_fill=0.0):
    frame      = preprocess(frame_bgr, clahe_clip, stretch)
    h, w       = frame.shape[:2]
    frame_rgb  = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    col_rgb    = color_image(frame_bgr, saturation, brightness, gamma)
    rows       = max(1, int(cols * h / w * char_w / char_h))
    small      = cv2.resize(frame_rgb, (cols, rows), interpolation=cv2.INTER_AREA)
    small_col  = cv2.resize(col_rgb,   (cols, rows), interpolation=cv2.INTER_AREA)
    lum        = luminance(small)
    n          = len(char_set) - 1
    out        = Image.new("RGB", (cols * char_w, rows * char_h), (0,0,0))
    draw       = ImageDraw.Draw(out)
    for y in range(rows):
        for x in range(cols):
            ch    = char_set[int(lum[y, x] / 255 * n)]
            color = tuple(small_col[y, x].tolist())
            if bg_fill > 0.0:
                bg = tuple(int(c * bg_fill) for c in color)
                draw.rectangle([x*char_w, y*char_h, (x+1)*char_w-1, (y+1)*char_h-1], fill=bg)
            draw.text((x * char_w, y * char_h), ch, fill=color, font=font)
    return np.array(out)

def render_braille(frame_bgr, cols, font, char_w, char_h, clahe_clip, stretch=False, saturation=1.0, brightness=1.0, gamma=1.0):
    frame     = preprocess(frame_bgr, clahe_clip, stretch)
    h, w      = frame.shape[:2]
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    col_rgb   = color_image(frame_bgr, saturation, brightness, gamma)
    rows      = max(1, int(cols * h / w * char_w / char_h))
    small     = cv2.resize(frame_rgb, (cols*2, rows*4), interpolation=cv2.INTER_AREA)
    small_col = cv2.resize(col_rgb,   (cols*2, rows*4), interpolation=cv2.INTER_AREA)
    lum       = luminance(small)
    threshold = int(lum.mean())
    out       = Image.new("RGB", (cols * char_w, rows * char_h), (0,0,0))
    draw      = ImageDraw.Draw(out)
    for y in range(rows):
        for x in range(cols):
            py, px  = y*4, x*2
            blk_lum = lum[py:py+4, px:px+2]
            if blk_lum.shape != (4,2): continue
            ch    = braille_char(blk_lum, threshold)
            color = tuple(small_col[py:py+4, px:px+2].mean(axis=(0,1)).astype(int).tolist())
            draw.text((x * char_w, y * char_h), ch, fill=color, font=font)
    return np.array(out)


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    p = argparse.ArgumentParser(description="ASCII video renderer")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--mode", choices=["halfblock","blocks","classic","rich","braille","matrix"],
                   default="rich",
                   help="Modo de renderizado (default: rich)")
    p.add_argument("--cols",      type=int,   default=160,
                   help="Columnas de caracteres (default: 160; matrix sugiere 280)")
    p.add_argument("--font-size", type=int,   default=10,
                   help="Tamaño de fuente en px (default: 10)")
    p.add_argument("--contrast",  type=float, default=2.0,
                   help="CLAHE clip limit (default: 2.0)")
    p.add_argument("--crf",       type=int,   default=18)
    p.add_argument("--stretch",    action="store_true",
                   help="Normaliza el histograma de luminancia post-CLAHE (útil para videos muy oscuros)")
    p.add_argument("--saturation", type=float, default=1.0,
                   help="Multiplica la saturación HSV (default: 1.0, ej. 2.5 = neones más vivos)")
    p.add_argument("--brightness", type=float, default=1.0,
                   help="Multiplica el brillo HSV del color (default: 1.0)")
    p.add_argument("--gamma",      type=float, default=1.0,
                   help="Corrección gamma del color (default: 1.0; < 1 levanta los oscuros, ej. 0.4 = shadows muy visibles)")
    p.add_argument("--bg-fill",    type=float, default=0.0,
                   help="Rellena el fondo de cada celda con fracción del color (0.0=negro, 0.5=mitad, 1.0=color completo)")
    p.add_argument("--out-res",   type=str,   default=None,
                   help="Resolución final del MP4, ej. 1920x1080. Si no se especifica, usa el tamaño nativo del render.")
    args = p.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: {args.input} no encontrado"); sys.exit(1)

    is_matrix      = args.mode == "matrix"
    font           = find_font(args.font_size, cjk=is_matrix)
    char_w, char_h = cell_size(font, ref="ｱ" if is_matrix else "M")
    char_set       = {"classic": CLASSIC, "rich": RICH, "blocks": BLOCKS,
                      "matrix": MATRIX}.get(args.mode)

    cap   = cv2.VideoCapture(args.input)
    fps   = cap.get(cv2.CAP_PROP_FPS)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    mode_desc = {
        "halfblock": "▀ foreground+background (chafa method)",
        "blocks":    "░▒▓█ Unicode blocks",
        "classic":   '" .:-=+*%#@" 10 chars',
        "rich":      "72 chars gradiente completo — mejor para reconocer imagen",
        "braille":   "⠿ Braille 2×4 puntos",
        "matrix":    "Katakana half-width ordenado por densidad (Source Han Code JP)",
    }
    print(f"\n  Modo     : {args.mode} — {mode_desc[args.mode]}")
    print(f"  Input    : {args.input}")
    print(f"  Frames   : {total}  ({total/fps:.1f}s @ {fps:.1f}fps)")
    print(f"  Cols     : {args.cols}  |  Font: {args.font_size}px ({char_w}×{char_h}px/char)  |  Contraste: {args.contrast}")
    if args.mode == "halfblock":
        print(f"  Resolución efectiva: {args.cols} × rows×2 (doble vertical por half-block)")

    def render(f):
        if args.mode == "halfblock":
            return render_halfblock(f, args.cols, font, char_w, char_h, args.contrast, args.stretch, args.saturation, args.brightness, args.gamma)
        if args.mode == "braille":
            return render_braille(f, args.cols, font, char_w, char_h, args.contrast, args.stretch, args.saturation, args.brightness, args.gamma)
        return render_classic_blocks(f, args.cols, font, char_w, char_h,
                                     char_set, args.contrast, args.stretch, args.saturation, args.brightness, args.gamma, args.bg_fill)

    ret, first = cap.read()
    if not ret:
        print("Error leyendo video"); sys.exit(1)

    sample = render(first)
    out_h, out_w = sample.shape[:2]
    out_w += out_w % 2;  out_h += out_h % 2
    print(f"  Output   : {out_w}×{out_h}\n")

    with tempfile.TemporaryDirectory() as tmp:
        def save(arr, n):
            Image.fromarray(arr).save(os.path.join(tmp, f"frame_{n:06d}.png"))

        save(sample, 0)
        cap.set(cv2.CAP_PROP_POS_FRAMES, 1)

        for i in range(1, total):
            ret, frame = cap.read()
            if not ret: break
            save(render(frame), i)
            if i % 5 == 0 or i == total-1:
                pct = i / total * 100
                bar = "█"*int(pct/2) + "░"*(50-int(pct/2))
                print(f"\r  [{bar}] {pct:5.1f}%  frame {i}/{total}", end="", flush=True)

        if args.out_res:
            tw, th = args.out_res.lower().split("x")
            scale_str = f"scale={int(tw)}:{int(th)}"
        else:
            scale_str = f"scale={out_w}:{out_h}"

        print("\n\n  Codificando MP4…")
        r = subprocess.run([
            "ffmpeg", "-y", "-framerate", str(fps),
            "-i", os.path.join(tmp, "frame_%06d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-crf", str(args.crf), "-vf", scale_str,
            args.output
        ], capture_output=True, text=True)
        if r.returncode != 0:
            print("ffmpeg error:", r.stderr[-400:]); sys.exit(1)

    cap.release()
    print(f"  Listo → {args.output}  ({os.path.getsize(args.output)/1024/1024:.1f} MB)\n")

if __name__ == "__main__":
    main()
