# wifi-mesh-vs-repetidor

Vídeo vertical Reox Lab (1080×1920, 45,0 s, 30 fps): ¿mesh o repetidor
para llevar wifi a las recámaras? Secuela del vídeo del wifi en el dormitorio.

## Modelo (2D simplificado, declarado)

Casa de 12 m × 8 m, router en la esquina de la sala. RSSI = −34 dBm a 1 m,
caída 20·log10(distancia), −9 dB por pared interior cruzada (las puertas no
atenúan). Umbral de wifi útil: −67 dBm. Velocidad proxy logística del RSSI
(tope 240 Mbit/s), limitada por el enlace de retorno: el repetidor de una
banda comparte canal (÷2); el mesh con enlace dedicado no reparte.

Escenarios: solo router · router + 1 repetidor en el pasillo ·
router + 2 puntos mesh (pasillo y frente a las recámaras).

## Resultados medidos por el modelo

| Escenario | Recámaras ≥ −67 dBm | Casa ≥ −67 dBm | Velocidad mediana en recámaras |
|---|---|---|---|
| Solo router | 18,3 % | 76,2 % | 17 Mbit/s |
| + repetidor | 94,6 % | 98,8 % | 66 Mbit/s |
| Mesh ×2 | 100,0 % | 100,0 % | 223 Mbit/s |

Veredicto: cobertura parecida, velocidad no — el mesh da 3,4× la velocidad
mediana en recámaras en este modelo. La ubicación manda: un repetidor bien
puesto gana a un mesh mal puesto. Tu casa varía; es un modelo 2D simplificado.

## Uso

```bash
python3 modelo.py        # imprime las métricas
python3 -m pytest -q     # pruebas
python3 render.py        # genera el mp4 (audio en assets/audio.wav)
```

Simulado con Python / NumPy. Música instrumental generada con ACE-Step 1.5
(MIT) para este vídeo. Ciencia y tecnología sin humo — @reoxlab
