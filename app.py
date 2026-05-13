#!/usr/bin/env python3
"""ASCII Video Renderer — Gradio Web UI"""

import os, sys, tempfile, subprocess
import cv2, gradio as gr, numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from ascii_video import (
    CLASSIC, RICH, BLOCKS, MATRIX,
    find_font, cell_size,
    render_halfblock, render_classic_blocks, render_braille,
)

CHAR_SETS   = {"classic": CLASSIC, "rich": RICH, "blocks": BLOCKS, "matrix": MATRIX}
RESOLUTIONS = ["Original", "1280x720", "1920x1080", "2560x1440"]

PRESETS = {
    "Cyberpunk Matrix": dict(mode="matrix",   cols=384, font_size=10, contrast=10.0, stretch=True,  gamma=0.30, saturation=3.0, brightness=1.0, bg_fill=0.25),
    "Clean Rich":       dict(mode="rich",     cols=220, font_size=9,  contrast=4.0,  stretch=False, gamma=1.0,  saturation=1.2, brightness=1.0, bg_fill=0.0),
    "Retro Classic":    dict(mode="classic",  cols=160, font_size=10, contrast=3.0,  stretch=False, gamma=1.0,  saturation=1.0, brightness=1.0, bg_fill=0.0),
    "Max Resolution":   dict(mode="braille",  cols=240, font_size=8,  contrast=5.0,  stretch=True,  gamma=0.8,  saturation=1.5, brightness=1.1, bg_fill=0.0),
}

CTRL_KEYS = ["mode", "cols", "font_size", "contrast", "stretch", "gamma", "saturation", "brightness", "bg_fill"]


# ── Core logic ─────────────────────────────────────────────────────────────────

def _build_renderer(mode, cols, font_size, contrast, stretch, gamma, saturation, brightness, bg_fill):
    is_matrix      = mode == "matrix"
    font           = find_font(int(font_size), cjk=is_matrix)
    char_w, char_h = cell_size(font, ref="ｱ" if is_matrix else "M")
    char_set       = CHAR_SETS.get(mode)

    def render(frame_bgr):
        if mode == "halfblock":
            return render_halfblock(frame_bgr, int(cols), font, char_w, char_h,
                                    contrast, stretch, saturation, brightness, gamma)
        if mode == "braille":
            return render_braille(frame_bgr, int(cols), font, char_w, char_h,
                                  contrast, stretch, saturation, brightness, gamma)
        return render_classic_blocks(frame_bgr, int(cols), font, char_w, char_h, char_set,
                                     contrast, stretch, saturation, brightness, gamma, bg_fill)

    return render, char_w, char_h


def get_size_info(mode, cols, font_size):
    try:
        font = find_font(int(font_size), cjk=(mode == "matrix"))
        cw, ch = cell_size(font, ref="ｱ" if mode == "matrix" else "M")
        rows = max(1, round(int(cols) * cw / ch / (16 / 9)))
        return f"Grid {cols}×{rows}  ·  Canvas {int(cols) * cw} × {rows * ch} px"
    except Exception:
        return ""


def apply_preset(preset_name):
    p = PRESETS[preset_name]
    return [p[k] for k in CTRL_KEYS]


def preview_frame(video_path, mode, cols, font_size, contrast, stretch,
                  gamma, saturation, brightness, bg_fill, frame_sec):
    if not video_path:
        return None
    cap = cv2.VideoCapture(video_path)
    cap.set(cv2.CAP_PROP_POS_MSEC, float(frame_sec) * 1000)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        return None
    render, _, _ = _build_renderer(mode, cols, font_size, contrast, stretch,
                                   gamma, saturation, brightness, bg_fill)
    return Image.fromarray(render(frame))


