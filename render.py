"""Render vertical 1080×1920, 45,0 s, 30 fps de wifi-mesh-vs-repetidor.

Dibuja con Pillow el plano de la casa y los mapas RSSI de modelo.py,
con ondas animadas, paquetes en los enlaces, contadores y tarjeta
final de Reox Lab. El audio vive en assets/audio.wav (ACE-Step).
"""
import math
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import modelo as M

R = M.resultados()
W, H, FPS, DUR = 1080, 1920, 30, 45.0
VINO, DORADO, CARBON = "#80001E", "#CCA757", "#131315"
ORO, BLANCO, GRIS, ROSA = "#FFDA88", "#FFF8EA", "#C7C1C4", "#FF496B"
HX, HY, HW = 40, 392, 1000           # panel de la casa: x, y, ancho px
HH = int(HW * M.ALTO / M.ANCHO)      # alto del panel (667 px)
ESC = HW / M.ANCHO                   # px por metro
SALIDA = "wifi-mesh-vs-repetidor-9x16-v100.mp4"
AUDIO = Path("assets/audio.wav")


@lru_cache(None)
def fuente(tam, peso=700):
    """Devuelve Montserrat de tamaño tam px y peso variable peso."""
    f = ImageFont.truetype(str(Path.home() / ".fonts/Montserrat-Variable.ttf"), tam)
    f.set_variation_by_axes([peso])
    return f


def txt(im, x, y, s, tam, peso=700, color=BLANCO, ancla="mm", maximo=1000):
    """Traza el texto s en (x, y) reduciendo el tamaño si supera maximo px."""
    f = fuente(tam, peso)
    while f.getlength(s) > maximo and tam > 12:
        tam -= 2
        f = fuente(tam, peso)
    ImageDraw.Draw(im).text((x, y), s, font=f, fill=color, anchor=ancla)


def num(v, dec=1):
    """Devuelve v con dec decimales y coma española."""
    return f"{v:.{dec}f}".replace(".", ",")


def suave(u):
    """Suaviza la fase u en [0, 1] con ease-in-out y la devuelve."""
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def mezclar(a, b, u):
    """Interpola linealmente entre a y b según la fase u."""
    return a + (b - a) * u


def fondo():
    """Crea y devuelve el fondo carbón con resplandor vino/dorado y retícula."""
    y, x = np.mgrid[:480, :270]
    v = np.exp(-((x - 235) / 150) ** 2 - ((y - 60) / 150) ** 2)
    v += 0.7 * np.exp(-(x / 110) ** 2 - ((y - 440) / 120) ** 2)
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
    """Pega el logo v2 circular de lado n px en (x, y) con aro dorado."""
    a = Image.open("assets/logo-v2.png").convert("RGBA").resize((n, n), Image.Resampling.LANCZOS)
    mascara = Image.new("L", (n, n))
    ImageDraw.Draw(mascara).ellipse((0, 0, n - 1, n - 1), 255)
    im.paste(a, (x, y), mascara)
    ImageDraw.Draw(im).ellipse((x, y, x + n - 1, y + n - 1), outline=DORADO, width=3)


def cabecera(im):
    """Dibuja logo, nombre y crédito de herramienta en la cabecera."""
    logo(im, 44, 34, 118)
    txt(im, 186, 94, "REOX LAB", 42, 850, BLANCO, "lm")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((540, 60, 1036, 130), 35, "#291F22", DORADO, 2)
    txt(im, 788, 95, "Simulado con Python / NumPy", 27, 600, ORO, maximo=470)


# --- Mapas de calor -------------------------------------------------------
PARADAS = [(-86, (26, 8, 16)), (-76, (128, 0, 30)), (-67, (196, 52, 52)),
           (-60, (224, 123, 42)), (-52, (204, 167, 87)), (-43, (255, 218, 136)),
           (-34, (255, 248, 234))]


