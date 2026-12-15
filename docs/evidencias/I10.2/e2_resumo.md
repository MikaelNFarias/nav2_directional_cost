# E2 completo: resumo (I10.2)

Gerado por `experiments/scripts/summary_e2_i102.py` a partir de `experiments/results/E2/metrics.csv`.
Congelado no rumo principal (direcao do primeiro passo do plano completo). Metricas no campo
completo, celula de destino (ver README, "Executor de experimentos e metricas"). Celulas:
soma | mediana [P25, P75]. Tempo: total_ms do Smac (busca + suavizacao), varia entre execucoes.

## 1. Resumo por campo e metodo

### Armazem, 12 pares entre estacoes

| Metodo | Caminho | Contramao (m) | Integral de b (m) | Custo direcional | Comprimento (m) | Nos expandidos | Tempo (ms) |
|---|---|---|---|---|---|---|---|
| original | bruto | 30.1 \| 1.35 [0.00, 3.94] | 3.1 \| 0.00 [0.00, 0.79] | 206.7 \| 17.75 [6.94, 24.79] | 144.4 \| 13.00 [6.94, 16.38] | 63724 \| 1570 [261, 13873] | 24.56 \| 1.05 [0.51, 4.47] |
|  | suavizado | 29.7 \| 1.31 [0.00, 3.85] | 2.9 \| 0.00 [0.00, 0.73] | 203.5 \| 17.43 [6.70, 24.14] | 141.3 \| 13.00 [6.69, 15.76] |  |  |
| congelado | bruto | 0.0 \| 0.00 [0.00, 0.00] | 3.4 \| 0.21 [0.00, 0.42] | 155.5 \| 15.00 [6.94, 16.86] | 152.5 \| 14.74 [6.94, 16.51] | 105199 \| 8571 [2094, 15394] | 41.28 \| 3.16 [1.09, 5.55] |
|  | suavizado | 0.0 \| 0.00 [0.00, 0.00] | 3.4 \| 0.21 [0.00, 0.43] | 152.8 \| 14.82 [6.70, 16.53] | 149.4 \| 14.51 [6.69, 16.10] |  |  |
| completo | bruto | 0.0 \| 0.00 [0.00, 0.00] | 2.9 \| 0.04 [0.00, 0.42] | 155.3 \| 14.99 [6.94, 16.84] | 153.1 \| 14.76 [6.94, 16.76] | 169443 \| 14824 [6018, 21012] | 73.72 \| 6.29 [3.29, 9.23] |
|  | suavizado | 0.0 \| 0.00 [0.00, 0.00] | 3.1 \| 0.07 [0.00, 0.42] | 152.5 \| 14.77 [6.75, 16.49] | 149.8 \| 14.51 [6.74, 16.31] |  |  |

### Armazem, 400 pares aleatorios (200 e inversos)

| Metodo | Caminho | Contramao (m) | Integral de b (m) | Custo direcional | Comprimento (m) | Nos expandidos | Tempo (ms) |
|---|---|---|---|---|---|---|---|
| original | bruto | 738.7 \| 0.19 [0.00, 3.28] | 116.5 \| 0.00 [0.00, 0.42] | 4577.3 \| 9.80 [5.03, 16.36] | 3022.3 \| 7.29 [4.02, 10.78] | 1513304 \| 2436 [871, 5644] | 827.54 \| 1.52 [0.79, 2.86] |
|  | suavizado | 728.2 \| 0.18 [0.00, 3.25] | 112.0 \| 0.00 [0.00, 0.42] | 4497.1 \| 9.55 [4.89, 15.96] | 2935.1 \| 6.99 [3.86, 10.56] |  |  |
| congelado | bruto | 266.6 \| 0.00 [0.00, 0.21] | 247.2 \| 0.00 [0.00, 0.42] | 3801.7 \| 8.77 [4.64, 13.38] | 3107.5 \| 7.41 [4.02, 11.00] | 2658219 \| 3970 [1428, 10634] | 1298.87 \| 2.23 [1.10, 5.02] |
|  | suavizado | 269.1 \| 0.00 [0.00, 0.29] | 242.9 \| 0.00 [0.00, 0.43] | 3745.3 \| 8.69 [4.54, 13.19] | 3033.0 \| 7.15 [3.86, 10.82] |  |  |
| completo | bruto | 92.2 \| 0.00 [0.00, 0.00] | 84.7 \| 0.00 [0.00, 0.40] | 3483.1 \| 8.29 [4.64, 12.57] | 3221.3 \| 7.41 [4.02, 11.66] | 3388866 \| 6473 [2696, 13935] | 2037.08 \| 3.92 [1.83, 8.19] |
|  | suavizado | 101.6 \| 0.00 [0.00, 0.00] | 87.4 \| 0.00 [0.00, 0.40] | 3430.9 \| 8.20 [4.54, 12.44] | 3147.6 \| 7.16 [3.90, 11.43] |  |  |

