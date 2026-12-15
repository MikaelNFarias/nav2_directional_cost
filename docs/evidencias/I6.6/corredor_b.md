# Corredor B (mao dupla) no armazem: original, I6.3 e I6.6

Gerado por `experiments/scripts/corridor_b_i66.py`. Faixa = d < 0.3 m da linha central y = 4. Mao certa: +x ao sul, -x ao norte. Detalhe por plano em `experiments/results/I6.6/corredor_b.csv`.

Planos do armazem iguais ao I6.3 (caminho bruto): 110 de 212; diferentes: 102. Planos que passam pelo B: 112.

## Pares entre estacoes

| Plano | Caminho | Planos no B | Comprimento na faixa (m, soma) | Integral de b (m, soma) | Planos com trecho na faixa | Mao certa (media) | Planos 100% na mao certa |
|---|---|---|---|---|---|---|---|
| original | bruto | 4 | 6.19 | 3.15 | 4 | 0.500 | 0 |
| original | suavizado | 4 | 5.93 | 2.91 | 4 | 0.500 | 0 |
| I6.3 | bruto | 6 | 49.25 | 41.27 | 6 | 0.943 | 0 |
| I6.3 | suavizado | 6 | 48.47 | 40.52 | 6 | 0.916 | 0 |
| I6.6 | bruto | 6 | 19.86 | 2.93 | 6 | 0.959 | 2 |
| I6.6 | suavizado | 6 | 20.16 | 3.06 | 6 | 0.955 | 2 |

## 200 pares aleatorios

| Plano | Caminho | Planos no B | Comprimento na faixa (m, soma) | Integral de b (m, soma) | Planos com trecho na faixa | Mao certa (media) | Planos 100% na mao certa |
|---|---|---|---|---|---|---|---|
| original | bruto | 94 | 115.67 | 58.76 | 71 | 0.441 | 22 |
| original | suavizado | 94 | 112.67 | 56.38 | 72 | 0.451 | 23 |
| I6.3 | bruto | 106 | 497.67 | 409.87 | 95 | 0.887 | 23 |
| I6.3 | suavizado | 106 | 487.85 | 400.55 | 95 | 0.856 | 22 |
| I6.6 | bruto | 106 | 224.58 | 40.39 | 95 | 0.901 | 43 |
| I6.6 | suavizado | 106 | 226.87 | 41.69 | 95 | 0.897 | 42 |

## Pares entre estacoes que passam pelo B (caminho bruto)

| Par | Sentido | Faixa original / I6.3 / I6.6 (m) | Integral de b original / I6.3 / I6.6 (m) | Sul/norte original (m) | Sul/norte I6.3 (m) | Sul/norte I6.6 (m) | I6.6 = I6.3 | Custo no campo novo: original / I6.3 / I6.6 |
|---|---|---|---|---|---|---|---|---|
| S1S4 | +x | 1.55 / 8.20 / 0.83 | 0.79 / 5.16 / 0.42 | 4.23 / 4.23 | 7.92 / 0.35 | 7.97 / 0.33 | nao | 24.258 / 19.191 / 16.838 |
| S2S3 | +x | 1.55 / 8.20 / 0.59 | 0.79 / 7.60 / 0.09 | 4.26 / 4.20 | 7.84 / 0.42 | 8.06 / 0.00 | nao | 24.001 / 20.379 / 16.813 |
| S2S4 | +x | 0.00 / 8.30 / 8.54 | 0.00 / 7.82 / 0.95 | 0.00 / 0.00 | 7.45 / 0.78 | 7.76 / 0.79 | nao | 28.322 / 20.584 / 17.471 |
| S3S1 | -x | 0.00 / 8.30 / 8.61 | 0.00 / 7.82 / 0.95 | 0.00 / 0.00 | 0.64 / 7.59 | 0.65 / 7.90 | nao | 28.400 / 20.655 / 17.541 |
| S3S2 | -x | 1.55 / 8.13 / 0.52 | 0.79 / 7.49 / 0.09 | 3.21 / 5.25 | 0.28 / 7.99 | 0.00 / 8.06 | nao | 22.329 / 20.324 / 16.813 |
| S4S1 | -x | 1.55 / 8.13 / 0.76 | 0.79 / 5.39 / 0.42 | 5.28 / 3.18 | 0.35 / 7.92 | 0.33 / 7.97 | nao | 26.382 / 19.303 / 16.838 |

## Linha mais usada dentro do B (caminho bruto, pares entre estacoes)

| Par | original | I6.3 | I6.6 |
|---|---|---|---|
| S1S4 | y = 3.475 (58 celulas; b = 0.000, kappa = 1.000) | y = 3.875 (138 celulas; b = 0.629, kappa = 0.376) | y = 3.675 (149 celulas; b = 0.000, kappa = 1.000) |
| S2S3 | y = 3.475 (60 celulas; b = 0.000, kappa = 1.000) | y = 3.975 (140 celulas; b = 0.983, kappa = 0.020) | y = 3.675 (158 celulas; b = 0.000, kappa = 1.000) |
| S2S4 | - | y = 3.975 (150 celulas; b = 0.983, kappa = 0.020) | y = 3.725 (142 celulas; b = 0.017, kappa = 0.980) |
| S3S1 | - | y = 4.025 (150 celulas; b = 0.983, kappa = 0.020) | y = 4.275 (142 celulas; b = 0.017, kappa = 0.980) |
| S3S2 | y = 4.525 (77 celulas; b = 0.000, kappa = 1.000) | y = 4.025 (123 celulas; b = 0.983, kappa = 0.020) | y = 4.325 (158 celulas; b = 0.000, kappa = 1.000) |
| S4S1 | y = 3.475 (79 celulas; b = 0.000, kappa = 1.000) | y = 4.125 (118 celulas; b = 0.629, kappa = 0.376) | y = 4.325 (149 celulas; b = 0.000, kappa = 1.000) |

Planos do I6.6 que custam mais, no campo novo, que o do I6.3 ou o original: 0 []
