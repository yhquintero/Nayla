"""Versión 2 del homenaje para Manuela (89 años).

Cambios respecto a la v1:
  - Voz personalizada: Manuela, las cuatro generaciones y firma de Yunaisy.
  - Fondo musical instrumental (piano suave + pad de cuerdas, sintetizado)
    mezclado bajo la voz con *ducking* automático y fundidos de entrada/salida.
  - 9 diapositivas: portada "Para Manuela", textos de la dedicatoria,
    diapositiva familiar (Manuela, Julia, Yunaisy, Bianka y Valeria) y cierre.

Genera en abuela/:
  - Para_Manuela_89_Propuesta4_Audio_con_Musica.mp3   (voz + música, para el PowerPoint)
  - Para_Manuela_89_Propuesta4_Audio_solo_voz.mp3
  - Para_Manuela_89.pptx
  - Para_Manuela_89_Propuesta4_Video.mp4              (video listo para enviar)
  - Para_Manuela_89_Propuesta4_Lamina_Cierre.png      (lámina imprimible para enmarcar)
"""
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

BASE = Path(__file__).parent
V2 = BASE / "propuesta3"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
TMP = Path("/tmp/abuela_propuesta4")
TMP.mkdir(parents=True, exist_ok=True)

FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
FONT_SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

W, H = 1280, 720
SR = 44100
LEAD = 2.5    # música sola antes de la primera palabra
PAUSA = 1.1   # pausa entre partes de la narración
TAIL = 5.5    # música sola al final, con la última diapositiva

# ---------------------------------------------------------------- textos
# (tipo, título, cuerpo, texto narrado para calcular el timing)
SLIDES = [
    ("portada", "Para Manuela",
     "89 años… de Yunaisy, tu nieta, con todo mi amor",
     "Para Manuela, mi abuela, mi razón de ser."),
    ("texto", None,
     "Hoy, cuando cumples 89 años, no puedo evitar sentir un nudo en la "
     "garganta y una inmensa gratitud en el corazón. Porque tú no solo eres "
     "mi abuela: eres mi raíz, mi refugio y mi ejemplo.",
     "Hoy, cuando cumples ochenta y nueve años, no puedo evitar sentir un "
     "nudo en la garganta y una inmensa gratitud en el corazón. Porque tú no "
     "solo eres mi abuela: eres mi raíz, mi refugio y mi ejemplo."),
    ("foto", "Hoy te habla toda tu familia, unida por el amor que sembraste en nosotras.",
     "8.jpeg",
     "Y hoy no te hablo solo yo: te habla toda tu familia, unida por el amor que sembraste en nosotras."),
    ("texto", None,
     "Me lo diste todo: tu tiempo, tus cuidados, tus rezos silenciosos, tus "
     "consejos dichos con dulzura y tus manos, siempre dispuestas a sostenerme.",
     "Me lo diste todo: tu tiempo, tus cuidados, tus rezos silenciosos, tus "
     "consejos dichos con dulzura y tus manos, siempre dispuestas a sostenerme."),
    ("foto", "Cada recuerdo de mi infancia tiene tu nombre, tu olor, tu voz.",
     "5.jpeg",
     "Cada recuerdo de mi infancia tiene tu nombre, tu olor y tu voz. Y cada paso que doy como adulto lleva impreso tu legado."),
    ("texto", None,
     "A los 89 años, sigues siendo la mujer más fuerte y tierna que conozco. "
     "Admiro tu entereza, tu sonrisa que no se apaga y tu capacidad de amar sin condiciones.",
     "A los ochenta y nueve años, sigues siendo la mujer más fuerte y tierna "
     "que conozco. Admiro tu entereza, tu sonrisa que no se apaga y tu capacidad de amar sin condiciones."),
    ("foto", "Eres testigo de casi un siglo de historias…",
     "13.jpeg",
     "Eres testigo de casi un siglo de historias, y aun así, tu corazón sigue latiendo con la misma generosidad de siempre."),
    ("texto", None,
     "Gracias, abuela, por ser mi razón de ser. Gracias por enseñarme a querer, "
     "a luchar y a no rendirme. Y ahora que has vuelto a ser niña, quiero que "
     "sepas que aquí estamos nosotras para cuidarte como tú nos cuidaste. Si hoy "
     "te toca olvidar, nosotras recordaremos por ti. Si hoy te toca sentir miedo, "
     "te sostendremos la mano.",
     "Gracias, abuela, por ser mi razón de ser. Gracias por enseñarme a querer, "
     "a luchar y a no rendirme. Y ahora que has vuelto a ser niña, quiero que "
     "sepas que aquí estamos nosotras para cuidarte como tú nos cuidaste. Si hoy "
     "te toca olvidar, nosotras recordaremos por ti. Si hoy te toca sentir miedo, "
     "te sostendremos la mano."),
    ("foto", "Si hoy te toca olvidar, nosotras recordaremos por ti.",
     "18.jpeg",
     "Si hoy te toca olvidar, nosotras recordaremos por ti. Si hoy te toca sentir miedo, te sostendremos la mano."),
    ("foto", "Tu amor quedó grabado en nosotras para siempre.",
     "10.jpeg",
     "Porque tu amor nunca se borra: quedó grabado en nosotras para siempre."),
    ("voces", None, None,
     "Por eso hoy queremos decirte, cada una a su manera, cuánto te amamos. "
     "Julia, tu hija, te dice que eres su orgullo y su ejemplo, y que todo lo "
     "bueno que hay en ella nació de tus manos. Yo, Yunaisy, tu nieta, te digo "
     "que eres mi raíz y mi refugio, y que llevaré tu amor conmigo siempre."),
    ("foto", "Bianka y Valeria llevan un pedacito de tu ternura, de tu fuerza y de tu sonrisa.",
     "15.jpeg",
     "Y Bianka y Valeria, tus bisnietas, te dicen que en cada una de ellas vive un pedacito de tu ternura, de tu fuerza y de tu sonrisa."),
    ("collage", None, None,
     "Hoy celebramos tu vida, Manuela."),
    ("collage2", None, None,
     "Celebramos tus ochenta y nueve años y el privilegio inmenso de tenerte."),
    ("cierre", "Feliz cumpleaños, mi abuela hermosa",
     "Que Dios te bendiga siempre y que nunca te falte amor, salud ni compañía, "
     "porque si tú estás bien, nuestro mundo está en paz. Te amamos con el alma, hoy y siempre.",
     "Feliz cumpleaños, mi abuela hermosa. Que Dios te bendiga siempre y que "
     "nunca te falte amor, salud ni compañía, porque si tú estás bien, nuestro "
     "mundo está en paz. Te amamos con el alma, hoy y siempre. Con todo nuestro "
     "amor, Julia, Yunaisy, Bianka y Valeria."),
]
GRUPOS = [(0, 1, 2), (3, 4), (5, 6), (7, 8, 9), (10, 11), (12, 13, 14)]  # diapositivas por parte de audio
FAMILIA = [("Manuela", "la abuela · hoy celebramos tus 89 años"),
           ("Julia", "su hija"),
           ("Yunaisy", "su nieta"),
           ("Bianka y Valeria", "sus bisnietas")]