### Anel, 12 pares entre estacoes

| Metodo | Caminho | Contramao (m) | Integral de b (m) | Custo direcional | Comprimento (m) | Nos expandidos | Tempo (ms) |
|---|---|---|---|---|---|---|---|
| original | bruto | 36.7 \| 0.00 [0.00, 4.30] | 0.0 \| 0.00 [0.00, 0.00] | 218.2 \| 17.22 [11.78, 20.64] | 144.4 \| 13.00 [6.94, 16.38] | 63724 \| 1570 [261, 13873] | 24.56 \| 1.05 [0.51, 4.47] |
|  | suavizado | 36.5 \| 0.00 [0.00, 4.15] | 0.0 \| 0.00 [0.00, 0.00] | 215.3 \| 16.70 [11.72, 20.10] | 141.3 \| 13.00 [6.69, 15.76] |  |  |
| congelado | bruto | 2.8 \| 0.00 [0.00, 0.23] | 0.0 \| 0.00 [0.00, 0.00] | 164.5 \| 15.31 [8.30, 17.52] | 152.7 \| 14.49 [7.09, 16.45] | 124396 \| 9596 [2612, 17330] | 44.29 \| 3.68 [1.38, 5.55] |
|  | suavizado | 3.9 \| 0.00 [0.00, 0.59] | 0.0 \| 0.00 [0.00, 0.00] | 160.8 \| 15.07 [8.06, 17.21] | 148.3 \| 14.29 [6.85, 15.82] |  |  |
| completo | bruto | 0.0 \| 0.00 [0.00, 0.00] | 0.0 \| 0.00 [0.00, 0.00] | 161.1 \| 15.24 [7.83, 17.09] | 154.1 \| 14.61 [7.25, 16.39] | 167542 \| 14070 [6197, 20228] | 74.25 \| 5.85 [2.81, 9.40] |
|  | suavizado | 1.0 \| 0.00 [0.00, 0.00] | 0.0 \| 0.00 [0.00, 0.00] | 157.9 \| 15.04 [7.66, 16.61] | 150.5 \| 14.37 [7.07, 15.85] |  |  |

### Anel, 400 pares aleatorios (200 e inversos)

