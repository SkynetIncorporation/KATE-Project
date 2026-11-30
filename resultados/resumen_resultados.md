# Resultados — comparativo de estrategias de K.A.T.E.

Generado el 2026-11-29T22:16:15 · Python 3.14.10 · Linux-7.3.5-arch1-1-x86_64-with-glibc2.44 · 4 CPUs.

Barrido pequeño: n = 4..18, 10 semillas por n (150 instancias). Tiempos = mediana de 3 repeticiones (corridas rápidas).

## 1. Correctitud (contra el óptimo de fuerza bruta)

| Estrategia | Instancias con valor óptimo | Óptimo garantizado |
|---|---:|---:|
| Fuerza bruta | 150/150 (oráculo) | sí |
| Backtracking con cota | 150/150 | 150/150 |
| Backtracking sin cota | 150/150 | — |
| Voraz | 43/150 (28.7%) | no |

## 2. Tiempo de ejecución por n (mediana)

| n | Fuerza bruta | Voraz | Backtracking | BT sin cota | Aceleración BT vs FB | Aceleración cota (BT sin cota / BT) |
|---|---:|---:|---:|---:|---:|---:|
| 4 | 139.4 µs | 68.2 µs | 144.7 µs | 127.7 µs | 1.1× | 0.89× |
| 5 | 267.2 µs | 82.4 µs | 191.6 µs | 169.7 µs | 1.5× | 1.02× |
| 6 | 513.1 µs | 112.4 µs | 290.5 µs | 247.7 µs | 2.0× | 0.95× |
| 7 | 789.8 µs | 120.8 µs | 303.1 µs | 359.3 µs | 2.3× | 1.08× |
| 8 | 1.46 ms | 150.5 µs | 488.3 µs | 613.9 µs | 3.0× | 1.15× |
| 9 | 2.34 ms | 160.2 µs | 663.4 µs | 789.2 µs | 3.7× | 1.13× |
| 10 | 4.26 ms | 223.0 µs | 706.8 µs | 1.06 ms | 5.7× | 1.38× |
| 11 | 7.24 ms | 198.8 µs | 967.9 µs | 1.32 ms | 7.3× | 1.27× |
| 12 | 17.86 ms | 325.9 µs | 2.18 ms | 4.27 ms | 8.3× | 1.48× |
| 13 | 54.57 ms | 426.1 µs | 4.55 ms | 6.62 ms | 11.2× | 1.52× |
| 14 | 48.35 ms | 346.6 µs | 2.73 ms | 4.19 ms | 19.0× | 1.47× |
| 15 | 93.44 ms | 298.6 µs | 4.39 ms | 7.01 ms | 21.5× | 1.29× |
| 16 | 180.34 ms | 300.0 µs | 5.11 ms | 6.79 ms | 35.2× | 1.51× |
| 17 | 359.76 ms | 307.6 µs | 6.88 ms | 9.62 ms | 58.0× | 1.47× |
| 18 | 781.17 ms | 369.9 µs | 11.03 ms | 16.05 ms | 78.8× | 1.36× |

## 3. Dispersión del tiempo (media ± desv. [mín – máx])