def mapa_calor(rssi, ancho=HW):
    """Convierte la malla RSSI en imagen RGB de ancho px con la paleta de marca.

    Incluye el contorno blanco del umbral -67 dBm (wifi útil).
    """
    alto = int(ancho * M.ALTO / M.ANCHO)
    xs = np.array([p[0] for p in PARADAS], dtype=float)
    canales = []
    for c in range(3):
        ys = np.array([p[1][c] for p in PARADAS], dtype=float)
        canales.append(np.interp(rssi, xs, ys))
    im = Image.fromarray(np.uint8(np.stack(canales, axis=2)))
    im = im.resize((ancho, alto), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(1.2))
    # Contorno del umbral: bordes de la máscara RSSI >= -67.
    mascara = Image.fromarray(np.uint8((rssi >= M.UMBRAL_DBM) * 255)).resize((ancho, alto))
    borde = mascara.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    im.paste((255, 248, 234), (0, 0, ancho, alto), borde.point(lambda v: 200 if v else 0))
    return im


MAPAS = {k: mapa_calor(R[k]["rssi"]) for k in ("router", "repetidor", "mesh")}
MINIS = {k: mapa_calor(R[k]["rssi"], 472) for k in ("repetidor", "mesh")}

CUARTOS = [("COCINA", 2.0, 1.5), ("BAÑO", 6.0, 1.25), ("RECÁMARA 1", 10.0, 1.5),
           ("SALA", 2.5, 5.6), ("PASILLO", 6.5, 3.05), ("RECÁMARA 2", 10.55, 3.45),
           ("COMEDOR", 6.5, 6.8), ("ESTUDIO", 10.0, 6.8)]


_PLANOS = {}