def run(*args):
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def duraciones():
    return [MP3(str(V2 / f"audio_parte{i}.mp3")).info.length for i in range(1, 7)]


def tiempos(durs):
    """(inicio, fin) por diapositiva, repartiendo cada parte por caracteres."""
    inicios, t = [], LEAD
    for d in durs:
        inicios.append(t)
        t += d + PAUSA
    res = [None] * len(SLIDES)
    for pi, grupo in enumerate(GRUPOS):
        total = sum(len(SLIDES[i][3]) for i in grupo)
        tt = inicios[pi]
        for i in grupo:
            d = durs[pi] * len(SLIDES[i][3]) / total
            res[i] = (tt, tt + d)
            tt += d
    return res


# ---------------------------------------------------------------- música
def midi_a_freq(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tono_piano(freq, dur):
    """Nota con armónicos y decaimiento, estilo piano suave."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.exp(-t * 2.1) * (1 - np.exp(-t * 60))
    onda = np.zeros(n)
    for k, amp in enumerate([1.0, 0.5, 0.26, 0.13, 0.06], start=1):
        onda += amp * np.sin(2 * np.pi * freq * k * t)
    return onda * env


def tono_pad(freq, dur):
    """Colchón de cuerdas: fundamental + armónico débil, con coro ligero."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    ataque = np.minimum(1.0, t / 0.9)
    salida = np.ones(n)
    cola = int(1.2 * SR)
    salida[-cola:] = np.linspace(1.0, 0.25, cola)
    env = ataque * salida
    onda = (np.sin(2 * np.pi * freq * t)
            + 0.35 * np.sin(2 * np.pi * freq * 2 * t)
            + 0.12 * np.sin(2 * np.pi * freq * 3 * t)
            + 0.5 * np.sin(2 * np.pi * freq * 1.003 * t))
    return onda * env * 0.35


def crear_musica(dur_total):
    """Fondo instrumental: progresión D–Bm–G–A, pad + arpegios de piano."""
    n = int(dur_total * SR)
    izq = np.zeros(n)
    der = np.zeros(n)

    def sumar(senal, inicio, ganancia=1.0, pan=0.0):
        i0 = int(inicio * SR)
        i1 = min(n, i0 + len(senal))
        if i0 >= n:
            return
        izq[i0:i1] += senal[:i1 - i0] * ganancia * (1 - max(0.0, pan) * 0.6)
        der[i0:i1] += senal[:i1 - i0] * ganancia * (1 - max(0.0, -pan) * 0.6)

    acordes = [(50, 4), (47, 3), (43, 4), (45, 4)]  # raíz MIDI, tercera (D, Bm, G, A)
    patrones = [[0, 1, 2, 3, 2, 1, 2, 3],
                [3, 2, 1, 2, 3, 2, 1, 0],
                [1, 2, 3, 2, 1, 2, 3, 2]]
    DUR_ACORDE = 4.0
    t0, vuelta = 0.0, 0
    while t0 < dur_total:
        patron = patrones[vuelta % len(patrones)]
        for ci, (raiz, tercera) in enumerate(acordes):
            inicio = t0 + ci * DUR_ACORDE
            if inicio >= dur_total:
                break
            tonos = [raiz, raiz + tercera, raiz + 7, raiz + 12]
            # Pad de cuerdas + bajo suave
            for midi in tonos:
                sumar(tono_pad(midi_a_freq(midi), DUR_ACORDE + 0.4), inicio, 0.55)
            sumar(tono_piano(midi_a_freq(raiz - 12), 2.8), inicio, 0.5)
            # Arpegio de piano (melodía principal, muy suave)
            for paso, idx in enumerate(patron):
                midi = tonos[idx] + 12
                sumar(tono_piano(midi_a_freq(midi), 1.1),
                      inicio + paso * 0.5, 0.34, pan=(-0.25 if paso % 2 else 0.25))
        t0 += DUR_ACORDE * len(acordes)
        vuelta += 1

    # Reverberación simple ( ecos cortos y débiles )
    def eco(x, retardo, gan):
        d = int(retardo * SR)
        y = x.copy()
        y[d:] += x[:-d] * gan
        return y
    izq = eco(eco(izq, 0.19, 0.16), 0.37, 0.08)
    der = eco(eco(der, 0.23, 0.16), 0.41, 0.08)

    musica = np.stack([izq, der], axis=1)
    pico = np.max(np.abs(musica))
    if pico > 0:
        musica *= 0.60 / pico
    return musica


def leer_wav_mono(ruta):
    with wave.open(str(ruta)) as w:
        datos = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
        canales = w.getnchannels()
        if canales > 1:
            datos = datos[::canales]
        return datos.astype(np.float32) / 32768.0


def escribir_wav(ruta, estereo):
    datos = np.clip(estereo, -1, 1)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((datos * 32767).astype("<i2").tobytes())


def unir_narracion(dur_total):
    """Voz completa (con silencios de entrada/pausas/final) como wav mono."""
    partes = []
    for i in range(1, 7):
        wav = TMP / f"voz{i}.wav"
        run("-i", str(V2 / f"audio_parte{i}.mp3"), "-ar", str(SR), "-ac", "1", str(wav))
        partes.append(leer_wav_mono(wav))
    segs = [np.zeros(int(LEAD * SR), dtype=np.float32)]
    for p in partes:
        segs.append(p)
        segs.append(np.zeros(int(PAUSA * SR), dtype=np.float32))
    segs.append(np.zeros(int(TAIL * SR), dtype=np.float32))
    voz = np.concatenate(segs)
    if len(voz) < int(dur_total * SR):
        voz = np.pad(voz, (0, int(dur_total * SR) - len(voz)))
    return voz[:int(dur_total * SR)]


def mezclar(voz, dur_total):
    """Mezcla la voz con la música: ducking suave + fundidos."""
    musica = crear_musica(dur_total)
    # Detección de voz por bloques de 50 ms y suavizado de la ganancia
    bloque = int(SR * 0.05)
    nb = int(np.ceil(len(voz) / bloque))
    gan_bloques = np.ones(nb)
    for b in range(nb):
        seg = voz[b * bloque:(b + 1) * bloque]
        if len(seg) and np.sqrt(np.mean(seg ** 2)) > 0.02:
            gan_bloques[b] = 0.42
    kernel = np.ones(11) / 11
    for _ in range(2):
        gan_bloques = np.convolve(np.pad(gan_bloques, (5, 5), mode="edge"), kernel, mode="valid")
    gan = np.repeat(gan_bloques, bloque)[:len(voz)]
    # Fundidos de entrada (1,8 s) y salida (últimos 5 s)
    fundido = np.ones(len(voz))
    fi = int(1.8 * SR)
    fundido[:fi] = np.linspace(0, 1, fi)
    fo = int(5.0 * SR)
    fundido[-fo:] = np.linspace(1, 0.04, fo)
    musica_ajustada = musica * (gan * fundido * 0.95)[:, None]
    mezcla = musica_ajustada.copy()
    mezcla[:, 0] += voz * 0.96
    mezcla[:, 1] += voz * 0.96
    # Protección contra clipping bajando solo la música si hace falta
    while np.max(np.abs(mezcla)) > 0.97:
        musica_ajustada *= 0.9
        mezcla = musica_ajustada.copy()
        mezcla[:, 0] += voz * 0.96
        mezcla[:, 1] += voz * 0.96
    return mezcla


# ---------------------------------------------------------------- imágenes
def aggiornar_fondo(paisaje_path):
    """Degradado oscuro inferior reutilizable para portada y cierre."""
    img = Image.open(paisaje_path).convert("RGB")
    oscuro = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(oscuro)
    for yy in range(H):
        a = int(max(0, (yy - H * 0.28) / (H * 0.72)) * 180)
        d.line([(0, yy), (W, yy)], fill=(40, 20, 10, a))
    return Image.alpha_composite(img.convert("RGBA"), oscuro).convert("RGB")


def preparar_fondos():
    foto = Image.open(BASE / "fondo_abuela.jpg").convert("RGB")
    paisaje = ImageOps.fit(foto, (W, H), Image.LANCZOS, centering=(0.5, 0.58))
    pp = TMP / "fondo_paisaje.jpg"
    paisaje.save(pp, quality=90)
    suave = paisaje.filter(ImageFilter.GaussianBlur(14))
    crema = Image.new("RGB", (W, H), (253, 248, 238))
    suave = Image.blend(crema, ImageEnhance.Brightness(suave).enhance(1.25), 0.16)
    sp = TMP / "fondo_contenido.jpg"
    suave.save(sp, quality=90)
    return pp, sp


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
    img = aggiornar_fondo(paisaje)
    d = ImageDraw.Draw(img)
    texto_centrado(d, W / 2, 420, ["F E L I Z   C U M P L E A Ñ O S"],
                   ImageFont.truetype(FONT_SANS_B, 30), (255, 226, 170), shadow=True)
    texto_centrado(d, W / 2, 466, ["Para Manuela"],
                   ImageFont.truetype(FONT_SERIF_B, 92), (255, 255, 255), shadow=True)
    texto_centrado(d, W / 2, 584, ["89 años… de Yunaisy, tu nieta, con todo mi amor"],
                   ImageFont.truetype(FONT_SERIF, 44), (255, 240, 214), shadow=True)
    return img


def marco(d):
    d.rounded_rectangle((34, 34, W - 34, H - 34), radius=26, outline=(190, 150, 90), width=3)
    d.rounded_rectangle((46, 46, W - 46, H - 46), radius=20, outline=(214, 182, 120), width=1)


def pie(d, numero):
    texto_centrado(d, W / 2, H - 82, [f"Manuela · 89 años   —   {numero} / 15"],
                   ImageFont.truetype(FONT_SANS, 22), (150, 118, 84))


def slide_texto(fondo, cuerpo, numero):
    img = Image.open(fondo).convert("RGB")
    d = ImageDraw.Draw(img)
    marco(d)
    texto_centrado(d, W / 2, 66, ["♥"], ImageFont.truetype(FONT_SERIF, 34), (178, 106, 90))
    size = 40
    while size > 24:
        f = ImageFont.truetype(FONT_SERIF, size)
        lineas = wrap(d, cuerpo, f, W - 280)
        if len(lineas) * int(size * 1.5) <= H - 250:
            break
        size -= 2
    y = (H - len(lineas) * int(size * 1.5)) / 2 + 18
    texto_centrado(d, W / 2, y, lineas, f, (74, 52, 38))
    pie(d, numero)
    return img


def slide_familia(fondo, numero):
    img = Image.open(fondo).convert("RGB")
    d = ImageDraw.Draw(img)
    marco(d)
    texto_centrado(d, W / 2, 70, ["♥"], ImageFont.truetype(FONT_SERIF, 34), (178, 106, 90))
    y = texto_centrado(d, W / 2, 108, ["Cuatro generaciones, un mismo amor"],
                       ImageFont.truetype(FONT_SERIF_B, 48), (94, 64, 40))
    f_nom = ImageFont.truetype(FONT_SERIF_B, 40)
    f_rel = ImageFont.truetype(FONT_SERIF, 25)
    yy = y + 26
    for k, (nombre, relacion) in enumerate(FAMILIA):
        texto_centrado(d, W / 2, yy, [nombre], f_nom, (74, 52, 38))
        texto_centrado(d, W / 2, yy + 47, [relacion], f_rel, (150, 108, 72))
        if k < len(FAMILIA) - 1:  # puntito entre generaciones, sin cruzar el texto
            d.ellipse([W / 2 - 6, yy + 88, W / 2 + 6, yy + 100], fill=(178, 106, 90))
        yy += 104
    pie(d, numero)
    return img


def slide_cierre(paisaje):
    img = aggiornar_fondo(paisaje)
    d = ImageDraw.Draw(img)
    y = texto_centrado(d, W / 2, 250, ["Feliz cumpleaños,", "mi abuela hermosa"],
                       ImageFont.truetype(FONT_SERIF_B, 64), (255, 255, 255), line_h=74, shadow=True)
    cuerpo = ("Que Dios te bendiga siempre. No te pido que recuerdes: te pido que "
              "sientas que eres amada. Porque eres, y serás siempre, lo más "
              "grande de mi vida.")
    f_cuerpo = ImageFont.truetype(FONT_SERIF, 33)
    y = texto_centrado(d, W / 2, y + 14, wrap(d, cuerpo, f_cuerpo, W - 340),
                       f_cuerpo, (255, 240, 214), shadow=True)
    y = texto_centrado(d, W / 2, y + 16, ["Con todo mi amor y mi eterna gratitud"],
                       ImageFont.truetype(FONT_SERIF, 38), (255, 255, 255), shadow=True)
    texto_centrado(d, W / 2, y + 6, ["— Yunaisy —"],
                   ImageFont.truetype(FONT_SERIF_B, 38), (255, 226, 170), shadow=True)
    return img



FOTOS_DIR = BASE / "fotos"
VOCES = [
    ("Julia · tu hija",
     "Eres su orgullo y su ejemplo, y todo lo bueno que hay en ella nació de tus manos."),
    ("Yunaisy · tu nieta",
     "Eres mi raíz y mi refugio, y llevaré tu amor conmigo siempre."),
    ("Bianka y Valeria · tus bisnietas",
     "En cada una de ellas vive un pedacito de tu ternura, de tu fuerza y de tu sonrisa."),
]
COLLAGE_FOTOS = ["1.jpeg", "2.jpeg", "4.jpeg", "6.jpeg", "7.jpeg", "9.jpeg", "11.jpeg"]


def foto_centro(nombre, recortar_abajo=0.0):
    """Foto real centrada estilo marco, con su versión desenfocada de fondo."""
    foto = Image.open(FOTOS_DIR / nombre).convert("RGB")
    if recortar_abajo:
        foto = foto.crop((0, 0, foto.width, int(foto.height * (1 - recortar_abajo))))
    fondo = ImageOps.fit(foto, (W, H), Image.LANCZOS, centering=(0.5, 0.38))
    fondo = ImageEnhance.Brightness(fondo.filter(ImageFilter.GaussianBlur(16))).enhance(0.72)
    escala = min(620 / foto.width, (H - 28) / foto.height)
    pw, ph = int(foto.width * escala), int(foto.height * escala)
    foto_r = foto.resize((pw, ph), Image.LANCZOS)
    x, y = (W - pw) // 2, (H - ph) // 2
    img = fondo.convert("RGBA")
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    ds.rounded_rectangle((x + 12, y + 14, x + pw + 12, y + ph + 14), radius=18, fill=(0, 0, 0, 110))
    img = Image.alpha_composite(img, sombra)
    img.paste(foto_r, (x, y))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x - 5, y - 5, x + pw + 5, y + ph + 5), radius=18, outline=(255, 248, 235), width=10)
    return img.convert("RGB")


