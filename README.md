# wifi-mesh-vs-repetidor · v2.0.0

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

En esta simulación, la velocidad mediana con dos puntos mesh alcanza
3,4× la del repetidor. Cambian tanto el número de nodos como el tipo
de retorno. La comparación no aísla el efecto de una sola variable.

## Cómo se animan los frentes

La planta se transpone para ocupar el formato vertical. El router emite
en dorado, el repetidor en rosa y los puntos mesh en verde menta. Cada
pulso recorre 4,5 m por segundo de vídeo y sale uno cada 0,78 s.
Son tiempos de animación. El modelo no estima latencias reales.

En `modelo.py`, `campo` calcula la distancia y comprime la pérdida de
brillo para que los frentes débiles sigan siendo visibles. `onda` deja
a oscuras los puntos a los que aún no llega el frente. `emisiones` suma
el tiempo de viaje de cada salto y añade medio ciclo de espera al
repetidor para ilustrar el reparto de canal. Estas funciones visuales
son independientes de `resultados`. Los muebles y las ventanas son
elementos gráficos. Solo los tabiques y huecos del modelo afectan al RSSI.

## Reproducción

Se necesitan Python 3, NumPy, Pillow, pytest, FFmpeg con libx264 y
Montserrat. Se admite `~/.fonts/Montserrat-Variable.ttf` o el paquete
`fonts-montserrat` de Debian. El logo debe estar en `assets/logo-v2.png`.
La exportación final requiere `assets/audio.wav` preparado a −14 LUFS.

```bash
python3 modelo.py
python3 -m pytest -q tests/test_modelo.py
python3 render.py --mosaico  # mosaico-v200.png, 12 fotogramas
python3 render.py --previa   # previa-v200.mp4 sin audio
python3 render.py            # wifi-mesh-vs-repetidor-9x16-v200.mp4
```

Simulado con Python / NumPy · @reoxlab