def render_video(video_path, mode, cols, font_size, contrast, stretch,
                 gamma, saturation, brightness, bg_fill, out_res, crf,
                 progress=gr.Progress(track_tqdm=False)):
    if not video_path:
        gr.Warning("Sube un video primero.")
        return None

    render, _, _ = _build_renderer(mode, cols, font_size, contrast, stretch,
                                   gamma, saturation, brightness, bg_fill)

    cap   = cv2.VideoCapture(video_path)
    fps   = cap.get(cv2.CAP_PROP_FPS)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    ok, first = cap.read()
    if not ok:
        cap.release()
        return None

    sample = render(first)
    oh, ow = sample.shape[:2]
    ow += ow % 2
    oh += oh % 2

    out_path = tempfile.mktemp(suffix=".mp4")

    with tempfile.TemporaryDirectory() as tmp:
        Image.fromarray(sample).save(os.path.join(tmp, "frame_000000.png"))
        cap.set(cv2.CAP_PROP_POS_FRAMES, 1)

        for i in range(1, total):
            ok, frame = cap.read()
            if not ok:
                break
            Image.fromarray(render(frame)).save(os.path.join(tmp, f"frame_{i:06d}.png"))
            if i % 5 == 0 or i == total - 1:
                progress(i / total, desc=f"Frame {i}/{total}")

        progress(1.0, desc="Codificando MP4…")

        if out_res and out_res != "Original":
            w, h  = out_res.split("x")
            scale = f"scale={w}:{h}"
        else:
            scale = f"scale={ow}:{oh}"

        r = subprocess.run([
            "ffmpeg", "-y", "-framerate", str(fps),
            "-i", os.path.join(tmp, "frame_%06d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-crf", str(int(crf)), "-vf", scale, out_path,
        ], capture_output=True, text=True)

        if r.returncode != 0:
            gr.Warning(f"ffmpeg error: {r.stderr[-400:]}")
            cap.release()
            return None

    cap.release()
    return out_path


# ── CSS ────────────────────────────────────────────────────────────────────────

CSS = """
/* ─── base ─── */
body, html { background: #08080f !important; }
.gradio-container {
    background: #08080f !important;
    max-width: 1440px !important;
    margin: 0 auto !important;
}

/* panels */
.block.padded, .block { background: #0e0e1a !important; border-color: #1a1a2e !important; }
.gap { background: transparent !important; }
.form { background: #0e0e1a !important; border-color: #1a1a2e !important; }

/* inputs */
input, textarea, select {
    background: #0a0a14 !important;
    border-color: #252535 !important;
    color: #c0c0d8 !important;
}

/* labels */
label span, .block-label span { color: #5a5a80 !important; letter-spacing: 0.05em; }

/* slider track accent */
input[type="range"] { accent-color: #00d4ff !important; }

/* primary button — cyan→violet gradient */
button.primary, .btn-primary {
    background: linear-gradient(125deg, #00b4cc 0%, #7b2fff 100%) !important;
    border: none !important;
    color: #fff !important;
    font-weight: 700 !important;
    letter-spacing: 0.05em !important;
    box-shadow: 0 0 18px rgba(123,47,255,0.4) !important;
}
button.primary:hover {
    box-shadow: 0 0 28px rgba(0,212,255,0.5) !important;
    filter: brightness(1.1) !important;
}

/* secondary button */
button.secondary {
    background: #0e0e1a !important;
    border: 1px solid #252535 !important;
    color: #7080a0 !important;
}
button.secondary:hover {
    border-color: #00d4ff !important;
    color: #00d4ff !important;
}

/* preset row buttons */
.preset-row button {
    background: #0b0b16 !important;
    border: 1px solid #1e1e30 !important;
    color: #6070a0 !important;
    font-size: 0.78rem !important;
    letter-spacing: 0.05em !important;
    transition: all 0.15s ease !important;
}
.preset-row button:hover {
    border-color: #7b2fff !important;
    color: #b090ff !important;
    box-shadow: 0 0 10px rgba(123,47,255,0.3) !important;
}

/* app title */
.app-title p {
    font-family: monospace !important;
    color: #00d4ff !important;
    font-size: 2rem !important;
    font-weight: 800 !important;
    letter-spacing: 0.2em !important;
    text-shadow: 0 0 24px rgba(0,212,255,0.45) !important;
    margin: 0.75rem 0 0.2rem !important;
    text-align: center !important;
}
.app-sub p {
    color: #35355a !important;
    font-family: monospace !important;
    font-size: 0.8rem !important;
    letter-spacing: 0.08em !important;
    text-align: center !important;
    margin-bottom: 1.2rem !important;
}

/* size info label */
.size-info p {
    color: #303055 !important;
    font-family: monospace !important;
    font-size: 0.72rem !important;
    text-align: right !important;
    margin: 2px 0 6px !important;
}

/* accordion */
.accordion summary span { color: #45457a !important; text-transform: uppercase; letter-spacing: 0.08em; font-size: 0.78rem !important; }

/* checkbox */
input[type="checkbox"] { accent-color: #7b2fff !important; }

/* dropdown */
.dropdown { background: #0a0a14 !important; border-color: #252535 !important; }
.dropdown li:hover { background: #1a1a2a !important; }

/* video / image panels */
.gr-video-container, .gr-image-container { background: #060610 !important; border-color: #1a1a2e !important; }
"""


# ── UI ─────────────────────────────────────────────────────────────────────────

with gr.Blocks(title="ASCII Video Renderer") as app:

    gr.Markdown("ASCII  VIDEO  RENDERER", elem_classes="app-title")
    gr.Markdown("frame-by-frame · full color · 6 render modes", elem_classes="app-sub")

    # Presets row
    with gr.Row(elem_classes="preset-row"):
        preset_btns = [gr.Button(name, size="sm") for name in PRESETS]

    with gr.Row(equal_height=False):

        # ── Left: Controls ─────────────────────────────────────────────────────
        with gr.Column(scale=1, min_width=340):

            video_input = gr.Video(label="Video de entrada", height=160)

            mode = gr.Dropdown(
                choices=["matrix", "rich", "classic", "blocks", "braille", "halfblock"],
                value="matrix", label="Modo"
            )

            with gr.Row():
                cols      = gr.Slider(80,  600, value=384, step=8, label="Columnas")
                font_size = gr.Slider(6,   20,  value=10,  step=1, label="Font px")

            size_info = gr.Markdown("", elem_classes="size-info")

            with gr.Accordion("Contraste & Color", open=True):
                contrast   = gr.Slider(0.5, 15.0, value=10.0, step=0.5,  label="CLAHE clip")
                stretch    = gr.Checkbox(value=True,  label="Stretch histograma  (bueno para videos oscuros)")
                gamma      = gr.Slider(0.1, 2.0,  value=0.30, step=0.05, label="Gamma  (< 1 levanta sombras)")
                saturation = gr.Slider(0.5, 6.0,  value=3.0,  step=0.1,  label="Saturación")
                brightness = gr.Slider(0.5, 3.0,  value=1.0,  step=0.1,  label="Brillo")
                bg_fill    = gr.Slider(0.0, 1.0,  value=0.25, step=0.05, label="BG Fill  (0 = negro  ·  1 = color completo)")

            with gr.Accordion("Salida", open=False):
                frame_sec = gr.Slider(0, 300, value=1.0, step=0.5, label="Preview en segundo")
                out_res   = gr.Dropdown(RESOLUTIONS, value="1920x1080", label="Resolución de salida")
                crf       = gr.Slider(14, 28, value=18, step=1, label="CRF H.264  (menor = mejor calidad)")

        # ── Right: Output ───────────────────────────────────────────────────────
        with gr.Column(scale=2, min_width=600):

            preview_img = gr.Image(label="Preview — frame", height=500)

            with gr.Row():
                preview_btn = gr.Button("Preview frame",        variant="secondary", scale=1)
                render_btn  = gr.Button("Render video completo", variant="primary",   scale=2)

            video_out = gr.Video(label="Video renderizado")

    # ── Events ──────────────────────────────────────────────────────────────────

    ctrl = [mode, cols, font_size, contrast, stretch, gamma, saturation, brightness, bg_fill]

    # Presets
    for btn, pname in zip(preset_btns, PRESETS):
        btn.click(fn=lambda n=pname: [PRESETS[n][k] for k in CTRL_KEYS], inputs=[], outputs=ctrl)

    # Size info — update when mode/cols/font changes
    for comp in [mode, cols, font_size]:
        comp.change(fn=get_size_info, inputs=[mode, cols, font_size], outputs=size_info)

    # Preview & render
    preview_btn.click(preview_frame, inputs=[video_input] + ctrl + [frame_sec], outputs=preview_img)
    render_btn.click( render_video,  inputs=[video_input] + ctrl + [out_res, crf], outputs=video_out)


if __name__ == "__main__":
    app.launch(
        inbrowser=True,
        theme=gr.themes.Base(primary_hue="cyan", neutral_hue="slate"),
        css=CSS,
    )
