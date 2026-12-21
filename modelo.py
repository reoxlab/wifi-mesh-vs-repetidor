"""Modelo 2D simplificado de cobertura wifi en una casa de 12 m × 8 m.

Supuestos declarados (ver README/SPEC): RSSI = -34 dBm a 1 m, caída
20·log10(distancia), 9 dB por pared interior cruzada. El cliente se
conecta al nodo con mejor RSSI. La velocidad es un proxy logístico del
RSSI (tope 240 Mbit/s), limitado por el enlace de retorno (backhaul):
el repetidor de una banda comparte canal, así que su retorno y su
emisión se reparten el tiempo (÷2); el mesh con enlace dedicado no.
"""
import numpy as np

ANCHO, ALTO = 12.0, 8.0          # casa en metros
REF_DBM = -34.0                  # RSSI a 1 m del nodo
PARED_DB = 9.0                   # atenuación por pared interior (5 GHz, tabique)
UMBRAL_DBM = -67.0               # wifi útil para vídeo HD / llamadas

# Paredes interiores como segmentos (x1, y1, x2, y2) en metros, y hacia abajo.
# Plano: cocina arriba-izquierda, sala abajo-izquierda, pasillo al centro,
# baño arriba-centro, dos recámaras a la derecha.
PAREDES = [
    (0.0, 3.0, 4.0, 3.0),    # cocina | sala
    (4.0, 0.0, 4.0, 3.0),    # cocina | baño/pasillo
    (5.0, 3.0, 5.0, 8.0),    # sala | pasillo-comedor
    (4.0, 2.5, 8.0, 2.5),    # baño | pasillo
    (8.0, 0.0, 8.0, 5.5),    # pasillo | recámaras
    (8.0, 3.0, 12.0, 3.0),   # recámara 1 | recámara 2
    (8.0, 5.5, 12.0, 5.5),   # recámara 2 | estudio
    (5.0, 5.5, 8.0, 5.5),    # pasillo | comedor (parcial)
]
# Huecos de puerta: se restan de las paredes al contar cruces (aprox.: si el
# cruce cae dentro del hueco, no atenúa). Formato (índice pared, t0, t1).
PUERTAS = [(2, 0.42, 0.58), (4, 0.30, 0.42), (4, 0.68, 0.80), (0, 0.75, 0.95)]

ROUTER = (0.7, 7.3)              # esquina de la sala
REPETIDOR = (6.2, 4.2)           # pasillo
MESH_1 = (6.2, 4.2)              # pasillo (mismo punto que el repetidor)
MESH_2 = (8.7, 4.1)              # frente a las recámaras

RECAMARAS = [(8.0, 0.0, 12.0, 3.0), (8.0, 3.0, 12.0, 5.5)]  # x0,y0,x1,y1


def cruces(x0, y0, X, Y):
    """Cuenta paredes cruzadas desde el nodo (x0, y0) hasta cada punto (X, Y).

    Parámetros: origen en metros y arreglos X, Y de destino. Devuelve un
    arreglo con el número de paredes cruzadas (las puertas no cuentan).
    """
    total = np.zeros_like(X, dtype=float)
    for i, (ax, ay, bx, by) in enumerate(PAREDES):
        # Intersección de segmentos origen->punto con la pared (paramétrica).
        d1x, d1y = X - x0, Y - y0
        d2x, d2y = bx - ax, by - ay
        den = d1x * (-d2y) - d1y * (-d2x)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((ax - x0) * (-d2y) - (ay - y0) * (-d2x)) / den
            u = (d1x * (ay - y0) - d1y * (ax - x0)) / den
        cruza = (t > 0.02) & (t < 0.98) & (u >= 0.0) & (u <= 1.0)
        for (pi, t0, t1) in PUERTAS:
            if pi == i:
                cruza &= ~((u >= t0) & (u <= t1))
        total += cruza
    return total


def rssi_nodo(nodo, X, Y):
    """Devuelve el RSSI en dBm del nodo en los puntos (X, Y) en metros."""
    d = np.maximum(np.hypot(X - nodo[0], Y - nodo[1]), 0.4)
    return REF_DBM - 20.0 * np.log10(d) - PARED_DB * cruces(nodo[0], nodo[1], X, Y)


def velocidad_proxy(rssi):
    """Convierte RSSI en dBm a velocidad proxy en Mbit/s (logística, tope 240)."""
    return 240.0 / (1.0 + np.exp(-(np.asarray(rssi, dtype=float) + 60.0) / 5.0))


def rssi_punto(nodo, punto):
    """Devuelve el RSSI en dBm de un nodo en un punto concreto (metros)."""
    return float(rssi_nodo(nodo, np.array([punto[0]]), np.array([punto[1]]))[0])


