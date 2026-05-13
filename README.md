# ascii-video

[Español](#español) · [English](#english)

---

<a name="español"></a>

## Convierte video a arte ASCII. Frame a frame. Color completo.

CLI + interfaz web local. Seis modos de renderizado. Salida en MP4.

No es un previsualizador de terminal — es un renderer que produce archivos de video reales con la estética ASCII intacta: cada frame procesado individualmente, codificado con ffmpeg, listo para exportar o editar.

---

### Modos de renderizado

| Modo | Carácteres | Descripción |
|---|---|---|
| `rich` | 72 en gradiente | Mejor lectura de imagen. **Default.** |
| `matrix` | Katakana half-width | Ordenados por densidad de píxel. Estética cyberpunk. Requiere [Source Han Code JP](#fuentes). |
| `halfblock` | `▀` | Foreground + background por celda (método chafa). Doble resolución vertical. |
| `blocks` | `░▒▓█` | Pixelado tipo bitmap. |
| `classic` | `" .:-=+*%#@"` | 10 caracteres. Estética retro. |
| `braille` | `⠿` | Braille 2×4 puntos. Máxima resolución en imagen fija. |

---

### Instalación

```bash
pip install opencv-python pillow numpy gradio
```

ffmpeg debe estar disponible en el PATH.

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg
```

---

### Uso — CLI

```bash
python3 ascii_video.py input.mp4 output.mp4
python3 ascii_video.py input.mp4 output.mp4 --mode matrix --cols 280
python3 ascii_video.py input.mp4 output.mp4 --mode rich --cols 220 --contrast 4.0 --saturation 1.5
python3 ascii_video.py input.mp4 output.mp4 --mode halfblock --gamma 0.4 --stretch
```

### Uso — Interfaz web

```bash
python3 app.py
```

Abre en `http://localhost:7860`. Presets incluidos: **Cyberpunk Matrix**, **Clean Rich**, **Retro Classic**, **Max Resolution**.

---

### Parámetros

| Flag | Default | Descripción |
|---|---|---|
| `--mode` | `rich` | Modo de renderizado |
| `--cols` | `160` | Columnas de caracteres |
| `--font-size` | `10` | Tamaño de fuente en px |
| `--contrast` | `2.0` | CLAHE clip limit — controla el contraste local |
| `--stretch` | off | Normaliza el histograma de luminancia post-CLAHE. Útil en videos muy oscuros. |
| `--saturation` | `1.0` | Multiplica la saturación HSV (`2.5` = colores más vivos) |
| `--brightness` | `1.0` | Multiplica el brillo HSV |
| `--gamma` | `1.0` | Corrección gamma del color (`< 1` levanta las sombras, ej. `0.4`) |
| `--bg-fill` | `0.0` | Relleno de fondo por celda (`0.0` = negro, `1.0` = color completo) |
| `--out-res` | nativo | Resolución del MP4 final. Ej: `1920x1080` |
| `--crf` | `18` | Calidad H.264 — menor valor = mayor calidad y peso |

---

### Recetas rápidas

**Matrix con sombras levantadas:**
```bash
python3 ascii_video.py clip.mp4 out.mp4 --mode matrix --cols 320 --contrast 8.0 --gamma 0.3 --saturation 2.5 --stretch
```

**Rich de alta resolución para exportar:**
```bash
python3 ascii_video.py clip.mp4 out.mp4 --mode rich --cols 200 --font-size 8 --contrast 4.0 --out-res 1920x1080
```

**Halfblock cinematográfico:**
```bash
python3 ascii_video.py clip.mp4 out.mp4 --mode halfblock --cols 180 --gamma 0.5 --saturation 1.8 --stretch
```

---

### Fuentes

<a name="fuentes"></a>

Los modos `rich`, `classic`, `blocks`, `halfblock` y `braille` usan fuentes monoespaciadas estándar del sistema (Menlo, Monaco, DejaVu Sans Mono).

El modo `matrix` requiere una fuente con soporte CJK para renderizar correctamente los caracteres Katakana half-width. Se recomienda **[Source Han Code JP](https://github.com/adobe-fonts/source-han-code-jp)** — colocarla en `~/Library/Fonts/` en macOS o `/usr/local/share/fonts/` en Linux.

Sin la fuente CJK, el modo `matrix` cae a la fuente monoespaciada del sistema con resultados degradados.

---

### Dependencias

- Python 3.9+
- `opencv-python`
- `Pillow`
- `NumPy`
- `ffmpeg` (en PATH)
- `gradio` — solo necesario para `app.py`

---

Hecho en el taller. — **[Jardium](https://jardium.com)**

---
---

<a name="english"></a>

## Converts video to ASCII art. Frame by frame. Full color.

CLI + local web interface. Six render modes. MP4 output.

Not a terminal previewer — a renderer that produces real video files with the ASCII aesthetic intact: each frame processed individually, encoded with ffmpeg, ready to export or edit.

---

### Render modes

| Mode | Characters | Description |
|---|---|---|
| `rich` | 72-char gradient | Best image readability. **Default.** |
| `matrix` | Katakana half-width | Ordered by pixel density. Cyberpunk aesthetic. Requires [Source Han Code JP](#fonts). |
| `halfblock` | `▀` | Foreground + background per cell (chafa method). Double vertical resolution. |
| `blocks` | `░▒▓█` | Bitmap-style pixelation. |
| `classic` | `" .:-=+*%#@"` | 10 characters. Retro aesthetic. |
| `braille` | `⠿` | Braille 2×4 dots. Maximum resolution for still frames. |

---

### Installation

```bash
pip install opencv-python pillow numpy gradio
```

ffmpeg must be available on PATH.

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg
```

---

### Usage — CLI

```bash
python3 ascii_video.py input.mp4 output.mp4
python3 ascii_video.py input.mp4 output.mp4 --mode matrix --cols 280
python3 ascii_video.py input.mp4 output.mp4 --mode rich --cols 220 --contrast 4.0 --saturation 1.5
python3 ascii_video.py input.mp4 output.mp4 --mode halfblock --gamma 0.4 --stretch
```

### Usage — Web interface

```bash
python3 app.py
```

Opens at `http://localhost:7860`. Included presets: **Cyberpunk Matrix**, **Clean Rich**, **Retro Classic**, **Max Resolution**.

---

### Parameters

| Flag | Default | Description |
|---|---|---|
| `--mode` | `rich` | Render mode |
| `--cols` | `160` | Character columns |
| `--font-size` | `10` | Font size in px |
| `--contrast` | `2.0` | CLAHE clip limit — controls local contrast |
| `--stretch` | off | Normalize luminance histogram post-CLAHE. Useful for dark footage. |
| `--saturation` | `1.0` | HSV saturation multiplier (`2.5` = vivid colors) |
| `--brightness` | `1.0` | HSV brightness multiplier |
| `--gamma` | `1.0` | Color gamma correction (`< 1` lifts shadows, e.g. `0.4`) |
| `--bg-fill` | `0.0` | Per-cell background fill (`0.0` = black, `1.0` = full color) |
| `--out-res` | native | Final MP4 resolution. E.g: `1920x1080` |
| `--crf` | `18` | H.264 quality — lower value = higher quality and file size |

---

### Quick recipes

**Matrix with lifted shadows:**
```bash
python3 ascii_video.py clip.mp4 out.mp4 --mode matrix --cols 320 --contrast 8.0 --gamma 0.3 --saturation 2.5 --stretch
```

**High-resolution rich for export:**
```bash
python3 ascii_video.py clip.mp4 out.mp4 --mode rich --cols 200 --font-size 8 --contrast 4.0 --out-res 1920x1080
```

**Cinematic halfblock:**
```bash
python3 ascii_video.py clip.mp4 out.mp4 --mode halfblock --cols 180 --gamma 0.5 --saturation 1.8 --stretch
```

---

### Fonts

<a name="fonts"></a>

Modes `rich`, `classic`, `blocks`, `halfblock`, and `braille` use standard system monospace fonts (Menlo, Monaco, DejaVu Sans Mono).

The `matrix` mode requires a CJK-capable font to correctly render half-width Katakana characters. **[Source Han Code JP](https://github.com/adobe-fonts/source-han-code-jp)** is recommended — place it in `~/Library/Fonts/` on macOS or `/usr/local/share/fonts/` on Linux.

Without the CJK font, `matrix` mode falls back to the system monospace with degraded output.

---

### Dependencies

- Python 3.9+
- `opencv-python`
- `Pillow`
- `NumPy`
- `ffmpeg` (on PATH)
- `gradio` — only required for `app.py`

---

Built in the workshop. — **[Jardium](https://jardium.com)**