| Metodo | Caminho | Contramao (m) | Integral de b (m) | Custo direcional | Comprimento (m) | Nos expandidos | Tempo (ms) |
|---|---|---|---|---|---|---|---|
| original | bruto | 655.0 \| 0.00 [0.00, 1.80] | 0.0 \| 0.00 [0.00, 0.00] | 4378.9 \| 9.02 [5.44, 13.93] | 3022.3 \| 7.29 [4.02, 10.78] | 1513304 \| 2436 [871, 5644] | 827.54 \| 1.52 [0.79, 2.86] |
|  | suavizado | 655.2 \| 0.00 [0.00, 1.69] | 0.0 \| 0.00 [0.00, 0.00] | 4299.7 \| 8.79 [5.29, 13.56] | 2935.1 \| 6.99 [3.86, 10.56] |  |  |
| congelado | bruto | 309.8 \| 0.00 [0.00, 0.49] | 0.0 \| 0.00 [0.00, 0.00] | 3995.2 \| 8.99 [5.33, 13.98] | 3106.2 \| 7.30 [4.02, 11.19] | 2720167 \| 3932 [1680, 9802] | 1252.27 \| 2.08 [1.14, 4.50] |
|  | suavizado | 343.2 \| 0.00 [0.00, 1.00] | 0.0 \| 0.00 [0.00, 0.00] | 3918.4 \| 8.81 [5.24, 13.57] | 3017.9 \| 6.99 [3.88, 10.98] |  |  |
| completo | bruto | 104.9 \| 0.00 [0.00, 0.00] | 0.0 \| 0.00 [0.00, 0.00] | 3628.8 \| 8.57 [5.23, 13.09] | 3259.9 \| 7.42 [4.46, 11.73] | 3481840 \| 6262 [3221, 13853] | 2042.81 \| 3.87 [2.08, 7.92] |
|  | suavizado | 154.7 \| 0.00 [0.00, 0.36] | 0.0 \| 0.00 [0.00, 0.00] | 3564.4 \| 8.40 [5.10, 12.92] | 3177.7 \| 7.10 [4.23, 11.60] |  |  |

## 2. Comparacao pareada

Por par: o completo ganha (valor menor), empata (diferenca <= 1e-09 relativo, ou os dois <= 1e-09) ou perde. Wilcoxon pareado bilateral (scipy disponivel); n = pares sem empate. Com n pequeno (estacoes, n <= 12) o scipy usa a aproximacao normal com empates e avisa que a amostra e pequena: esses p sao so indicativos.

| Campo | Pares | Comparacao | Caminho | Custo: ganha / empata / perde | Wilcoxon custo (n, p) | Contramao: ganha / empata / perde | Wilcoxon contramao (n, p) |
|---|---|---|---|---|---|---|---|
| Armazem | stations | completo x congelado | bruto | 6 / 6 / 0 | 6, 0.028 | 0 / 12 / 0 | n = 0 |
| Armazem | stations | completo x congelado | suavizado | 6 / 2 / 4 | 10, 0.11 | 0 / 12 / 0 | n = 0 |
| Armazem | stations | completo x original | bruto | 6 / 6 / 0 | 6, 0.028 | 6 / 6 / 0 | 6, 0.027 |
| Armazem | stations | completo x original | suavizado | 6 / 2 / 4 | 10, 0.074 | 6 / 6 / 0 | 6, 0.027 |
| Armazem | random_400 | completo x congelado | bruto | 238 / 159 / 3 | 241, 4.6e-40 | 69 / 329 / 2 | 71, 2.7e-13 |
| Armazem | random_400 | completo x congelado | suavizado | 203 / 66 / 131 | 334, 1.4e-12 | 86 / 309 / 5 | 91, 7.7e-16 |
| Armazem | random_400 | completo x original | bruto | 322 / 78 / 0 | 322, 1.5e-54 | 191 / 209 / 0 | 191, 4.3e-33 |
| Armazem | random_400 | completo x original | suavizado | 276 / 21 / 103 | 379, 1.5e-33 | 196 / 202 / 2 | 198, 3.5e-34 |
| Anel | stations | completo x congelado | bruto | 8 / 4 / 0 | 8, 0.012 | 4 / 8 / 0 | 4, 0.068 |
| Anel | stations | completo x congelado | suavizado | 7 / 2 / 3 | 10, 0.059 | 4 / 8 / 0 | 4, 0.068 |
| Anel | stations | completo x original | bruto | 9 / 3 / 0 | 9, 0.0077 | 5 / 7 / 0 | 5, 0.043 |
| Anel | stations | completo x original | suavizado | 9 / 2 / 1 | 10, 0.013 | 5 / 7 / 0 | 5, 0.043 |
| Anel | random_400 | completo x congelado | bruto | 306 / 94 / 0 | 306, 6.3e-52 | 116 / 267 / 17 | 133, 7.6e-17 |
| Anel | random_400 | completo x congelado | suavizado | 264 / 15 / 121 | 385, 3.4e-29 | 126 / 234 / 40 | 166, 1.3e-14 |
| Anel | random_400 | completo x original | bruto | 320 / 80 / 0 | 320, 3.3e-54 | 170 / 230 / 0 | 170, 1.2e-29 |
| Anel | random_400 | completo x original | suavizado | 285 / 10 / 105 | 390, 5.8e-34 | 177 / 216 / 7 | 184, 1.3e-31 |

