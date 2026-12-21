"""Propagación wifi a cámara lenta sobre una planta arquitectónica vertical."""

import sys
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageChops, ImageFont

import modelo as M

R = M.resultados()
W, H, FPS, DUR = 1080, 1920, 30, 45.0
VINO, DORADO, CARBON = "#80001E", "#CCA757", "#131315"
ORO, BLANCO, GRIS, ROSA = "#FFDA88", "#FFF8EA", "#C7C1C4", "#FF496B"
SALIDA = "wifi-mesh-vs-repetidor-9x16-v200.mp4"
AUDIO = Path("assets/audio.wav")


@lru_cache(None)
def fuente(tam, peso=700):
    """Devuelve Montserrat de tamaño tam px y peso variable peso."""
    ruta = Path.home() / ".fonts/Montserrat-Variable.ttf"
    if not ruta.exists():
        estilo = "ExtraBold" if peso >= 800 else "Bold" if peso >= 700 else "SemiBold"
        return ImageFont.truetype(
            f"/usr/share/fonts/truetype/montserrat/Montserrat-{estilo}.ttf", tam
        )
    f = ImageFont.truetype(str(ruta), tam)
    f.set_variation_by_axes([peso])
    return f


def txt(im, x, y, s, tam, peso=700, color=BLANCO, ancla="mm", maximo=1000):
    """Escribe s en im, en (x, y), con tamaño, peso, color y ancla dados.

    Reduce la letra hasta maximo px de ancho. No devuelve valor."""
    f = fuente(tam, peso)
    while f.getlength(s) > maximo and tam > 12:
        tam -= 2
        f = fuente(tam, peso)
    ImageDraw.Draw(im).text((x, y), s, font=f, fill=color, anchor=ancla)


def num(v, dec=1):
    """Devuelve v con dec decimales y coma española."""
    return f"{v:.{dec}f}".replace(".", ",")


def suave(u):
    """Devuelve la fase u limitada a [0, 1] con arranque y frenado suaves."""
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def mezclar(a, b, u):
    """Devuelve la interpolación lineal entre a y b según la fase u."""
    return a + (b - a) * u


def fondo():
    """Crea y devuelve el fondo carbón con resplandor vino/dorado y retícula."""
    y, x = np.mgrid[:480, :270]
    v = np.exp(-(((x - 235) / 150) ** 2) - ((y - 60) / 150) ** 2)
    v += 0.7 * np.exp(-((x / 110) ** 2) - ((y - 440) / 120) ** 2)
    base = np.array([19, 19, 21]) + v[:, :, None] * np.array([64, -4, 10])
    im = Image.fromarray(np.uint8(np.clip(base, 0, 255))).resize((W, H))
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(0, W, 90):
        d.line((i, 0, i, H), (255, 255, 255, 7))
    for i in range(0, H, 90):
        d.line((0, i, W, i), (255, 255, 255, 7))
    return im


BASE = fondo()


def logo(im, x, y, n):
    """Pega el logo v2 circular de lado n px en (x, y) de im con aro dorado. Sin retorno."""
    a = Image.open("assets/logo-v2.png").convert("RGBA").resize((n, n), Image.Resampling.LANCZOS)
    mascara = Image.new("L", (n, n))
    ImageDraw.Draw(mascara).ellipse((0, 0, n - 1, n - 1), 255)
    im.paste(a, (x, y), mascara)
    ImageDraw.Draw(im).ellipse((x, y, x + n - 1, y + n - 1), outline=DORADO, width=3)


def cabecera(im):
    """Dibuja logo, nombre y crédito de herramienta en im. Sin retorno."""
    logo(im, 44, 34, 118)
    txt(im, 186, 94, "REOX LAB", 42, 850, BLANCO, "lm")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((540, 60, 1036, 130), 35, "#291F22", DORADO, 2)
    txt(im, 788, 95, "Simulado con Python / NumPy", 27, 600, ORO, maximo=470)