def plano(im, ox, oy, ancho, alfa=255, etiquetas=True):
    """Dibuja paredes y etiquetas de cuartos sobre el mapa en (ox, oy).

    Parámetros: ancho del plano en px; alfa de las paredes; etiquetas
    activa los nombres de cuarto. No devuelve valores.
    """
    esc = ancho / M.ANCHO
    clave = (ox, oy, ancho, alfa, etiquetas, im.size)
    if clave in _PLANOS:
        im.paste(Image.alpha_composite(im.convert("RGBA"), _PLANOS[clave]).convert("RGB"), (0, 0))
        return
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    for (ax, ay, bx, by) in M.PAREDES:
        d.line((ox + ax * esc, oy + ay * esc, ox + bx * esc, oy + by * esc),
               (255, 248, 234, alfa), max(3, int(esc * 0.07)))
    d.rectangle((ox, oy, ox + ancho, oy + M.ALTO * esc), outline=(204, 167, 87, alfa),
                width=max(3, int(esc * 0.06)))
    if etiquetas:
        for nombre, cx, cy in CUARTOS:
            txt(capa, ox + cx * esc + 2, oy + cy * esc + 2, nombre, int(esc * 0.34), 800,
                "#131315", maximo=int(esc * 3.4))
            txt(capa, ox + cx * esc, oy + cy * esc, nombre, int(esc * 0.34), 800,
                BLANCO, maximo=int(esc * 3.4))
    _PLANOS[clave] = capa
    im.paste(Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB"), (0, 0))


def nodo(im, pos, t, etiqueta, color=DORADO, ondas=True, alfa=1.0):
    """Dibuja un nodo wifi en pos (metros) con ondas animadas según t (s)."""
    x, y = HX + pos[0] * ESC, HY + pos[1] * ESC
    capa = Image.new("RGBA", (HW, HH), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    if ondas:
        for k in range(3):
            fase = (t * 0.55 + k / 3.0) % 1.0
            r = 26 + fase * 190
            a = int(150 * (1 - fase) * alfa)
            d.ellipse((x - HX - r, y - HY - r, x - HX + r, y - HY + r),
                      outline=(255, 218, 136, a), width=4)
    im.paste(Image.alpha_composite(im.crop((HX, HY, HX + HW, HY + HH)).convert("RGBA"),
                                   capa).convert("RGB"), (HX, HY))
    d = ImageDraw.Draw(im)
    d.ellipse((x - 25, y - 25, x + 25, y + 25), "#131315", color, 5)
    for r in (9, 16):
        d.arc((x - r, y - r + 4, x + r, y + r + 4), 215, 325, ORO, 4)
    d.ellipse((x - 4, y + 3, x + 4, y + 11), ORO)
    ly = y - 56 if pos[1] > 7.0 else y + 56
    lx = max(104, min(W - 104, x))
    d.rounded_rectangle((lx - 86, ly - 24, lx + 86, ly + 24), 22, "#131315", color, 2)
    txt(im, lx, ly, etiqueta, 26, 850, BLANCO, maximo=160)


def enlace(im, a, b, t, color, etiqueta=None, ambos=False):
    """Dibuja el enlace entre nodos a y b (metros) con paquetes en movimiento.

    Si ambos es True, los paquetes van y vuelven por el mismo canal
    (repetidor de una banda); si no, fluyen en un sentido (enlace dedicado).
    """
    xa, ya = HX + a[0] * ESC, HY + a[1] * ESC
    xb, yb = HX + b[0] * ESC, HY + b[1] * ESC
    d = ImageDraw.Draw(im, "RGBA")
    pasos = 26
    for i in range(pasos):
        if i % 2:
            continue
        u0, u1 = i / pasos, (i + 1) / pasos
        d.line((mezclar(xa, xb, u0), mezclar(ya, yb, u0),
                mezclar(xa, xb, u1), mezclar(ya, yb, u1)), color + (210,), 5)
    for k in range(4):
        u = (t * 0.45 + k / 4.0) % 1.0
        if ambos and k % 2:
            u = 1 - u
        px, py = mezclar(xa, xb, u), mezclar(ya, yb, u)
        d.ellipse((px - 9, py - 9, px + 9, py + 9), (255, 248, 234, 255))
    if etiqueta:
        ex, ey = (xa + xb) / 2, (ya + yb) / 2 - 44
        ImageDraw.Draw(im).rounded_rectangle((ex - 205, ey - 26, ex + 205, ey + 26), 24, "#131315", ORO, 2)
        txt(im, ex, ey, etiqueta, 26, 800, ORO, maximo=390)


def casa(im, clave_a, clave_b, mezcla, barrido=1.0):
    """Pega el mapa de calor (mezcla entre dos escenarios) con marco y sombra."""
    mapa = Image.blend(MAPAS[clave_a], MAPAS[clave_b], suave(mezcla)) if clave_b else MAPAS[clave_a]
    sombra = Image.new("L", im.size)
    ImageDraw.Draw(sombra).rounded_rectangle((HX, HY + 16, HX + HW, HY + HH + 16), 36, 255)
    im.paste("#050405", (0, 0), sombra.filter(ImageFilter.GaussianBlur(22)))
    if barrido < 1.0:  # revelado de izquierda a derecha con borde luminoso
        corte = int(HW * suave(barrido))
        oscuro = mapa.point(lambda v: int(v * 0.25))
        im.paste(oscuro, (HX, HY))
        im.paste(mapa.crop((0, 0, corte, HH)), (HX, HY))
        ImageDraw.Draw(im).line((HX + corte, HY, HX + corte, HY + HH), ORO, 5)
    else:
        im.paste(mapa, (HX, HY))
    plano(im, HX, HY, HW)


def barra(im, x, y, ancho, frac, color):
    """Dibuja una barra de progreso de ancho px con fracción frac en [0, 1]."""
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x, y, x + ancho, y + 34), 17, "#2A2226", "#4A3A40", 2)
    if frac > 0.01:
        d.rounded_rectangle((x, y, x + max(34, ancho * min(1.0, frac)), y + 34), 17, color)


def cifra(im, y, valor, unidad, rotulo, frac, color=DORADO):
    """Dibuja la cifra grande con unidad, rótulo y barra bajo la casa."""
    txt(im, 540, y, valor, 118, 900, BLANCO)
    txt(im, 540, y + 92, unidad, 36, 700, ORO)
    txt(im, 540, y + 148, rotulo, 33, 600, GRIS, maximo=940)
    barra(im, 140, y + 192, 800, frac, color)


def titulo(im, linea1, linea2, sub, color2=DORADO):
    """Dibuja el titular de dos líneas y el subtítulo sobre la casa."""
    txt(im, 540, 232, linea1, 76, 900, BLANCO, maximo=990)
    txt(im, 540, 312, linea2, 76, 900, color2, maximo=990)
    if sub:
        txt(im, 540, 362 - 8, sub, 0, 600, GRIS) if False else None