def degradado(img, inicio_frac, alpha=180):
    oscuro = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(oscuro)
    for yy in range(H):
        a = int(max(0, (yy - H * inicio_frac) / (H * (1 - inicio_frac))) * alpha)
        d.line([(0, yy), (W, yy)], fill=(40, 20, 10, a))
    return Image.alpha_composite(img.convert("RGBA"), oscuro).convert("RGB")


def slide_portada_foto():
    img = degradado(foto_centro("3.jpeg"), 0.36, 165)
    d = ImageDraw.Draw(img)
    texto_centrado(d, W / 2, 420, ["F E L I Z   C U M P L E A Ñ O S"],
                   ImageFont.truetype(FONT_SANS_B, 30), (255, 226, 170), shadow=True)
    texto_centrado(d, W / 2, 466, ["Para Manuela"],
                   ImageFont.truetype(FONT_SERIF_B, 92), (255, 255, 255), shadow=True)
    texto_centrado(d, W / 2, 584, ["89 años… de Yunaisy, tu nieta, con todo mi amor"],
                   ImageFont.truetype(FONT_SERIF, 44), (255, 240, 214), shadow=True)
    return img


def slide_foto(caption, nombre):
    img = degradado(foto_centro(nombre), 0.78, 190)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT_SERIF_B, 36)
    lineas = wrap(d, caption, f, W - 260)
    y = H - 158 + max(0, (96 - len(lineas) * 50)) // 2
    texto_centrado(d, W / 2, y, lineas, f, (255, 255, 255), line_h=50, shadow=True)
    return img