MENTA = "#69F7D8"
TINTA = "#121821"
TRAZO = "#84919E"
NOMBRES = [
    ("Cocina", 154, 222),
    ("Sala", 537, 375),
    ("Baño", 124, 700),
    ("Pasillo", 393, 731),
    ("Comedor", 675, 733),
    ("Estudio", 673, 974),
    ("Recámara 1", 150, 930),
    ("Recámara 2", 425, 930),
]


def muebles(d):
    """Dibuja el mobiliario en el lienzo d a 100 px/m. Sin retorno."""

    def pieza(x, y, w, h, r=8, color="#303E4B"):
        """Pinta en d un módulo de tamaño w × h en x,y con radio r y color. Sin retorno."""
        d.rounded_rectangle((x, y, x + w, y + h), r, color, TRAZO, 3)

    # Encimera en L, fregadero y cuatro quemadores.
    pieza(15, 15, 270, 66)
    pieza(15, 80, 64, 263)
    pieza(132, 24, 92, 46, 12, TINTA)
    d.line((178, 19, 178, 42), BLANCO, 5)
    for x in (33, 61):
        for y in (125, 157):
            d.ellipse((x - 11, y - 11, x + 11, y + 11), TINTA, TRAZO, 3)
    # Sofá modular, alfombra, mesa de centro y pantalla.
    pieza(392, 64, 275, 249, 20, "#253141")
    pieza(412, 36, 237, 96, 18)
    for x in (425, 495, 565):
        pieza(x, 62, 69, 64, 10, "#48596A")
    pieza(570, 125, 77, 65)
    pieza(459, 203, 97, 55, 25)
    pieza(438, 441, 186, 32)
    pieza(465, 444, 132, 9, 4, TINTA)
    # Bañera, lavabo e inodoro.
    pieza(20, 420, 208, 90, 24)
    pieza(30, 430, 188, 70, 30, TINTA)
    d.ellipse((50, 458, 62, 470), TRAZO)
    pieza(17, 542, 60, 89)
    pieza(25, 551, 43, 70, 19, TINTA)
    pieza(195, 545, 32, 73)
    pieza(148, 550, 61, 63, 29)
    for x in (589, 689):
        for y in (531, 641):
            pieza(x, y, 65, 46, 14)
    pieza(583, 564, 180, 87, 32, "#51443C")
    for x in (630, 716):
        d.ellipse((x - 20, 587, x + 20, 627), outline=TRAZO, width=3)
    # Camas con cabecero, almohadas, pliegue de manta y mesitas.
    for x in (68, 343):
        pieza(x - 6, 1159, 176, 25)
        pieza(x, 969, 164, 200, 14, "#45405A")
        pieza(x, 1084, 164, 30, 6, "#695C72")
        for dx in (9, 85):
            pieza(x + dx, 1122, 69, 38, 11, "#90889B")
        for dx in (-47, 171):
            pieza(x + dx, 1124, 39, 49)
    pieza(636, 1035, 76, 75, 26)
    pieza(572, 1081, 203, 99)
    pieza(629, 1100, 90, 58, 4, TINTA)
    d.line((616, 1161, 732, 1161), TRAZO, 6)
    # Macetas vistas desde arriba.
    for x, y in ((729, 422), (600, 861), (211, 342)):
        for dx, dy in ((0, -17), (17, 0), (-17, 0), (0, 17)):
            d.ellipse((x + dx - 14, y + dy - 14, x + dx + 14, y + dy + 14), "#315653", "#76A895", 2)


