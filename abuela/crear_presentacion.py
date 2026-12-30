"""Crea el homenaje para la abuela de 89 años a partir de las 3 partes de audio.

Genera:
  - Para_mi_Abuela_89_Audio.mp3   (audio completo unido, voz femenina)
  - Para_mi_Abuela_89.pptx        (presentación editable, 8 diapositivas)
  - Para_mi_Abuela_89_Video.mp4   (presentación en video con el audio sincronizado)
"""
import subprocess
import textwrap
from pathlib import Path

import imageio_ffmpeg
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

BASE = Path(__file__).parent
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
TMP = Path("/tmp/abuela_slides")
TMP.mkdir(parents=True, exist_ok=True)

FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
FONT_SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

W, H = 1280, 720
PAUSA = 0.9  # silencio entre partes del audio

# ---------------------------------------------------------------- textos
# Cada diapositiva: (tipo, titulo, cuerpo, texto_narrado_para_el_timing)
SLIDES = [
    ("portada", "Para mi abuela",
     "89 años… y ha vuelto a ser niña",
     "Para mi abuela, que hoy cumple ochenta y nueve años y ha vuelto a ser niña."),
    ("texto", None,
     "Hoy quiero dedicarte estas palabras, abuela, aunque sé que quizá no las "
     "entiendas todas. Pero no te las escribo solo para que las escuches: te las "
     "escribo para que las sientas, para que lleguen a ese lugar de tu corazón "
     "donde todavía vive la niña que hoy volvió a ser.",
     "Hoy quiero dedicarte estas palabras, abuela, aunque sé que quizá no las "
     "entiendas todas. Pero no te las escribo solo para que las escuches: te las "
     "escribo para que las sientas, para que lleguen a ese lugar de tu corazón "
     "donde todavía vive la niña que hoy volvió a ser."),
    ("texto", None,
     "A veces te vas lejos, por momentos no me conoces, y aunque duele, no me "
     "queda duda de que en algún rincón de tu alma sigo siendo tu nieta. Porque "
     "el amor que me diste no se borra con los años ni con el olvido. Ese amor "
     "quedó grabado en mí para siempre.",
     "A veces te vas lejos, por momentos no me conoces, y aunque duele, no me "
     "queda duda de que en algún rincón de tu alma sigo siendo tu nieta. Porque "
     "el amor que me diste no se borra con los años ni con el olvido. Ese amor "
     "quedó grabado en mí para siempre."),
    ("texto", None,
     "Me lo diste todo. Me diste tus manos cuando yo era pequeña, tus rezos "
     "cuando yo estaba lejos, tu sonrisa cuando el mundo se me hacía difícil. "
     "Me enseñaste a querer, a luchar y a no rendirme.",
     "Me lo diste todo. Me diste tus manos cuando yo era pequeña, tus rezos "
     "cuando yo estaba lejos, tu sonrisa cuando el mundo se me hacía difícil. "
     "Me enseñaste a querer, a luchar y a no rendirme."),
    ("texto", None,
     "Y ahora que tú has vuelto a ser niña, quiero que sepas que aquí estoy yo "
     "para cuidarte como tú me cuidaste. Si hoy te toca olvidar, yo voy a "
     "recordar por las dos. Si hoy te toca sentir miedo, yo voy a sostenerte la "
     "mano. Si hoy te toca volver a ser niña, yo voy a estar ahí, con el mismo "
     "amor con que tú estuviste conmigo.",
     "Y ahora que tú has vuelto a ser niña, quiero que sepas que aquí estoy yo "
     "para cuidarte como tú me cuidaste. Si hoy te toca olvidar, yo voy a "
     "recordar por las dos. Si hoy te toca sentir miedo, yo voy a sostenerte la "
     "mano. Si hoy te toca volver a ser niña, yo voy a estar ahí, con el mismo "
     "amor con que tú estuviste conmigo."),
    ("texto", None,
     "No importa si a veces no reconoces los rostros. Yo te reconozco a ti en "
     "cada gesto, en cada mirada perdida, en cada palabra tuya. Te reconozco en "
     "la mujer que me dio la vida y en la niña que hoy necesita que la abracen. "
     "Y te abrazo, abuela. Te abrazo con el alma.",
     "No importa si a veces no reconoces los rostros. Yo te reconozco a ti en "
     "cada gesto, en cada mirada perdida, en cada palabra tuya. Te reconozco en "
     "la mujer que me dio la vida y en la niña que hoy necesita que la abracen. "
     "Y te abrazo, abuela. Te abrazo con el alma."),
    ("texto", None,
     "Gracias por ser mi razón de ser. Gracias por darme todo, incluso ahora, "
     "cuando quizá no recuerdas cuánto me has dado. Tu amor sigue siendo el "
     "mismo, aunque a veces se pierda entre los días. Yo lo sigo sintiendo. Y lo "
     "seguiré sintiendo mientras la vida me alcance.",
     "Gracias por ser mi razón de ser. Gracias por darme todo, incluso ahora, "
     "cuando quizá no recuerdas cuánto me has dado. Tu amor sigue siendo el "
     "mismo, aunque a veces se pierda entre los días. Yo lo sigo sintiendo. Y lo "
     "seguiré sintiendo mientras la vida me alcance."),
    ("cierre", "Feliz cumpleaños,\nmi abuela hermosa",
     "Que Dios te bendiga siempre. No te pido que recuerdes: te pido que sientas "
     "que eres amada. Porque eres, y serás siempre, lo más grande de mi vida.",
     "Feliz cumpleaños, mi abuela hermosa. Que Dios te bendiga siempre. No te "
     "pido que recuerdes: te pido que sientas que eres amada. Porque eres, y "
     "serás siempre, lo más grande de mi vida. Con todo mi amor y mi eterna gratitud."),
]
# Diapositiva -> parte de audio (0,1,2)
GRUPOS = [(0, 1, 2), (3, 4), (5, 6, 7)]