| n | Fuerza bruta | Voraz | Backtracking |
|---|---:|---:|---:|
| 4 | 152.4 µs ± 38.9 µs [106.4 µs – 228.2 µs] | 70.6 µs ± 16.5 µs [55.7 µs – 112.0 µs] | 147.8 µs ± 43.8 µs [91.0 µs – 220.2 µs] |
| 5 | 268.9 µs ± 53.9 µs [162.4 µs – 373.5 µs] | 86.7 µs ± 14.1 µs [67.4 µs – 113.8 µs] | 176.5 µs ± 34.4 µs [120.6 µs – 221.7 µs] |
| 6 | 532.4 µs ± 159.8 µs [353.0 µs – 845.3 µs] | 123.9 µs ± 35.6 µs [86.1 µs – 206.4 µs] | 284.7 µs ± 75.1 µs [181.1 µs – 427.3 µs] |
| 7 | 910.8 µs ± 351.0 µs [538.6 µs – 1.63 ms] | 148.7 µs ± 67.5 µs [101.2 µs – 288.2 µs] | 371.5 µs ± 152.7 µs [236.5 µs – 659.4 µs] |
| 8 | 1.56 ms ± 492.4 µs [1.05 ms – 2.86 ms] | 185.5 µs ± 97.0 µs [117.2 µs – 443.5 µs] | 555.8 µs ± 151.4 µs [415.5 µs – 852.6 µs] |
| 9 | 2.42 ms ± 622.4 µs [1.57 ms – 3.41 ms] | 167.1 µs ± 27.5 µs [130.6 µs – 215.3 µs] | 718.2 µs ± 210.7 µs [497.7 µs – 1.14 ms] |
| 10 | 4.09 ms ± 683.8 µs [3.23 ms – 5.01 ms] | 230.2 µs ± 64.2 µs [145.2 µs – 323.5 µs] | 886.9 µs ± 380.5 µs [510.3 µs – 1.58 ms] |
| 11 | 7.33 ms ± 948.6 µs [5.66 ms – 9.49 ms] | 240.0 µs ± 87.5 µs [159.2 µs – 380.2 µs] | 1.16 ms ± 465.7 µs [736.9 µs – 2.03 ms] |
| 12 | 24.26 ms ± 12.70 ms [13.66 ms – 48.31 ms] | 348.8 µs ± 144.2 µs [185.4 µs – 585.4 µs] | 2.82 ms ± 1.66 ms [1.35 ms – 7.00 ms] |
| 13 | 56.38 ms ± 13.59 ms [41.02 ms – 87.99 ms] | 422.6 µs ± 80.8 µs [251.7 µs – 559.5 µs] | 4.73 ms ± 2.51 ms [1.65 ms – 9.40 ms] |
| 14 | 51.73 ms ± 7.36 ms [44.80 ms – 68.65 ms] | 387.3 µs ± 208.6 µs [225.6 µs – 937.3 µs] | 2.92 ms ± 1.23 ms [1.60 ms – 4.95 ms] |
| 15 | 96.85 ms ± 11.86 ms [84.60 ms – 123.77 ms] | 321.0 µs ± 69.0 µs [248.3 µs – 448.3 µs] | 5.26 ms ± 2.92 ms [2.33 ms – 9.47 ms] |
| 16 | 181.74 ms ± 9.43 ms [166.39 ms – 194.34 ms] | 328.0 µs ± 104.0 µs [231.9 µs – 565.2 µs] | 5.01 ms ± 2.17 ms [2.32 ms – 9.61 ms] |
| 17 | 436.77 ms ± 126.01 ms [346.79 ms – 648.79 ms] | 345.5 µs ± 96.9 µs [271.9 µs – 563.2 µs] | 7.48 ms ± 3.49 ms [3.95 ms – 15.01 ms] |
| 18 | 859.13 ms ± 199.15 ms [711.61 ms – 1.35 s] | 427.5 µs ± 138.2 µs [302.9 µs – 642.4 µs] | 12.43 ms ± 6.36 ms [4.44 ms – 25.47 ms] |

## 4. Trabajo realizado (mediana) y efecto de la poda

Fuerza bruta evalúa 2ⁿ subconjuntos; backtracking cuenta nodos visitados del árbol.

| n | FB (2ⁿ) | BT nodos | BT sin cota nodos | % espacio BT | % espacio BT sin cota | Nodos ahorrados por la cota | Podas factib. (BT) | Podas por cota (BT) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 16 | 6 | 8 | 34.375% | 50.000% | 29.2% | 3 | 4 |
| 5 | 32 | 8 | 12 | 23.438% | 37.500% | 35.4% | 6 | 6 |
| 6 | 64 | 8 | 21 | 13.281% | 32.812% | 53.0% | 8 | 10 |
| 7 | 128 | 12 | 30 | 9.375% | 23.047% | 51.5% | 12 | 12 |
| 8 | 256 | 18 | 51 | 7.031% | 19.922% | 63.7% | 16 | 18 |
| 9 | 512 | 22 | 64 | 4.395% | 12.500% | 64.2% | 32 | 29 |
| 10 | 1,024 | 20 | 88 | 1.953% | 8.643% | 73.7% | 30 | 26 |
| 11 | 2,048 | 28 | 106 | 1.392% | 5.176% | 69.2% | 51 | 39 |
| 12 | 4,096 | 54 | 172 | 1.318% | 4.187% | 71.0% | 93 | 66 |
| 13 | 8,192 | 68 | 238 | 0.830% | 2.899% | 71.2% | 133 | 90 |
| 14 | 16,384 | 62 | 252 | 0.381% | 1.538% | 72.6% | 140 | 86 |
| 15 | 32,768 | 106 | 378 | 0.323% | 1.155% | 67.2% | 267 | 146 |
| 16 | 65,536 | 116 | 358 | 0.178% | 0.546% | 70.9% | 306 | 164 |
| 17 | 131,072 | 166 | 426 | 0.126% | 0.325% | 70.7% | 356 | 203 |
| 18 | 262,144 | 200 | 632 | 0.076% | 0.241% | 62.2% | 626 | 286 |

## 5. Calidad del voraz (brecha respecto al óptimo)

Brecha = (óptimo − voraz) / óptimo × 100. Backtracking tiene brecha 0 en todas las instancias si la tabla 1 muestra 100%.