@lru_cache(None)
def planta(mini):
    """Devuelve suelo y capa de muros transpuestos. Omite textos si mini es cierto."""
    suelo = Image.new("RGB", (800, 1200), TINTA)
    d = ImageDraw.Draw(suelo)
    d.rectangle((0, 800, 550, 1200), "#251F32")
    for x in range(0, 800, 25):
        d.line((x, 0, x, 1200), "#29303B")
        for y in range(x % 150, 1200, 150):
            d.line((x, y, x + 25, y), "#29303B")
    muebles(d)
    capa = Image.new("RGBA", suelo.size)
    d = ImageDraw.Draw(capa)
    for i, (a, b, c, e) in enumerate(M.PAREDES):
        # Los huecos son exactamente los usados para calcular la atenuación.
        cortes = [0, 1]
        for j, u, v in M.PUERTAS:
            if i == j:
                cortes.extend((u, v))
                x, y = 100 * mezclar(b, e, u), 100 * mezclar(a, c, u)
                r = round(100 * (v - u) * (c - a + e - b))
                d.arc((x - r, y - r, x + r, y + r), 0, 90, DORADO, 3)
                d.line((x, y, x + r, y) if a != c else (x, y, x, y + r), ORO, 5)
        cortes.sort()
        for u, v in zip(cortes[::2], cortes[1::2]):
            segmento = [(100 * mezclar(b, e, f), 100 * mezclar(a, c, f)) for f in (u, v)]
            d.line(segmento, "#080C13", 19)
            d.line(segmento, "#DED7C9", 11)
    d.rectangle((0, 0, 799, 1199), outline=BLANCO, width=14)
    for y in (7, 1192):
        for x in (88, 365, 604):
            d.rectangle((x, y - 6, x + 123, y + 6), TINTA)
            d.line((x, y, x + 123, y), "#99DFF8", 5)
            d.line((x + 61, y - 6, x + 61, y + 6), BLANCO, 3)
    if not mini:
        for nombre, x, y in NOMBRES:
            w = fuente(30).getlength(nombre) / 2 + 11
            d.rounded_rectangle((x - w, y - 22, x + w, y + 22), 11, "#10141DEF")
            txt(capa, x, y, nombre, 30)
    return suelo, capa


@lru_cache(None)
def malla(nodo):
    """Devuelve el campo del nodo en metros a media resolución con ejes permutados."""
    X, Y = np.indices((600, 400), dtype=np.float32) / 50
    return M.campo(nodo, X, Y)


def casa(clave, t, mini=False):
    """Devuelve la planta del escenario clave a t segundos locales, reducida si mini."""
    suelo, capa = planta(mini)
    im = suelo.copy()
    pasos = M.emisiones(clave)
    color = ROSA if clave == "repetidor" else MENTA
    for i, (nodo, inicio) in enumerate(pasos):
        if t < inicio:
            continue
        luz = M.onda(*malla(nodo), t - inicio)
        # Suma de luz con saturación para conservar los cruces de varios frentes.
        mascara = Image.fromarray(np.uint8(255 * luz)).resize(im.size)
        haz = Image.new("RGB", im.size)
        haz.paste(color if i else ORO, (0, 0, *im.size), mascara)
        im = ImageChops.add(im, haz)
    im.paste(capa, mask=capa)
    d = ImageDraw.Draw(im)
    for i, ((a, b), inicio) in enumerate(pasos):
        x, y = b * 100, a * 100
        tono = (color if i else ORO) if t >= inicio else TRAZO
        if i:
            (c, e), salida = pasos[i - 1]
            viaje = np.hypot(c - a, e - b) / M.V
            # El canal compartido muestra menos paquetes por ciclo que el dedicado.
            intervalo = M.PERIODO if clave == "repetidor" else M.PERIODO / 3
            for k in range(6):
                fase = ((t - salida) % intervalo + k * intervalo) / viaje
                if t - salida >= fase * viaje and fase <= 1:
                    px, py = mezclar(e * 100, x, fase), mezclar(c * 100, y, fase)
                    d.ellipse((px - 9, py - 9, px + 9, py + 9), color, TINTA, 2)
        d.ellipse((x - 31, y - 31, x + 31, y + 31), TINTA, tono, 5)
        txt(im, x, y, ("R" if not i else "RP" if clave == "repetidor" else str(i)), 28, 850, tono)
    return im.resize((472, 708), Image.Resampling.LANCZOS) if mini else im


