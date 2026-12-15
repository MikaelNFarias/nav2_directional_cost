# I6.3: planos com campo direcional, original x com campo

Gerado por `experiments/scripts/plot_plans_i63.py`. Custo direcional em metros: soma de
`edge_cost` (celula de destino) com c0 = 1 + w*m/252, o que o Smac minimiza, avaliada
no caminho bruto da busca e no plano suavizado. "orig" = Smac original (referencia do
I6.1) avaliado no mesmo campo; "campo" = Smac com o campo ligado. Tempo = plano completo
(busca + suavizacao); varia de uma execucao para outra.

## armazem (field_warehouse)

| par | comprimento suav. (m) orig / campo | custo dir. bruto orig / campo | custo dir. suav. orig / campo | nos expandidos orig / campo | tempo (ms) orig / campo |
|---|---|---|---|---|---|
| S1→S2 | 6.69 / 6.74 | 6.94 / 6.94 | 6.70 / 6.75 | 2617 / 6021 | 2.0 / 4.2 |
| S1→S3 | 13.00 / 13.00 | 13.00 / 13.00 | 13.00 / 13.00 | 261 / 10216 | 0.9 / 5.9 |
| S1→S4 | 15.80 / 16.08 | 23.76 / 16.59 | 23.16 / 16.30 | 13889 / 22128 | 6.6 / 14.0 |
| S2→S1 | 6.69 / 6.74 | 6.94 / 6.94 | 6.70 / 6.75 | 2710 / 6035 | 2.3 / 4.4 |
| S2→S3 | 15.78 / 16.03 | 23.51 / 16.56 | 22.92 / 16.26 | 13868 / 18897 | 7.1 / 11.7 |
| S2→S4 | 13.00 / 16.12 | 28.32 / 16.65 | 28.32 / 16.41 | 261 / 16725 | 0.8 / 11.6 |
| S3→S1 | 13.00 / 16.14 | 28.40 / 16.72 | 28.40 / 16.37 | 261 / 19126 | 0.3 / 11.4 |
| S3→S2 | 15.76 / 16.01 | 21.83 / 16.56 | 21.22 / 16.19 | 14216 / 20753 | 7.1 / 12.5 |
| S3→S4 | 6.42 / 6.42 | 6.48 / 6.48 | 6.42 / 6.42 | 523 / 4540 | 1.0 / 2.8 |
| S4→S1 | 15.77 / 15.99 | 25.89 / 16.59 | 25.25 / 16.13 | 14341 / 23538 | 6.7 / 14.5 |
| S4→S2 | 13.00 / 13.00 | 13.18 / 13.18 | 13.18 / 13.18 | 261 / 11234 | 0.6 / 7.6 |
| S4→S3 | 6.42 / 6.42 | 6.48 / 6.48 | 6.42 / 6.43 | 516 / 4568 | 0.5 / 3.8 |
| **media dos 12 pares** | 11.78 / 12.39 | 17.06 / 12.72 | 16.81 / 12.52 | 5310 / 13648 | 2.99 / 8.70 |
| **media dos 200 pares aleatorios** | 7.34 / 7.73 | 11.14 / 8.34 | 10.94 / 8.23 | 3751 / 8149 | 1.70 / 4.06 |

- media dos 12 pares: caminho bruto igual ao original em 2; plano suavizado com campo mais caro que o original suavizado em 4 (P15).
- media dos 200 pares aleatorios: caminho bruto igual ao original em 10; plano suavizado com campo mais caro que o original suavizado em 64 (P15).


## anel (field_ring)

| par | comprimento suav. (m) orig / campo | custo dir. bruto orig / campo | custo dir. suav. orig / campo | nos expandidos orig / campo | tempo (ms) orig / campo |
|---|---|---|---|---|---|
| S1→S2 | 6.69 / 6.73 | 7.04 / 6.99 | 6.79 / 6.78 | 2617 / 4763 | 2.0 / 2.7 |
| S1→S3 | 13.00 / 13.00 | 13.36 / 13.36 | 13.36 / 13.36 | 261 / 8729 | 0.9 / 4.0 |
| S1→S4 | 15.80 / 17.51 | 22.84 / 18.64 | 22.17 / 18.39 | 13889 / 25689 | 6.6 / 12.0 |
| S2→S1 | 6.69 / 6.74 | 6.94 / 6.94 | 6.70 / 6.75 | 2710 / 5210 | 2.3 / 3.1 |
| S2→S3 | 15.78 / 15.81 | 17.20 / 17.11 | 16.61 / 16.60 | 13868 / 19732 | 7.1 / 8.8 |
| S2→S4 | 13.00 / 15.74 | 37.13 / 16.95 | 37.13 / 16.57 | 261 / 16883 | 0.8 / 7.3 |
| S3→S1 | 13.00 / 15.83 | 37.12 / 17.00 | 37.12 / 16.63 | 261 / 18124 | 0.3 / 8.1 |
| S3→S2 | 15.76 / 16.64 | 19.91 / 18.61 | 19.41 / 18.17 | 14216 / 24830 | 7.1 / 11.7 |
| S3→S4 | 6.42 / 6.42 | 6.80 / 6.73 | 6.68 / 6.61 | 523 / 4082 | 1.0 / 2.1 |
| S4→S1 | 15.77 / 15.89 | 17.25 / 17.09 | 16.78 / 16.59 | 14341 / 21716 | 6.7 / 9.1 |
| S4→S2 | 13.00 / 13.00 | 13.52 / 13.52 | 13.52 / 13.52 | 261 / 11258 | 0.6 / 4.8 |
| S4→S3 | 6.42 / 7.18 | 19.13 / 8.12 | 19.02 / 7.96 | 516 / 6526 | 0.5 / 3.4 |
| **media dos 12 pares** | 11.78 / 12.54 | 18.19 / 13.42 | 17.94 / 13.16 | 5310 / 13962 | 2.99 / 6.43 |
| **media dos 200 pares aleatorios** | 7.34 / 7.87 | 10.53 / 8.87 | 10.33 / 8.71 | 3751 / 8501 | 1.70 / 3.87 |

- media dos 12 pares: caminho bruto igual ao original em 2; plano suavizado com campo mais caro que o original suavizado em 1 (P15).
- media dos 200 pares aleatorios: caminho bruto igual ao original em 6; plano suavizado com campo mais caro que o original suavizado em 51 (P15).