## 3. Ida e volta: Hausdorff entre A -> B e B -> A

Cada par nao ordenado uma vez (6 de estacoes, 200 aleatorios). "< 1 celula": Hausdorff < 0,05 m.

| Campo | Pares | Metodo | Caminho | Mediana [P25, P75] (m) | Maximo (m) | < 1 celula |
|---|---|---|---|---|---|---|
| Armazem | stations (6) | original | bruto | 0.21 [0.03, 0.48] | 0.57 | 2 |
| Armazem | stations (6) | original | suavizado | 0.18 [0.02, 0.46] | 0.55 | 2 |
| Armazem | stations (6) | congelado | bruto | 0.75 [0.40, 2.84] | 3.55 | 0 |
| Armazem | stations (6) | congelado | suavizado | 0.75 [0.36, 2.84] | 3.55 | 0 |
| Armazem | stations (6) | completo | bruto | 0.65 [0.49, 2.75] | 3.50 | 0 |
| Armazem | stations (6) | completo | suavizado | 0.65 [0.46, 2.75] | 3.50 | 0 |
| Armazem | random_400 (200) | original | bruto | 0.22 [0.11, 0.35] | 1.05 | 5 |
| Armazem | random_400 (200) | original | suavizado | 0.20 [0.07, 0.30] | 1.05 | 22 |
| Armazem | random_400 (200) | congelado | bruto | 0.35 [0.20, 0.65] | 6.69 | 7 |
| Armazem | random_400 (200) | congelado | suavizado | 0.35 [0.15, 0.65] | 6.65 | 19 |
| Armazem | random_400 (200) | completo | bruto | 0.60 [0.18, 0.75] | 7.06 | 12 |
| Armazem | random_400 (200) | completo | suavizado | 0.60 [0.15, 0.75] | 7.03 | 20 |
| Anel | stations (6) | original | bruto | 0.21 [0.03, 0.48] | 0.57 | 2 |
| Anel | stations (6) | original | suavizado | 0.18 [0.02, 0.46] | 0.55 | 2 |
| Anel | stations (6) | congelado | bruto | 0.82 [0.49, 2.24] | 2.70 | 0 |
| Anel | stations (6) | congelado | suavizado | 0.80 [0.48, 2.24] | 2.70 | 0 |
| Anel | stations (6) | completo | bruto | 1.85 [1.01, 2.69] | 3.50 | 0 |
| Anel | stations (6) | completo | suavizado | 1.85 [1.01, 2.69] | 3.50 | 0 |
| Anel | random_400 (200) | original | bruto | 0.22 [0.11, 0.35] | 1.05 | 5 |
| Anel | random_400 (200) | original | suavizado | 0.20 [0.07, 0.30] | 1.05 | 22 |
| Anel | random_400 (200) | congelado | bruto | 0.35 [0.21, 0.57] | 6.40 | 4 |
| Anel | random_400 (200) | congelado | suavizado | 0.30 [0.19, 0.55] | 6.40 | 13 |
| Anel | random_400 (200) | completo | bruto | 0.65 [0.35, 2.45] | 7.68 | 1 |
| Anel | random_400 (200) | completo | suavizado | 0.59 [0.28, 2.45] | 7.64 | 3 |

## 4. Conferencia dos 200 pares de random_200

- warehouse, original: 200 de 200 pares com caminho e nos iguais a `experiments/reference/smac2d_original/random_200`
- warehouse, completo: 200 de 200 pares com caminho e nos iguais a `experiments/results/I6.6/warehouse/random_200`
- ring, original: 200 de 200 pares com caminho e nos iguais a `experiments/reference/smac2d_original/random_200`
- ring, completo: 200 de 200 pares com caminho e nos iguais a `experiments/results/I6.6/ring/random_200`