def run(*args):
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args],
                   check=True)


def unir_audio():
    """Une las 3 partes con una pausa entre ellas -> MP3 final."""
    wavs = []
    for i in (1, 2, 3):
        wav = TMP / f"parte{i}.wav"
        run("-i", str(BASE / f"audio_parte{i}.mp3"),
            "-ar", "44100", "-ac", "1", str(wav))
        wavs.append(wav)
    sil = TMP / "silencio.wav"
    run("-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(PAUSA), str(sil))
    lst = TMP / "lista.txt"
    orden = [wavs[0], sil, wavs[1], sil, wavs[2]]
    lst.write_text("".join(f"file '{w}'\n" for w in orden))
    out = BASE / "Para_mi_Abuela_89_Audio.mp3"
    run("-f", "concat", "-safe", "0", "-i", str(lst),
        "-c:a", "libmp3lame", "-b:a", "192k", str(out))
    return out


def duraciones():
    return [MP3(str(BASE / f"audio_parte{i}.mp3")).info.length for i in (1, 2, 3)]


def tiempos(durs):
    """(inicio, fin) de cada diapositiva repartiendo cada parte por caracteres."""
    inicios_parte = [0.0, durs[0] + PAUSA, durs[0] + PAUSA + durs[1] + PAUSA]
    res = [None] * len(SLIDES)
    for pi, grupo in enumerate(GRUPOS):
        total = sum(len(SLIDES[i][3]) for i in grupo)
        t = inicios_parte[pi]
        for i in grupo:
            d = durs[pi] * len(SLIDES[i][3]) / total
            res[i] = (t, t + d)
            t += d
    return res


# ---------------------------------------------------------------- imágenes
def preparar_fondos():
    foto = Image.open(BASE / "fondo_abuela.jpg").convert("RGB")
    # Paisaje (centrado en las manos) para portada / cierre
    paisaje = ImageOps.fit(foto, (W, H), Image.LANCZOS, centering=(0.5, 0.58))
    paisaje_path = TMP / "fondo_paisaje.jpg"
    paisaje.save(paisaje_path, quality=90)
    # Fondo suave para las diapositivas de texto: foto desenfocada y muy clara
    suave = ImageOps.fit(foto, (W, H), Image.LANCZOS, centering=(0.5, 0.58))
    suave = suave.filter(ImageFilter.GaussianBlur(14))
    crema = Image.new("RGB", (W, H), (253, 248, 238))
    suave = Image.blend(crema, ImageEnhance.Brightness(suave).enhance(1.25), 0.16)
    suave_path = TMP / "fondo_contenido.jpg"
    suave.save(suave_path, quality=90)
    return paisaje_path, suave_path


def wrap(draw, texto, font, max_w):
    lineas, cur = [], ""
    for w in texto.split():
        prueba = (cur + " " + w).strip()
        if draw.textlength(prueba, font=font) <= max_w:
            cur = prueba
        else:
            lineas.append(cur)
            cur = w
    if cur:
        lineas.append(cur)
    return lineas


def texto_centrado(draw, x, y, lineas, font, fill, line_h=None, shadow=False):
    line_h = line_h or int(font.size * 1.45)
    for ln in lineas:
        w = draw.textlength(ln, font=font)
        if shadow:
            draw.text((x - w / 2 + 2, y + 2), ln, font=font, fill=(0, 0, 0, 130))
        draw.text((x - w / 2, y), ln, font=font, fill=fill)
        y += line_h
    return y


def slide_portada(paisaje):
    img = Image.open(paisaje).convert("RGB")
    # Degradado oscuro abajo para leer el título
    oscuro = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(oscuro)
    for yy in range(H):
        a = int(max(0, (yy - H * 0.38) / (H * 0.62)) * 165)
        d.line([(0, yy), (W, yy)], fill=(40, 20, 10, a))
    img = Image.alpha_composite(img.convert("RGBA"), oscuro).convert("RGB")
    d = ImageDraw.Draw(img)
    f_kicker = ImageFont.truetype(FONT_SANS_B, 30)
    f_tit = ImageFont.truetype(FONT_SERIF_B, 92)
    f_sub = ImageFont.truetype(FONT_SERIF, 44)
    texto_centrado(d, W / 2, 432, ["F E L I Z   C U M P L E A Ñ O S"], f_kicker, (255, 226, 170), shadow=True)
    texto_centrado(d, W / 2, 478, ["Para mi abuela"], f_tit, (255, 255, 255), shadow=True)
    texto_centrado(d, W / 2, 592, ["89 años… y ha vuelto a ser niña"], f_sub, (255, 240, 214), shadow=True)
    return img


def slide_texto(fondo, cuerpo, numero):
    img = Image.open(fondo).convert("RGB")
    d = ImageDraw.Draw(img)
    # Marco dorado fino
    d.rounded_rectangle((34, 34, W - 34, H - 34), radius=26, outline=(190, 150, 90), width=3)
    d.rounded_rectangle((46, 46, W - 46, H - 46), radius=20, outline=(214, 182, 120), width=1)
    # Corazón / adorno superior
    f_ad = ImageFont.truetype(FONT_SERIF, 34)
    texto_centrado(d, W / 2, 66, ["♥"], f_ad, (178, 106, 90))
    # Cuerpo con tamaño adaptable
    size = 40
    while size > 24:
        f = ImageFont.truetype(FONT_SERIF, size)
        lineas = wrap(d, cuerpo, f, W - 280)
        if len(lineas) * int(size * 1.5) <= H - 250:
            break
        size -= 2
    y = (H - len(lineas) * int(size * 1.5)) / 2 + 18
    texto_centrado(d, W / 2, y, lineas, f, (74, 52, 38))
    # Pie
    f_pie = ImageFont.truetype(FONT_SANS, 22)
    texto_centrado(d, W / 2, H - 82, [f"Para mi abuela · 89 años   —   {numero} / 8"], f_pie, (150, 118, 84))
    return img


def slide_cierre(paisaje):
    # Solo el fondo con degradado (sin el texto de portada)
    img = Image.open(paisaje).convert("RGB")
    oscuro = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d0 = ImageDraw.Draw(oscuro)
    for yy in range(H):
        a = int(max(0, (yy - H * 0.30) / (H * 0.70)) * 175)
        d0.line([(0, yy), (W, yy)], fill=(40, 20, 10, a))
    img = Image.alpha_composite(img.convert("RGBA"), oscuro).convert("RGB")
    d = ImageDraw.Draw(img)
    f_tit = ImageFont.truetype(FONT_SERIF_B, 64)
    f_cuerpo = ImageFont.truetype(FONT_SERIF, 34)
    f_firma = ImageFont.truetype(FONT_SERIF, 40)
    y = texto_centrado(d, W / 2, 292, ["Feliz cumpleaños,", "mi abuela hermosa"], f_tit, (255, 255, 255), line_h=76, shadow=True)
    cuerpo = ("Que Dios te bendiga siempre. No te pido que recuerdes: te pido que "
              "sientas que eres amada. Porque eres, y serás siempre, lo más "
              "grande de mi vida.")
    lineas = wrap(d, cuerpo, f_cuerpo, W - 320)
    y = texto_centrado(d, W / 2, y + 18, lineas, f_cuerpo, (255, 240, 214), shadow=True)
    texto_centrado(d, W / 2, y + 22, ["Con todo mi amor y mi eterna gratitud"], f_firma, (255, 255, 255), shadow=True)
    return img


def render_slides(paisaje, suave):
    imgs = []
    for i, (tipo, titulo, cuerpo, _n) in enumerate(SLIDES):
        if tipo == "portada":
            img = slide_portada(paisaje)
        elif tipo == "cierre":
            img = slide_cierre(paisaje)
        else:
            img = slide_texto(suave, cuerpo, i + 1)
        p = TMP / f"slide_{i+1}.png"
        img.save(p)
        imgs.append(Image.open(p).convert("RGB"))
    return imgs


# ---------------------------------------------------------------- PPTX
def crear_pptx(paisaje, suave, tiempos_slides):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    DORADO = RGBColor(0x8A, 0x6D, 0x3B)
    TEXTO = RGBColor(0x4A, 0x34, 0x26)
    CREMA = RGBColor(0xFF, 0xF0, 0xD6)

    def caja(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        return tf

    def par(tf, texto, size, color, bold=False, italic=False, primera=False, espacio=12):
        p = tf.paragraphs[0] if primera else tf.add_paragraph()
        p.text = texto
        p.alignment = PP_ALIGN.CENTER
        p.space_after = Pt(espacio)
        p.line_spacing = 1.25
        for r in p.runs:
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = italic
            r.font.name = "Georgia"
            r.font.color.rgb = color
        return p

    for i, (tipo, titulo, cuerpo, _n) in enumerate(SLIDES):
        slide = prs.slides.add_slide(blank)
        fondo = paisaje if tipo in ("portada", "cierre") else suave
        slide.shapes.add_picture(str(fondo), 0, 0, prs.slide_width, prs.slide_height)
        ini, fin = tiempos_slides[i]
        mm = f"{int(ini // 60)}:{int(ini % 60):02d}"
        slide.notes_slide.notes_text_frame.text = (
            f"Diapositiva {i+1} de 8. En el video aparece a los {mm} "
            f"(dura aprox. {fin-ini:.0f} s). Para usar solo el PowerPoint: "
            "Inserta el audio una sola vez en la diapositiva 1 (Insertar > Audio), "
            "ponlo en 'Reproducir en segundo plano' y avanza a mano (o con tecla "
            "Espacio) siguiendo estos tiempos. Puedes borrar esta nota."
        )
        if tipo == "portada":
            tf = caja(slide, 1.2, 4.55, 10.93, 2.6)
            par(tf, "F E L I Z   C U M P L E A Ñ O S", 20, RGBColor(0xFF, 0xE2, 0xAA), bold=True, primera=True)
            par(tf, "Para mi abuela", 54, RGBColor(0xFF, 0xFF, 0xFF), bold=True, espacio=4)
            par(tf, "89 años… y ha vuelto a ser niña", 28, CREMA)
        elif tipo == "cierre":
            tf = caja(slide, 1.5, 3.9, 10.33, 3.3)
            par(tf, "Feliz cumpleaños, mi abuela hermosa", 40, RGBColor(0xFF, 0xFF, 0xFF), bold=True, primera=True)
            par(tf, cuerpo, 20, CREMA)
            par(tf, "Con todo mi amor y mi eterna gratitud", 24, RGBColor(0xFF, 0xFF, 0xFF), italic=True)
        else:
            tf = caja(slide, 1.9, 1.5, 9.53, 4.6, anchor=MSO_ANCHOR.MIDDLE)
            par(tf, "♥", 22, RGBColor(0xB2, 0x6A, 0x5A), primera=True, espacio=18)
            par(tf, cuerpo, 27, TEXTO)
            tf2 = caja(slide, 1.2, 6.85, 10.93, 0.4)
            par(tf2, f"Para mi abuela · 89 años   —   {i+1} / 8", 12, DORADO, primera=True, espacio=0)

    out = BASE / "Para_mi_Abuela_89.pptx"
    prs.save(str(out))
    return out


# ---------------------------------------------------------------- video
def crear_video(imgs, tiempos_slides, audio, dur_total):
    import numpy as np

    fps = 25
    arrs = [np.asarray(im).astype(np.float32) / 255.0 for im in imgs]
    n = int(dur_total * fps)

    def frame_en(idx, progreso):
        """Imagen de la diapositiva idx con zoom suave (1.00 -> 1.05)."""
        z = 1.0 + 0.05 * progreso
        cw, ch = int(W / z), int(H / z)
        x0, y0 = (W - cw) // 2, (H - ch) // 2
        crop = imgs[idx].crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)
        return np.asarray(crop).astype(np.float32) / 255.0

    proc = subprocess.Popen(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
         "-i", str(audio), "-map", "0:v", "-map", "1:a",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-t", f"{dur_total:.2f}",
         "-movflags", "+faststart", str(BASE / "Para_mi_Abuela_89_Video.mp4")],
        stdin=subprocess.PIPE)

    TRANS = 0.7
    for fi in range(n):
        t = fi / fps
        # Diapositiva actual
        idx = 0
        for i, (a, b) in enumerate(tiempos_slides):
            if a <= t < b:
                idx = i
                break
            if t >= b:
                idx = i
        a, b = tiempos_slides[idx]
        prog = min(1.0, max(0.0, (t - a) / max(0.01, b - a)))
        frame = frame_en(idx, prog)
        # Fundido entre diapositivas
        if idx + 1 < len(tiempos_slides):
            borde = tiempos_slides[idx + 1][0]
            if borde - TRANS <= t < borde:
                alfa = (t - (borde - TRANS)) / TRANS
                frame = frame * (1 - alfa) + frame_en(idx + 1, 0.0) * alfa
        # Fundidos de entrada / salida
        if t < 1.0:
            frame *= t / 1.0
        if t > dur_total - 1.4:
            frame *= max(0.0, (dur_total - t) / 1.4)
        proc.stdin.write((np.clip(frame, 0, 1) * 255).astype(np.uint8).tobytes())
        if fi % 500 == 0:
            print(f"  frame {fi}/{n}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("OK video")


def main():
    print("1/4 Uniendo el audio…")
    audio = unir_audio()
    durs = duraciones()
    print("   duraciones por parte:", [round(d, 1) for d in durs])
    ts = tiempos(durs)
    for i, (a, b) in enumerate(ts):
        print(f"   slide {i+1}: {a:6.1f} – {b:6.1f} s")
    print("2/4 Preparando fondos y diapositivas…")
    paisaje, suave = preparar_fondos()
    imgs = render_slides(paisaje, suave)
    print("3/4 Creando PowerPoint…")
    crear_pptx(paisaje, suave, ts)
    print("4/4 Renderizando video (tarda unos minutos)…")
    dur_total = sum(durs) + 2 * PAUSA + 1.6
    crear_video(imgs, ts, audio, dur_total)
    print("LISTO: audio + pptx + video en", BASE)


if __name__ == "__main__":
    main()