_LEYENDA = None


def leyenda(im):
    """Dibuja la escala de color RSSI con la marca del umbral -67 dBm."""
    global _LEYENDA
    x0, x1, y = 140, 940, 1568
    if _LEYENDA is None:
        rssi = -86 + 52 * np.arange(x1 - x0) / (x1 - x0)
        xs = [p[0] for p in PARADAS]
        cols = np.stack([np.interp(rssi, xs, [p[1][c] for p in PARADAS])
                         for c in range(3)], axis=1)
        _LEYENDA = Image.fromarray(np.uint8(np.repeat(cols[None, :, :], 26, axis=0)))
    im.paste(_LEYENDA, (x0, y))
    xu = x0 + (x1 - x0) * (-67 + 86) / 52
    d = ImageDraw.Draw(im)
    d.line((xu, y - 12, xu, y + 38), BLANCO, 4)
    txt(im, x0, y + 58, "−80 dBm", 25, 600, GRIS)
    txt(im, xu, y + 58, "−67 útil", 25, 800, BLANCO)
    txt(im, x1, y + 58, "−40 dBm", 25, 600, GRIS)
    txt(im, 540, y - 34, "señal en la casa (RSSI)", 27, 700, GRIS)


def pie(im, t, texto):
    """Dibuja el pie con el texto de la escena y la barra de progreso."""
    txt(im, 540, 1768, texto, 32, 600, GRIS, maximo=960)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((70, 1832, 1010, 1844), 6, "#2A2226")
    d.rounded_rectangle((70, 1832, 70 + 940 * t / DUR, 1844), 6, DORADO)
    txt(im, 540, 1886, "modelo 2D simplificado · casa de 12 m × 8 m", 25, 500, "#8E868B")


