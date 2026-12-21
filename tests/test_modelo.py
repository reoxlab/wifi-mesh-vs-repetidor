"""Pruebas del modelo wifi: física básica y orden de escenarios."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import modelo as M


def test_rssi_cae_con_distancia():
    """El RSSI a 8 m debe ser menor que a 1 m sin paredes de por medio."""
    assert M.rssi_punto((1, 6), (2, 6)) > M.rssi_punto((1, 6), (4.5, 6))


def test_pared_atenuua():
    """Cruzar paredes debe bajar el RSSI frente a la misma distancia libre."""
    libre = M.rssi_punto((6.5, 4.0), (6.5, 6.0))
    con_pared = M.rssi_punto((6.5, 4.0), (10.0, 1.5))
    assert con_pared < libre - 5


def test_orden_escenarios():
    """Mesh >= repetidor > solo router en recámaras y velocidad."""
    r = M.resultados()
    assert r["mesh"]["recamaras_pct"] >= r["repetidor"]["recamaras_pct"]
    assert r["repetidor"]["recamaras_pct"] > r["router"]["recamaras_pct"]
    assert r["mesh"]["recamaras_vel_mediana"] > r["repetidor"]["recamaras_vel_mediana"]


def test_velocidad_monotona_y_acotada():
    """La velocidad proxy crece con el RSSI y no supera el tope de 240."""
    assert M.velocidad_proxy(-80) < M.velocidad_proxy(-60) < M.velocidad_proxy(-40)
    assert M.velocidad_proxy(-20) <= 240.0


def test_retorno_mesh2_mas_fuerte():
    """El segundo punto mesh recibe mejor retorno que el repetidor lejano."""
    r = M.resultados()
    assert r["retornos_dbm"]["mesh_2"] > r["retornos_dbm"]["repetidor"]


def test_frente_avanza():
    """Comprueba sin entradas que el máximo avanza y no hay señal adelantada."""
    import numpy as np

    x = np.linspace(0, 3, 301)
    datos = M.campo((1, 6), x + 1, np.full_like(x, 6))
    for radio in (1, 2):
        onda = M.onda(*datos, radio / M.V)
        assert x[onda.argmax()] == radio
        assert not onda[x > radio].any()


def test_onda_puerta_y_tabique():
    """Compara sin entradas dos rayos de igual longitud a través de la pared 2."""
    import numpy as np

    intensidades = []
    for y in (5.5, 6.5):
        datos = M.campo((4, y), np.array([6.0]), np.array([y]))
        intensidades.append(M.onda(*datos, 2 / M.V)[0])
    assert 0 < intensidades[1] < intensidades[0]


def test_reemision():
    """Verifica sin entradas el silencio previo y el orden de los dos saltos."""
    import numpy as np

    mesh = M.emisiones("mesh")
    rep = M.emisiones("repetidor")
    assert 0 < mesh[1][1] < mesh[2][1]
    assert np.isclose(rep[1][1] - mesh[1][1], M.PERIODO / 2)
    for nodo, inicio in mesh[1:] + rep[1:]:
        datos = M.campo(nodo, *np.array(nodo)[:, None])
        assert M.onda(*datos, 0 - inicio)[0] == 0
        assert M.onda(*datos, 0)[0] == 1


def test_cifras_publicadas():
    """Valida sin entradas las cifras redondeadas de los tres escenarios."""
    r = M.resultados()
    assert [round(r[k]["recamaras_pct"], 1) for k in ("router", "repetidor", "mesh")] == [
        18.3,
        94.6,
        100.0,
    ]
    a, b = [r[k]["recamaras_vel_mediana"] for k in ("repetidor", "mesh")]
    assert (round(a), round(b), round(b / a, 1)) == (66, 223, 3.4)