| n | Brecha media | Mediana | Desv. | Máxima | % instancias óptimas |
|---|---:|---:|---:|---:|---:|
| 4 | 18.93% | 17.64% | 18.94 | 51.83% | 30% |
| 5 | 17.90% | 17.64% | 17.51 | 52.32% | 30% |
| 6 | 7.39% | 3.92% | 9.42 | 27.85% | 50% |
| 7 | 11.08% | 10.88% | 11.95 | 33.33% | 40% |
| 8 | 13.27% | 6.91% | 12.86 | 38.68% | 10% |
| 9 | 11.01% | 7.12% | 12.19 | 36.86% | 20% |
| 10 | 12.99% | 8.57% | 13.92 | 47.78% | 10% |
| 11 | 8.52% | 5.29% | 9.88 | 25.10% | 30% |
| 12 | 7.45% | 5.37% | 8.23 | 21.91% | 30% |
| 13 | 5.05% | 2.24% | 5.80 | 13.70% | 40% |
| 14 | 6.27% | 7.37% | 5.16 | 13.68% | 30% |
| 15 | 7.99% | 8.93% | 4.76 | 14.52% | 10% |
| 16 | 3.28% | 0.73% | 4.68 | 12.41% | 50% |
| 17 | 8.14% | 7.49% | 7.59 | 24.38% | 30% |
| 18 | 9.58% | 11.15% | 5.84 | 16.72% | 20% |

Global: brecha media 9.92% · mediana 7.88% · desv. 11.17 · máxima 52.32% (n=5, semilla 5) · el voraz es óptimo en 28.7% de las instancias.

## 6. Ajustes de crecimiento empírico

Regresión de log(y) contra n sobre las medianas (n ≥ 8): y ≈ c·bⁿ.

| Medida | Base b ajustada | R² | Teórico |
|---|---:|---:|---:|
| Tiempo fuerza bruta | 1.871ⁿ | 0.9892 | 2ⁿ |
| Evaluaciones fuerza bruta | 2.000ⁿ | 1.0000 | 2ⁿ |
| Tiempo backtracking | 1.364ⁿ | 0.9371 | ≤ 2ⁿ (peor caso) |
| Nodos backtracking | 1.291ⁿ | 0.9661 | ≤ 2ⁿ (peor caso) |
| Tiempo backtracking sin cota | 1.377ⁿ | 0.9129 | ≤ 2ⁿ |
| Nodos backtracking sin cota | 1.281ⁿ | 0.9740 | ≤ 2ⁿ |

Voraz (tiempo ≈ c·n^k, n ≥ 8): k = 1.06, R² = 0.6711 (teórico ≈ n log n).


## 7. Escalabilidad más allá de la fuerza bruta (tope de 50,000 nodos)

| n | Voraz | Backtracking | Nodos BT | BT con óptimo garantizado | BT sin cota | Brecha voraz vs BT (media / máx) |
|---|---:|---:|---:|---:|---:|---:|
| 20 | 642.9 µs | 23.92 ms | 400 | 100% | 38.50 ms (100% garant.) | 6.12% / 15.64% |
| 25 | 695.5 µs | 65.18 ms | 489 | 100% | 118.13 ms (100% garant.) | 6.73% / 13.54% |
| 30 | 548.1 µs | 84.26 ms | 1,142 | 100% | 117.76 ms (100% garant.) | 7.95% / 14.10% |
| 40 | 763.4 µs | 550.16 ms | 4,696 | 100% | — | 4.83% / 12.16% |
| 50 | 950.1 µs | 1.45 s | 7,870 | 100% | — | 1.25% / 6.26% |
| 75 | 1.37 ms | 11.97 s | 47,150 | 60% | — | 0.00% / 0.00% |
| 100 | 1.93 ms | 15.66 s | 50,001 | 0% | — | 2.67% / 13.35% |

Cuando el backtracking no termina (óptimo no garantizado), devuelve su mejor horario encontrado: la brecha del voraz es entonces solo una cota inferior de la real.

## 8. Memoria (pico con tracemalloc, KiB)

| n | Fuerza bruta | Voraz | Backtracking (con cota) | Backtracking (solo factibilidad) |
|---|---:|---:|---:|---:|
| 6 | 1.1 | 1.3 | 4.0 | 4.1 |
| 8 | 1.1 | 1.3 | 4.2 | 4.3 |
| 10 | 1.2 | 1.3 | 4.4 | 4.5 |
| 12 | 1.2 | 1.3 | 4.6 | 4.7 |
| 14 | 1.2 | 1.6 | 4.8 | 5.1 |
| 16 | 1.2 | 1.6 | 5.2 | 5.4 |

## Lectura rápida (n máximo del barrido pequeño)

- n = 18: fuerza bruta 781.17 ms, backtracking 11.03 ms (78.8× más rápido), voraz 369.9 µs.
- El backtracking visita 0.076% del espacio 2ⁿ (0.241% sin cota); la cota ahorra 62.2% de los nodos restantes.
- De las ramas podadas por BT, 30.8% fueron por cota y el resto por factibilidad (traslapes / créditos).
