"""Renderiza el video de cumpleaños de Nayla.

Foto (izquierda: Yosvany, derecha: Yoesdany) con zoom suave, resaltado del
primo que habla, subtítulos con el texto de la presentación y la grabación
original como audio.

Los tiempos son estimaciones a partir de las pausas de la grabación.
Reparto indicado por la persona usuaria:
Yoesdany 0–22,8 s y 55 s–final · Yosvany 22,8–55 s.
"""
import math
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FFMPEG = sys.argv[1] if len(sys.argv) > 1 else "ffmpeg"
PHOTO = "/tmp/photo.jpg"
AUDIO = "/home/user/Nayla/download/Nayla.m4a"
OUT = "/home/user/Nayla/video/nayla_cumple.mp4"
FONT_REG = "/tmp/venv/lib/python3.11/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans.ttf"
FONT_BOLD = "/tmp/venv/lib/python3.11/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Bold.ttf"

W, H, FPS = 1080, 1440, 25
DUR = 68.5          # duración del audio
SPEECH_END = 68.2   # último sonido de la grabación

# Pausas detectadas en la grabación (inicio, fin) en segundos
GAPS = [(0.0, 0.458), (8.125, 8.525), (13.656, 14.016), (18.598, 18.929),
        (20.025, 20.327), (22.643, 22.958), (23.524, 24.075), (25.355, 25.680),
        (26.792, 27.126), (28.246, 28.902), (30.907, 31.278), (31.300, 31.858),
        (32.525, 33.017), (33.018, 33.373), (33.979, 34.851), (36.399, 37.359),
        (38.440, 39.181), (39.992, 40.330), (41.126, 41.608), (41.957, 42.276),
        (45.854, 46.342), (47.900, 48.284), (48.290, 48.764), (52.979, 53.522),
        (54.651, 55.669), (59.585, 59.909), (60.900, 61.381)]

S = {
    1: "¡Nayla! Aquí también tenemos algo que decir desde Cuba.",
    2: "Aunque no podamos estar todos los días juntos, seguimos siendo esos primos que comparten una familia, recuerdos y una conexión que no se pierde con la distancia.",
    3: "Puede que no podamos aparecer en todas tus fotos ni estar en cada celebración, pero queremos que sepas que también somos parte de esta historia.",
    4: "Y hoy tenemos una misión: recordarte que disfrutes, que te diviertas, que bailes, que te rías y que no te preocupes demasiado por nada. ¡Que los quince años se celebran una sola vez!",
    5: "Ojalá podamos seguir acumulando encuentros, aventuras, bromas y recuerdos para contar durante muchos años.",
    6: "Un abrazo enorme desde Cuba. ¡Feliz cumpleaños, prima!",
}

# Tramos por persona: (inicio, fin, [frases])
SWITCH_1 = 22.8   # Yoesdany -> Yosvany
SWITCH_2 = 55.16  # Yosvany -> Yoesdany (pausa 54,65–55,67 s)

SPANS = [
    ("Yoesdany", 0.46, SWITCH_1, [1, 2, 3]),
    ("Yosvany", SWITCH_1, SWITCH_2, [4, 5]),
    ("Yoesdany", SWITCH_2, SPEECH_END, [6]),
]


def boundary(t_prop, lo, hi):
    """Corta en la pausa más larga a ±3 s del reparto por caracteres; si no hay pausa, usa ese reparto."""
    mids = [((a + b) / 2, b - a) for a, b in GAPS if lo < (a + b) / 2 < hi and abs((a + b) / 2 - t_prop) <= 3]
    if mids:
        return max(mids, key=lambda m: m[1])[0]
    return t_prop


def build_segments():
    segs = []  # (start, end, speaker, text)
    for name, lo, hi, ids in SPANS:
        lens = [len(S[i]) for i in ids]
        total = sum(lens)
        cum = 0
        bounds = [lo]
        for L in lens[:-1]:
            cum += L
            t_prop = lo + (cum / total) * (hi - lo)
            bounds.append(boundary(t_prop, lo, hi))
        bounds.append(hi)
        for k, i in enumerate(ids):
            segs.append((bounds[k], bounds[k + 1], name, S[i]))
    return segs


def wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        test = (cur + " " + w_).strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def make_overlay(name, text, f_text, f_tag, f_title):
    """Capa RGBA con la caja de subtítulo, la etiqueta del nombre y el título."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Título superior
    title = "PRIMOS YOSVANY E YOESDANY"
    tw = d.textlength(title, font=f_title)
    d.text(((W - tw) / 2 + 2, 62), title, font=f_title, fill=(0, 0, 0, 170))
    d.text(((W - tw) / 2, 60), title, font=f_title, fill=(255, 255, 255, 240))
    # Caja de subtítulo
    lines = wrap(d, text, f_text, 900)
    line_h = int(f_text.size * 1.35)
    box_h = line_h * len(lines) + 50
    x0, x1 = 60, W - 60
    y1 = H - 110
    y0 = y1 - box_h
    d.rounded_rectangle((x0, y0, x1, y1), radius=28, fill=(15, 10, 25, 165))
    y = y0 + 25
    for ln in lines:
        lw = d.textlength(ln, font=f_text)
        d.text(((W - lw) / 2, y), ln, font=f_text, fill=(255, 255, 255, 255))
        y += line_h
    # Etiqueta con el nombre del que habla
    color = (196, 40, 52, 235) if name == "Yosvany" else (120, 50, 170, 235)
    tag_w = d.textlength(name, font=f_tag) + 56
    tx0 = (W - tag_w) / 2
    d.rounded_rectangle((tx0, y0 - 74, tx0 + tag_w, y0 - 14), radius=30, fill=color)
    d.text((tx0 + 28, y0 - 70), name, font=f_tag, fill=(255, 255, 255, 255))
    return np.asarray(img).astype(np.float32) / 255.0


def main():
    segs = build_segments()
    for s in segs:
        print(f"{s[2]:8s} {s[0]:6.2f}–{s[1]:6.2f}  {s[3][:50]}…")

    f_text = ImageFont.truetype(FONT_BOLD, 46)
    f_tag = ImageFont.truetype(FONT_BOLD, 40)
    f_title = ImageFont.truetype(FONT_BOLD, 38)
    overlays = [make_overlay(n, t, f_text, f_tag, f_title) for (_, _, n, t) in segs]

    photo = Image.open(PHOTO).convert("RGB").resize((W, H), Image.LANCZOS)
    base_arr = np.asarray(photo).astype(np.float32) / 255.0

    xs = np.arange(W, dtype=np.float32)
    gL = np.exp(-((xs - 400) ** 2) / (2 * 300 ** 2))   # Yosvany (izquierda)
    gR = np.exp(-((xs - 820) ** 2) / (2 * 300 ** 2))   # Yoesdany (derecha)
    gL /= gL.max()
    gR /= gR.max()

    ff = subprocess.Popen(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-i", AUDIO, "-map", "0:v", "-map", "1:a",
         "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-t", f"{DUR}", "-movflags", "+faststart", OUT],
        stdin=subprocess.PIPE)

    n_frames = int(DUR * FPS)
    for fi in range(n_frames):
        t = fi / FPS
        # Zoom suave (1,00 → 1,06)
        z = 1.0 + 0.06 * t / DUR
        cw, ch = W / z, H / z
        x0, y0 = (W - cw) / 2, (H - ch) / 2
        frame = np.asarray(photo.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255.0

        # Quién habla → resaltado (transición de 0,5 s)
        # a: 1 cuando habla Yosvany (izquierda), 0 cuando habla Yoesdany (derecha)
        up = min(1.0, max(0.0, (t - 22.55) / 0.5))              # Yoesdany -> Yosvany
        down = min(1.0, max(0.0, (t - (SWITCH_2 - 0.26)) / 0.5))  # Yosvany -> Yoesdany
        a = up * (1.0 - down)
        w = a * gL + (1 - a) * gR
        bright = 0.38 + 0.62 * w
        frame = frame * bright[None, :, None]

        # Subtítulo activo
        idx = None
        for k, (s0, s1, _, _) in enumerate(segs):
            if s0 <= t < s1:
                idx = k
                break
        if idx is not None:
            ov = overlays[idx]
            s0, s1 = segs[idx][0], segs[idx][1]
            fade = min(1.0, (t - s0) / 0.3, (s1 - t) / 0.3)
            fade = max(0.0, fade)
            alpha = ov[..., 3:4] * fade
            frame = frame * (1 - alpha) + ov[..., :3] * alpha
        else:
            # Título visible incluso sin subtítulo
            pass

        # Fundido de entrada y salida
        if t < 1.2:
            frame = frame * (t / 1.2)
        if t > DUR - 1.5:
            frame = frame * max(0.0, (DUR - t) / 1.5)

        ff.stdin.write((np.clip(frame, 0, 1) * 255).astype(np.uint8).tobytes())
        if fi % 250 == 0:
            print("frame", fi, "/", n_frames, flush=True)

    ff.stdin.close()
    ff.wait()
    print("OK", OUT)


if __name__ == "__main__":
    main()