def escena_final(im, t):
    """Dibuja la tarjeta de suscripción final con logo, lema y cuenta."""
    u = suave((t - 42.5) / 0.8)
    n = int(mezclar(200, 380, u))
    logo(im, 540 - n // 2, 430, n)
    txt(im, 540, 950, "REOX LAB", 92, 900, BLANCO)
    txt(im, 540, 1052, "Ciencia y tecnología sin humo", 46, 700, ORO, maximo=960)
    txt(im, 540, 1180, "@reoxlab", 64, 850, BLANCO)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((190, 1268, 890, 1352), 40, "#291F22", DORADO, 2)
    txt(im, 540, 1310, "mesh: 3,4× en recámaras", 38, 850, ORO, maximo=660)
    txt(im, 540, 1430, "¿Mesh o repetidor en tu casa?", 42, 650, GRIS, maximo=940)
    txt(im, 540, 1504, "Cuéntanos en los comentarios", 36, 600, GRIS)


CODIGO = [
    "rssi = -34 - 20*log10(d) - 9*paredes",
    "nodo = argmax(rssi)        # el mejor",
    "vel  = 240 / (1 + exp(-(rssi+60)/5))",
    "if repetidor: vel /= 2     # comparte",
    "if mesh: enlace dedicado   # no reparte",
]


def fotograma(t):
    """Compone y devuelve el fotograma RGB en el instante t (segundos)."""
    im = BASE.copy()
    cabecera(im)
    e_router, e_rep, e_mesh = R["router"], R["repetidor"], R["mesh"]
    if t < 3.0:  # gancho
        titulo(im, "¿MESH O", "REPETIDOR?", "")
        txt(im, 540, 362, "misma casa · la recámara decide", 34, 650, GRIS)
        casa(im, "router", None, 0)
        nodo(im, M.ROUTER, t, "ROUTER")
        if int(t * 2) % 2 == 0:
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((HX + 8 * ESC, HY + 6, HX + HW - 6, HY + 5.5 * ESC),
                                18, outline=ROSA, width=6)
        txt(im, HX + 10 * ESC, HY + 6.15 * ESC, "¿wifi útil aquí?", 36, 850, ROSA)
        cifra(im, 1210, "−67 dBm", "umbral de wifi útil", "por debajo: se corta la llamada",
              0.35, ROSA)
        leyenda(im); pie(im, t, "router en la esquina de la sala")
    elif t < 9.0:  # solo router
        titulo(im, "SOLO EL", "ROUTER", "")
        txt(im, 540, 362, "en la esquina de la sala", 34, 650, GRIS)
        casa(im, "router", None, 0, barrido=(t - 3.0) / 2.2)
        nodo(im, M.ROUTER, t, "ROUTER")
        u = suave((t - 5.2) / 1.6)
        cifra(im, 1210, num(e_router["recamaras_pct"] * u) + " %", "de las recámaras ≥ −67 dBm",
              "el resto, a sufrir el «cargando…»", e_router["recamaras_pct"] / 100 * u, ROSA)
        leyenda(im); pie(im, t, "cada pared resta 9 dB en el modelo")
    elif t < 17.0:  # repetidor
        titulo(im, "A · UN", "REPETIDOR", "")
        txt(im, 540, 362, "en el pasillo", 34, 650, GRIS)
        casa(im, "router", "repetidor", (t - 9.0) / 2.0)
        enlace(im, M.ROUTER, M.REPETIDOR, t, (255, 73, 107), "mismo canal: va y vuelve", ambos=True)
        nodo(im, M.ROUTER, t, "ROUTER")
        nodo(im, M.REPETIDOR, t, "REPETIDOR", ROSA)
        u = suave((t - 11.0) / 1.8)
        if t < 14.0:
            cifra(im, 1210, num(e_rep["recamaras_pct"] * u) + " %", "de las recámaras ≥ −67 dBm",
                  "cubre casi todo… pero ojo", e_rep["recamaras_pct"] / 100 * u, ROSA)
        else:
            u2 = suave((t - 14.0) / 1.4)
            cifra(im, 1210, num(e_rep["recamaras_vel_mediana"] * u2, 0) + " Mbit/s",
                  "velocidad mediana en recámaras",
                  "una banda: recibe y emite repartiendo el tiempo (÷2)",
                  e_rep["recamaras_vel_mediana"] / 240 * u2, ROSA)
        leyenda(im); pie(im, t, "repetir no es gratis: comparte el canal")
    elif t < 20.0:  # bucle abierto
        titulo(im, "¿Y SI EL ENLACE", "FUERA DEDICADO?", "")
        casa(im, "repetidor", None, 0)
        im.paste(Image.new("RGB", (HW, HH), CARBON), (HX, HY),
                 Image.new("L", (HW, HH), 110))
        plano(im, HX, HY, HW, alfa=160)
        nodo(im, M.ROUTER, t, "ROUTER")
        nodo(im, M.REPETIDOR, t, "¿?", DORADO)
        txt(im, 540, 1300, "antes de verlo:", 40, 700, GRIS)
        txt(im, 540, 1396, "así lo medí", 72, 900, ORO)
        pie(im, t, "mismo plano, mismas paredes, mismos nodos")
    elif t < 24.0:  # código
        titulo(im, "ASÍ LO", "MEDÍ", "")
        casa(im, "repetidor", None, 0)
        im.paste(Image.new("RGB", (HW, HH), CARBON), (HX, HY),
                 Image.new("L", (HW, HH), 185))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((90, HY + 120, 990, HY + 500), 28, "#171214", DORADO, 3)
        for i, linea in enumerate(CODIGO):
            if t > 20.3 + i * 0.45:
                txt(im, 130, HY + 185 + i * 72, linea, 34, 600,
                    ORO if i >= 3 else BLANCO, "lm", maximo=830)
        txt(im, 540, 1210, "pared interior: −9 dB", 44, 800, BLANCO)
        txt(im, 540, 1296, "distancia: −20·log₁₀(d)", 44, 800, BLANCO)
        txt(im, 540, 1400, "modelo 2D simplificado, declarado en el repo",
            32, 600, GRIS, maximo=940)
        pie(im, t, "cifras medidas por el modelo, no copiadas")
    elif t < 33.0:  # mesh
        titulo(im, "B · MESH", "× 2 PUNTOS", "")
        txt(im, 540, 362, "pasillo + frente a las recámaras", 34, 650, GRIS)
        casa(im, "repetidor", "mesh", (t - 24.0) / 2.2)
        enlace(im, M.ROUTER, M.MESH_1, t, (204, 167, 87), "enlace dedicado")
        enlace(im, M.MESH_1, M.MESH_2, t, (204, 167, 87))
        nodo(im, M.ROUTER, t, "ROUTER")
        nodo(im, M.MESH_1, t, "MESH 1")
        nodo(im, M.MESH_2, t, "MESH 2")
        u = suave((t - 26.2) / 1.8)
        if t < 29.5:
            cifra(im, 1210, num(e_mesh["recamaras_pct"] * u) + " %", "de las recámaras ≥ −67 dBm",
                  "toda la casa por encima del umbral", u, DORADO)
        else:
            u2 = suave((t - 29.5) / 1.4)
            cifra(im, 1210, num(e_mesh["recamaras_vel_mediana"] * u2, 0) + " Mbit/s",
                  "velocidad mediana en recámaras",
                  "el retorno va por su propio enlace: no reparte",
                  e_mesh["recamaras_vel_mediana"] / 240 * u2, DORADO)
        leyenda(im); pie(im, t, "dos saltos cortos ganan a un salto largo")
    elif t < 40.0:  # contraste
        titulo(im, "EL", "CONTRASTE", "")
        txt(im, 540, 362, "velocidad mediana en recámaras", 34, 650, GRIS)
        for i, (clave, rotulo, color) in enumerate(
                (("repetidor", "REPETIDOR", ROSA), ("mesh", "MESH ×2", DORADO))):
            ox = 44 + i * 508
            im.paste(MINIS[clave], (ox, 430))
            plano(im, ox, 430, 472, etiquetas=False)
            txt(im, ox + 236, 790, rotulo, 38, 900, color)
        u = suave((t - 33.6) / 1.8)
        for i, (e, color) in enumerate(((e_rep, ROSA), (e_mesh, DORADO))):
            y = 880 + i * 190
            txt(im, 90, y, "repetidor" if i == 0 else "mesh", 36, 750, BLANCO, "lm")
            barra(im, 90, y + 44, 700, e["recamaras_vel_mediana"] / 240 * u, color)
            txt(im, 990, y + 60, num(e["recamaras_vel_mediana"] * u, 0), 54, 900, color, "rm")
        razon = e_mesh["recamaras_vel_mediana"] / e_rep["recamaras_vel_mediana"]
        txt(im, 540, 1330, num(razon) + "×", 150, 900, ORO)
        txt(im, 540, 1468, "más velocidad mediana en recámaras con mesh",
            36, 700, BLANCO, maximo=950)
        pie(im, t, "cobertura parecida; velocidad, no")
    elif t < 42.5:  # honestidad
        titulo(im, "OJO:", "LA UBICACIÓN MANDA", "", ROSA)
        casa(im, "mesh", None, 0)
        nodo(im, M.ROUTER, t, "ROUTER")
        nodo(im, M.MESH_1, t, "MESH 1")
        nodo(im, M.MESH_2, t, "MESH 2")
        txt(im, 540, 1210, "un repetidor bien puesto", 46, 800, BLANCO, maximo=950)
        txt(im, 540, 1290, "gana a un mesh mal puesto", 46, 800, ORO, maximo=950)
        txt(im, 540, 1396, "modelo 2D simplificado de una casa; tu casa varía",
            32, 600, GRIS, maximo=950)
        leyenda(im); pie(im, t, "nodos a media distancia, nunca en la zona muerta")
    else:
        escena_final(im, t)
        pie(im, t, "wifi-mesh-vs-repetidor · v1.0.0")
    return im


def main():
    """Renderiza los 1 350 fotogramas y muxa el audio en el mp4 final."""
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if AUDIO.exists():
        cmd += ["-i", str(AUDIO)]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    cmd += ["-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-crf", "17", "-preset", "fast", "-c:a", "aac", "-b:a", "192k",
            "-shortest", SALIDA]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)):
        proc.stdin.write(fotograma(n / FPS).tobytes())
    proc.stdin.close()
    proc.wait()
    print("listo", SALIDA, proc.returncode)


if __name__ == "__main__":
    main()