def plano(im, clave, t):
    """Inserta en im la casa del escenario clave a tiempo local t con cotas. Sin retorno."""
    im.paste(casa(clave, t), (140, 320))
    d = ImageDraw.Draw(im)
    for x in (140, 940):
        d.line((x, 273, x, 301), DORADO, 3)
        d.line((x, 287, mezclar(x, 540, 0.83), 287), DORADO, 2)
    for y in (320, 1520):
        d.line((60, y, 92, y), DORADO, 3)
        d.line((76, y, 76, mezclar(y, 920, 0.93)), DORADO, 2)
    txt(im, 540, 287, "8 m", 29, 700, ORO)
    txt(im, 76, 920, "12 m", 29, 700, ORO)


def resultado(im, clave, nota, color):
    """Rotula en im cobertura y mediana del escenario clave con nota y color. Sin retorno."""
    e = R[clave]
    txt(im, 540, 1584, nota, 43, 800, color)
    for x, valor, unidad in (
        (305, num(e["recamaras_pct"]) + " %", "área con wifi útil"),
        (775, num(e["recamaras_vel_mediana"], 0) + " Mbit/s", "velocidad mediana"),
    ):
        txt(im, x, 1683, valor, 72, 850, BLANCO, maximo=450)
        txt(im, x, 1753, unidad, 33, 600, GRIS)
    txt(im, 540, 1830, "Recámaras  ·  Wifi útil desde −67 dBm", 34, 700, ORO)


def contraste(im, t):
    """Compara en im los dos planos animados en el segundo global t. Sin retorno."""
    txt(im, 540, 223, "Velocidad en recámaras", 70, 850)
    for i, (clave, nombre, color) in enumerate(
        (("repetidor", "Repetidor", ROSA), ("mesh", "Mesh ×2", MENTA))
    ):
        x = 284 + i * 512
        txt(im, x, 350, nombre, 54, 850, color)
        im.paste(casa(clave, t - 24, True), (x - 236, 421))
        e = R[clave]
        txt(im, x, 1220, num(e["recamaras_vel_mediana"], 0) + " Mbit/s", 66, 850, color, maximo=460)
        txt(im, x, 1304, num(e["recamaras_pct"]) + " % útil", 39)
    razon = R["mesh"]["recamaras_vel_mediana"] / R["repetidor"]["recamaras_vel_mediana"]
    txt(im, 540, 1515, num(razon) + "×", int(140 + 64 * suave(t - 33)), 850, ORO)
    txt(im, 540, 1690, "la velocidad mediana del repetidor", 46, 700)
    txt(im, 540, 1780, "con dos puntos mesh y enlace dedicado", 37, 600, GRIS)


CODIGO = [
    "radio = V * t",
    "fase = (radio - d) % (V * PERIODO)",
    "pulso = 1 / (1 + (fase / 0.14) ** 2)",
    "onda = np.where(d <= radio,",
    "                brillo * pulso, 0)",
]