def escenario(nodos, retornos):
    """Evalúa un escenario en la malla de la casa.

    Parámetros: nodos = lista de posiciones (el primero es el router);
    retornos = lista paralela con (RSSI de retorno en dBm o None para el
    router, factor de reparto de canal: 0,5 repetidor una banda, 1 mesh
    con enlace dedicado). Devuelve dict con mapas de RSSI y velocidad y
    las métricas de recámaras y casa completa.
    """
    xs = np.linspace(0.1, ANCHO - 0.1, 240)
    ys = np.linspace(0.1, ALTO - 0.1, 160)
    X, Y = np.meshgrid(xs, ys)
    mapas = [rssi_nodo(n, X, Y) for n in nodos]
    pila = np.stack(mapas)
    mejor = np.argmax(pila, axis=0)
    rssi = np.max(pila, axis=0)
    vel = velocidad_proxy(rssi)
    # Limitar por el retorno del nodo elegido y su reparto de canal.
    for i, (ret, factor) in enumerate(retornos):
        if ret is None:
            continue
        tope = velocidad_proxy(ret) * factor
        vel = np.where(mejor == i, np.minimum(vel * factor, tope), vel)
    mascara_rec = np.zeros_like(rssi, dtype=bool)
    for (x0, y0, x1, y1) in RECAMARAS:
        mascara_rec |= (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
    return {
        "X": X, "Y": Y, "rssi": rssi, "velocidad": vel, "mejor": mejor,
        "recamaras_pct": float(100.0 * np.mean(rssi[mascara_rec] >= UMBRAL_DBM)),
        "casa_pct": float(100.0 * np.mean(rssi >= UMBRAL_DBM)),
        "recamaras_vel_mediana": float(np.median(vel[mascara_rec])),
        "recamaras_rssi_mediano": float(np.median(rssi[mascara_rec])),
        "mascara_recamaras": mascara_rec,
    }


def resultados():
    """Calcula los tres escenarios (solo router, repetidor, mesh) y devuelve
    un dict con sus mapas/métricas y los RSSI de retorno de cada nodo."""
    ret_rep = rssi_punto(ROUTER, REPETIDOR)
    ret_m1 = rssi_punto(ROUTER, MESH_1)
    ret_m2 = rssi_punto(MESH_1, MESH_2)
    return {
        "router": escenario([ROUTER], [(None, 1.0)]),
        "repetidor": escenario([ROUTER, REPETIDOR], [(None, 1.0), (ret_rep, 0.5)]),
        "mesh": escenario([ROUTER, MESH_1, MESH_2],
                          [(None, 1.0), (ret_m1, 1.0), (ret_m2, 1.0)]),
        "retornos_dbm": {"repetidor": ret_rep, "mesh_1": ret_m1, "mesh_2": ret_m2},
    }


if __name__ == "__main__":
    r = resultados()
    for nombre in ("router", "repetidor", "mesh"):
        e = r[nombre]
        print(f"{nombre:10s} recámaras ≥-67 dBm: {e['recamaras_pct']:5.1f} %  "
              f"casa: {e['casa_pct']:5.1f} %  vel. mediana recámaras: "
              f"{e['recamaras_vel_mediana']:6.1f} Mbit/s  RSSI mediano rec.: "
              f"{e['recamaras_rssi_mediano']:5.1f} dBm")
    print("retornos dBm:", {k: round(v, 1) for k, v in r["retornos_dbm"].items()})


# Reloj didáctico en metros por segundo de vídeo, sin efecto en las métricas.
V = 4.5
PERIODO = 0.78


def emisiones(clave):
    """Devuelve pares (nodo, inicio en segundos) para el escenario indicado.

    El repetidor espera medio ciclo tras recibir el primer frente. En mesh
    cada salto usa su propio enlace y puede emitir en cuanto llega el frente.
    """
    nodos = {"router": (), "repetidor": (REPETIDOR,), "mesh": (MESH_1, MESH_2)}
    pasos = [(ROUTER, 0.0)]
    for nodo in nodos[clave]:
        anterior, inicio = pasos[-1]
        viaje = np.hypot(nodo[0] - anterior[0], nodo[1] - anterior[1]) / V
        espera = PERIODO / 2 if clave == "repetidor" else 0
        pasos.append((nodo, inicio + viaje + espera))
    return pasos


def campo(nodo, X, Y):
    """Devuelve distancia y brillo para el nodo y las coordenadas X, Y en m.

    Comprimimos el rango visual para distinguir incluso los frentes débiles.
    Los huecos de puerta siguen libres según cruces().
    """
    d = np.hypot(X - nodo[0], Y - nodo[1])
    perdida = PARED_DB * cruces(*nodo, X, Y)
    brillo = 10 ** (-perdida / 42) / np.sqrt(1 + d / 6)
    return d, brillo.astype(np.float32)


def onda(d, brillo, t):
    """Devuelve intensidad del frente y su estela a t segundos de la emisión.

    d y brillo proceden de campo(). El módulo repite pulsos solo detrás
    del primer frente, para que nunca aparezcan antes de su llegada.
    """
    radio = V * t
    fase = (radio - d) % (V * PERIODO)
    pulso = 1 / (1 + (fase / 0.14) ** 2)
    return np.where(d <= radio, brillo * pulso, 0)
