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