def slide_voces(fondo, numero):
    img = Image.open(fondo).convert("RGB")
    d = ImageDraw.Draw(img)
    marco(d)
    texto_centrado(d, W / 2, 64, ["♥"], ImageFont.truetype(FONT_SERIF, 34), (178, 106, 90))
    y = texto_centrado(d, W / 2, 100, ["Cada una a su manera, cuánto te amamos"],
                       ImageFont.truetype(FONT_SERIF_B, 44), (94, 64, 40))
    yy = y + 22
    for quien, frase in VOCES:
        yy = texto_centrado(d, W / 2, yy, [quien],
                            ImageFont.truetype(FONT_SERIF_B, 30), (150, 108, 72))
        f = ImageFont.truetype(FONT_SERIF, 25)
        yy = texto_centrado(d, W / 2, yy + 8, wrap(d, frase, f, W - 340),
                            f, (74, 52, 38), line_h=38) + 22
    pie(d, numero)
    return img


def slide_collage():
    img = Image.new("RGB", (W, H), (253, 248, 238))
    d = ImageDraw.Draw(img)
    texto_centrado(d, W / 2, 20, ["Una vida llena de amor"],
                   ImageFont.truetype(FONT_SERIF_B, 38), (94, 64, 40))
    margen, gap, top = 22, 12, 84
    cols, filas = 4, 2
    cw = (W - 2 * margen - (cols - 1) * gap) // cols
    ch = (H - top - 20 - (filas - 1) * gap) // filas
    for k, nombre in enumerate(COLLAGE_FOTOS):
        foto = Image.open(FOTOS_DIR / nombre).convert("RGB")
        centrado = (0.5, 0.05) if nombre == "2.jpeg" else (0.5, 0.30)
        celda = ImageOps.fit(foto, (cw, ch), Image.LANCZOS, centering=centrado)
        x = margen + (k % cols) * (cw + gap)
        y = top + (k // cols) * (ch + gap)
        img.paste(celda, (x, y))
    x = margen + 3 * (cw + gap)
    y = top + (ch + gap)
    d.rounded_rectangle((x, y, x + cw, y + ch), radius=16, fill=(250, 238, 220), outline=(196, 162, 104), width=3)
    texto_centrado(d, x + cw // 2, y + ch // 2 - 52, ["♥"],
                   ImageFont.truetype(FONT_SERIF, 44), (178, 106, 90))
    texto_centrado(d, x + cw // 2, y + ch // 2 + 4, ["89 años", "de amor"],
                   ImageFont.truetype(FONT_SERIF_B, 36), (94, 64, 40), line_h=46)
    img.save(TMP / "collage.jpg", quality=90)
    return img


def slide_cierre_foto():
    img = degradado(foto_centro("12.jpeg", recortar_abajo=0.09), 0.24, 195)
    d = ImageDraw.Draw(img)
    y = texto_centrado(d, W / 2, 212, ["Feliz cumpleaños,", "mi abuela hermosa"],
                       ImageFont.truetype(FONT_SERIF_B, 60), (255, 255, 255), line_h=70, shadow=True)
    cuerpo = ("Que Dios te bendiga siempre y que nunca te falte amor, salud ni "
              "compañía, porque si tú estás bien, nuestro mundo está en paz. "
              "Te amamos con el alma, hoy y siempre.")
    f_cuerpo = ImageFont.truetype(FONT_SERIF, 30)
    y = texto_centrado(d, W / 2, y + 10, wrap(d, cuerpo, f_cuerpo, W - 350),
                       f_cuerpo, (255, 240, 214), shadow=True)
    y = texto_centrado(d, W / 2, y + 12, ["Con todo nuestro amor"],
                       ImageFont.truetype(FONT_SERIF, 34), (255, 255, 255), shadow=True)
    texto_centrado(d, W / 2, y + 2, ["Julia · Yunaisy · Bianka y Valeria"],
                   ImageFont.truetype(FONT_SERIF_B, 32), (255, 226, 170), shadow=True)
    return img


def slide_collage2():
    """Segundo collage: fotos 16, 18, 20 y 14 en celdas grandes."""
    img = Image.new("RGB", (W, H), (253, 248, 238))
    d = ImageDraw.Draw(img)
    texto_centrado(d, W / 2, 20, ["Y cada día, tu amor nos reúne"],
                   ImageFont.truetype(FONT_SERIF_B, 38), (94, 64, 40))
    archivos = [("16.jpeg", (0.5, 0.38)), ("17.jpeg", (0.5, 0.15)),
                ("19.jpeg", (0.5, 0.30)), ("14.jpeg", (0.5, 0.42)),
                ("20.jpeg", (0.5, 0.35)), ("21.jpeg", (0.5, 0.18)),
                ("22.jpeg", (0.5, 0.18))]
    margen, gap, top = 22, 12, 84
    cw = (W - 2 * margen - 3 * gap) // 4
    ch = (H - top - 20 - gap) // 2
    for k, (nombre, cent) in enumerate(archivos):
        foto = Image.open(FOTOS_DIR / nombre).convert("RGB")
        celda = ImageOps.fit(foto, (cw, ch), Image.LANCZOS, centering=cent)
        x = margen + (k % 4) * (cw + gap)
        y = top + (k // 4) * (ch + gap)
        img.paste(celda, (x, y))
    x = margen + 3 * (cw + gap)
    y = top + (ch + gap)
    d.rounded_rectangle((x, y, x + cw, y + ch), radius=16, fill=(250, 238, 220), outline=(196, 162, 104), width=3)
    texto_centrado(d, x + cw // 2, y + ch // 2 - 52, ["♥"],
                   ImageFont.truetype(FONT_SERIF, 44), (178, 106, 90))
    texto_centrado(d, x + cw // 2, y + ch // 2 + 4, ["89 años", "de amor"],
                   ImageFont.truetype(FONT_SERIF_B, 36), (94, 64, 40), line_h=46)
    img.save(TMP / "collage2.jpg", quality=90)
    return img

def render_slides(paisaje, suave):
    imgs = []
    for i, (tipo, titulo, cuerpo, _n) in enumerate(SLIDES):
        if tipo == "portada":
            img = slide_portada_foto()
        elif tipo == "cierre":
            img = slide_cierre_foto()
        elif tipo == "foto":
            img = slide_foto(titulo, cuerpo)
        elif tipo == "voces":
            img = slide_voces(suave, i + 1)
        elif tipo == "collage":
            img = slide_collage()
        elif tipo == "collage2":
            img = slide_collage2()
        else:
            img = slide_texto(suave, cuerpo, i + 1)
        p = TMP / f"slide_{i+1}.png"
        img.save(p)
        imgs.append(Image.open(p).convert("RGB"))
    # Lámina imprimible del cierre
    imgs[-1].save(BASE / "Para_Manuela_89_Propuesta4_Lamina_Cierre.png")
    return imgs


# ---------------------------------------------------------------- PPTX
def crear_pptx(paisaje, suave, tiempos_slides):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    prs.core_properties.title = "Para Manuela · 89 años"
    prs.core_properties.author = "Yunaisy"
    prs.core_properties.subject = "Feliz cumpleaños, abuela"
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
        if tipo == "collage":
            slide.shapes.add_picture(str(TMP / "collage.jpg"), 0, 0, prs.slide_width, prs.slide_height)
        if tipo == "collage2":
            slide.shapes.add_picture(str(TMP / "collage2.jpg"), 0, 0, prs.slide_width, prs.slide_height)
        if tipo == "foto":
            _im = Image.open(FOTOS_DIR / cuerpo)
            _h = 6.05
            _w = _h * _im.width / _im.height
            slide.shapes.add_picture(str(FOTOS_DIR / cuerpo),
                                     Inches((13.333 - _w) / 2), Inches(0.38),
                                     Inches(_w), Inches(_h))
        ini, fin = tiempos_slides[i]
        mm = f"{int(ini // 60)}:{int(ini % 60):02d}"
        nota_extra = ""
        if tipo == "familia":
            nota_extra = ("OPCIONAL: aquí puedes insertar fotos reales en este orden: "
                          "Manuela, con su hija Julia, con su nieta Yunaisy, y las cuatro "
                          "generaciones con Bianka y Valeria.")
        slide.notes_slide.notes_text_frame.text = (
            f"Diapositiva {i+1} de 15. En el video aparece a los {mm} "
            f"(dura aprox. {fin-ini:.0f} s). {nota_extra} "
            "Para presentar solo el PowerPoint: inserta UNA sola vez el archivo "
            "'Para_Manuela_89_Propuesta4_Audio_con_Musica.mp3' en la diapositiva 1 "
            "(Insertar > Audio > Audio en Mi PC), ponlo en 'Reproducir en segundo "
            "plano' y avanza a mano siguiendo estos tiempos. Puedes borrar esta nota."
        )
        if tipo == "portada":
            tf = caja(slide, 1.2, 4.45, 10.93, 2.7)
            par(tf, "F E L I Z   C U M P L E A Ñ O S", 20, RGBColor(0xFF, 0xE2, 0xAA), bold=True, primera=True)
            par(tf, "Para Manuela", 54, RGBColor(0xFF, 0xFF, 0xFF), bold=True, espacio=4)
            par(tf, "89 años… de Yunaisy, tu nieta, con todo mi amor", 28, CREMA)
        elif tipo == "cierre":
            tf = caja(slide, 1.5, 3.35, 10.33, 3.9)
            par(tf, "Feliz cumpleaños, mi abuela hermosa", 38, RGBColor(0xFF, 0xFF, 0xFF), bold=True, primera=True)
            par(tf, cuerpo, 19, CREMA)
            par(tf, "Con todo nuestro amor", 22, RGBColor(0xFF, 0xFF, 0xFF), italic=True, espacio=2)
            par(tf, "Julia · Yunaisy · Bianka y Valeria", 22, RGBColor(0xFF, 0xE2, 0xAA), bold=True, espacio=0)
        elif tipo == "familia":
            tf = caja(slide, 1.7, 0.75, 9.93, 1.1)
            par(tf, "♥", 20, RGBColor(0xB2, 0x6A, 0x5A), primera=True, espacio=4)
            par(tf, "Cuatro generaciones, un mismo amor", 34, TEXTO, bold=True, espacio=0)
            tf = caja(slide, 3.4, 2.25, 6.53, 4.4)
            primera = True
            for nombre, relacion in FAMILIA:
                par(tf, nombre, 28, TEXTO, bold=True, primera=primera, espacio=0)
                par(tf, relacion, 16, DORADO, italic=True, espacio=12)
                primera = False
            tf2 = caja(slide, 1.2, 6.85, 10.93, 0.4)
            par(tf2, f"Manuela · 89 años   —   {i+1} / 15", 12, DORADO, primera=True, espacio=0)
        elif tipo == "foto":
            tf = caja(slide, 1.7, 6.55, 9.93, 0.75, anchor=MSO_ANCHOR.MIDDLE)
            par(tf, titulo, 20, TEXTO, italic=True, primera=True, espacio=0)
        elif tipo == "voces":
            tf = caja(slide, 1.7, 0.7, 9.93, 1.0)
            par(tf, "♥", 20, RGBColor(0xB2, 0x6A, 0x5A), primera=True, espacio=4)
            par(tf, "Cada una a su manera, cuánto te amamos", 32, TEXTO, bold=True, espacio=0)
            tf = caja(slide, 2.2, 2.05, 8.93, 4.3)
            _primera = True
            for _quien, _frase in VOCES:
                par(tf, _quien, 23, DORADO, bold=True, primera=_primera, espacio=1)
                par(tf, _frase, 19, TEXTO, espacio=18)
                _primera = False
            tf2 = caja(slide, 1.2, 6.85, 10.93, 0.4)
            par(tf2, f"Manuela · 89 años   —   {i+1} / 15", 12, DORADO, primera=True, espacio=0)
        elif tipo in ("collage", "collage2"):
            pass  # el collage ya llena la diapositiva
        else:
            tf = caja(slide, 1.9, 1.5, 9.53, 4.6, anchor=MSO_ANCHOR.MIDDLE)
            par(tf, "♥", 22, RGBColor(0xB2, 0x6A, 0x5A), primera=True, espacio=18)
            par(tf, cuerpo, 27, TEXTO)
            tf2 = caja(slide, 1.2, 6.85, 10.93, 0.4)
            par(tf2, f"Manuela · 89 años   —   {i+1} / 15", 12, DORADO, primera=True, espacio=0)

    out = BASE / "Para_Manuela_89_Propuesta4.pptx"
    prs.save(str(out))
    return out


# ---------------------------------------------------------------- video
def crear_video(imgs, tiempos_slides, audio_wav, dur_total):
    fps = 25
    n = int(dur_total * fps)
    out = BASE / "Para_Manuela_89_Propuesta4_Video.mp4"

    def frame_en(idx, progreso):
        z = 1.0 + 0.05 * progreso
        cw, ch = int(W / z), int(H / z)
        x0, y0 = (W - cw) // 2, (H - ch) // 2
        crop = imgs[idx].crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)
        return np.asarray(crop).astype(np.float32) / 255.0

    proc = subprocess.Popen(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
         "-i", str(audio_wav), "-map", "0:v", "-map", "1:a",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-t", f"{dur_total:.2f}",
         "-movflags", "+faststart", str(out)],
        stdin=subprocess.PIPE)

    TRANS = 0.7
    for fi in range(n):
        t = fi / fps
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
        if idx + 1 < len(tiempos_slides):
            borde = tiempos_slides[idx + 1][0]
            if borde - TRANS <= t < borde:
                alfa = (t - (borde - TRANS)) / TRANS
                frame = frame * (1 - alfa) + frame_en(idx + 1, 0.0) * alfa
        if t < 1.0:
            frame *= t / 1.0
        if t > dur_total - 1.4:
            frame *= max(0.0, (dur_total - t) / 1.4)
        proc.stdin.write((np.clip(frame, 0, 1) * 255).astype(np.uint8).tobytes())
        if fi % 500 == 0:
            print(f"  frame {fi}/{n}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("OK video", out)


def main():
    durs = duraciones()
    print("Duraciones por parte:", [round(d, 1) for d in durs], flush=True)
    dur_total = LEAD + sum(durs) + PAUSA * (len(durs) - 1) + TAIL
    ts = tiempos(durs)
    for i, (a, b) in enumerate(ts):
        print(f"  slide {i+1}: {a:6.1f} – {b:6.1f} s", flush=True)
    print(f"Duración total: {dur_total:.1f} s", flush=True)

    print("1/5 Uniendo la voz…", flush=True)
    voz = unir_narracion(dur_total)
    voz_wav = TMP / "solo_voz.wav"
    escribir_wav(voz_wav, np.stack([voz, voz], axis=1))
    run("-i", str(voz_wav), "-c:a", "libmp3lame", "-b:a", "192k",
        str(BASE / "Para_Manuela_89_Propuesta4_Audio_solo_voz.mp3"))

    print("2/5 Creando la música y mezclando bajo la voz…", flush=True)
    mezcla = mezclar(voz, dur_total)
    mezcla_wav = TMP / "con_musica.wav"
    escribir_wav(mezcla_wav, mezcla)
    run("-i", str(mezcla_wav), "-c:a", "libmp3lame", "-b:a", "192k",
        str(BASE / "Para_Manuela_89_Propuesta4_Audio_con_Musica.mp3"))

    print("3/5 Preparando fondos y diapositivas…", flush=True)
    paisaje, suave = preparar_fondos()
    imgs = render_slides(paisaje, suave)

    print("4/5 Creando el PowerPoint…", flush=True)
    crear_pptx(paisaje, suave, ts)

    print("5/5 Renderizando el video (tarda unos minutos)…", flush=True)
    crear_video(imgs, ts, mezcla_wav, dur_total)
    print("LISTO v2 en", BASE)


if __name__ == "__main__":
    main()