def fotograma(t):
    """Compone y devuelve el fotograma RGB en el instante global t en segundos."""
    im = BASE.copy()
    cabecera(im)
    d = ImageDraw.Draw(im)
    if t < 33 or 40 <= t < 42.5:
        if t < 9:
            titulo = "¿Mesh o repetidor?" if t < 3 else "Solo el router"
            plano(im, "router", t + 0.36)
            if t < 3:
                txt(im, 540, 1622, "¿Qué llega a las recámaras?", 58, 850, ORO)
                txt(im, 540, 1730, "Seguimos la señal desde la sala", 43, 600)
            else:
                resultado(im, "router", "Cada pared resta 9 dB", ORO)
        elif t < 20:
            titulo = "Un repetidor en el pasillo" if t < 17 else "¿Y con un enlace dedicado?"
            plano(im, "repetidor", t - 9)
            if t < 12:
                txt(im, 540, 1626, "Primero recibe la señal", 55, 850, ORO)
                txt(im, 540, 1735, "Luego la reemite por el mismo canal", 44, 700, ROSA)
            else:
                resultado(
                    im,
                    "repetidor",
                    (
                        "Un solo canal reparte el tiempo a la mitad"
                        if t < 17
                        else "¿Cuánto cambiaría la velocidad?"
                    ),
                    ROSA,
                )
        elif t < 24:
            titulo = "Así viaja cada pulso"
            plano(im, "router", t - 20)
            d.rounded_rectangle((62, 817, 1018, 1326), 32, TINTA, DORADO, 3)
            txt(im, 118, 890, "PYTHON   /   PROPAGACIÓN", 33, 800, ORO, "lm")
            for i, linea in enumerate(CODIGO):
                txt(
                    im,
                    118,
                    983 + 66 * i,
                    linea,
                    39,
                    600,
                    MENTA if i == min(4, int((t - 20) * 1.5)) else BLANCO,
                    "lm",
                    maximo=854,
                )
            txt(im, 540, 1626, "La onda avanza a cámara lenta", 51, 800, ORO)
            txt(im, 540, 1735, "Pierde fuerza con la distancia y los muros", 40, 600)
        elif t < 33:
            titulo = "Mesh con dos puntos"
            plano(im, "mesh", t - 24)
            if t < 27:
                txt(im, 540, 1626, "Del pasillo a la recámara", 55, 850, MENTA)
                txt(im, 540, 1735, "El segundo punto recibe del primero", 44, 700)
            else:
                resultado(im, "mesh", "Los nodos usan un enlace dedicado", MENTA)
        else:
            titulo = "La ubicación importa"
            plano(im, "mesh", t - 24)
            txt(im, 540, 1625, "Modelo 2D simplificado", 60, 850, ORO)
            txt(im, 540, 1735, "En tu casa el resultado puede variar", 42, 600)
        txt(im, 540, 211, titulo, 70, 850, maximo=980)
    elif t < 40:
        contraste(im, t)
    else:
        n = int(290 + 95 * suave((t - 42.5) / 0.75))
        logo(im, 540 - n // 2, 637 - n // 2, n)
        txt(im, 540, 958, "REOX LAB", 100, 850)
        txt(im, 540, 1065, "Ciencia y tecnología sin humo", 47, 700, ORO)
        d.rounded_rectangle((202, 1210, 878, 1340), 65, VINO, DORADO, 3)
        txt(im, 540, 1275, "Suscríbete", 65, 850)
        txt(im, 540, 1450, "@reoxlab", 51)
    d.line((60, 1870, 1020, 1870), "#49363B", 6)
    d.line((60, 1870, 60 + 960 * t / DUR, 1870), DORADO, 6)
    return im


def main():
    """Lee el modo de la línea de órdenes y escribe mosaico o vídeo. Sin retorno."""
    if "--mosaico" in sys.argv:
        hoja = Image.new("RGB", (1080, 1440))
        for i, t in enumerate((0, 1, 2, 6, 10, 14, 18, 22, 29, 36, 41, 44)):
            hoja.paste(fotograma(t).resize((270, 480)), (270 * (i % 4), 480 * (i // 4)))
        hoja.save("mosaico-v200.png")
        return
    previa = "--previa" in sys.argv
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
    ]
    if not previa:
        if not AUDIO.exists():
            raise SystemExit("Falta assets/audio.wav. Usa --previa para revisar sin audio.")
        cmd += ["-i", str(AUDIO), "-af", "apad", "-c:a", "aac", "-b:a", "192k"]
    cmd += [
        "-t",
        str(DUR),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "17",
        "-preset",
        "fast",
        "-movflags",
        "+faststart",
        "previa-v200.mp4" if previa else SALIDA,
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for n in range(int(DUR * FPS)):
            proc.stdin.write(fotograma(n / FPS).tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Falló la codificación del vídeo")


if __name__ == "__main__":
    main()
