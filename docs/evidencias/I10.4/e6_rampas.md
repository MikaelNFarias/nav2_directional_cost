# E6: rampa, so energia x energia + risco (I10.4)

Gerado por `experiments/scripts/e6_e7_i104.py` a partir de `experiments/results/E6` (completo, lambda = 2).
"so energia": delta_max = rho_f = rho_l = 0 (eps = 4). Plano suavizado. Passa: algum trecho com destino na
faixa da rampa leste (x 11-15, y 2,4-5,6: rampa e passagens laterais) ou no retangulo da lombada; usa: algum
trecho com destino numa celula inclinada da rampa. Inclinacao maxima: maior atan|grad h| percorrido, graus
(maximo | mediana entre os planos que usam). Custo: soma do custo direcional dos planos que passam.

## Campos

| Campo | q maximo | C_min | onde (q maximo / C_min) |
|---|---|---|---|
| warehouse | 0.6367 | 0.7361 | (6.775, 6.825) / (6.775, 6.825) |
| ring | 0.6367 | 0.7361 | (6.775, 6.825) / (6.775, 6.825) |
| warehouse_so_energia | 0.8527 | 0.2947 | (6.525, 6.825) / (6.525, 6.575) |
| ring_so_energia | 0.8527 | 0.2947 | (6.525, 6.825) / (6.525, 6.575) |

## Planos que passam pela rampa leste ou pela lombada

| Campo | Pares | Rampa | Passam | Usam | Comprimento sobre inclinacao (m) | Inclinacao maxima (graus) | Custo dos que passam |
|---|---|---|---|---|---|---|---|
| warehouse | stations | ramp_east | 8 | 0 | 0.00 | - | 112.85 |
| ring | stations | ramp_east | 8 | 2 | 5.82 | 6.00 \| 6.00 | 117.52 |
| warehouse_so_energia | stations | ramp_east | 8 | 0 | 0.00 | - | 113.52 |
| ring_so_energia | stations | ramp_east | 8 | 3 | 8.75 | 6.00 \| 6.00 | 117.99 |
| warehouse | stations | bump_C | 1 | 1 | 2.70 | 10.00 \| 10.00 | 13.18 |
| ring | stations | bump_C | 1 | 1 | 2.70 | 10.00 \| 10.00 | 13.52 |
| warehouse_so_energia | stations | bump_C | 1 | 1 | 2.70 | 10.00 \| 10.00 | 13.00 |
| ring_so_energia | stations | bump_C | 2 | 2 | 5.40 | 10.00 \| 10.00 | 31.68 |
| warehouse | random_400 | ramp_east | 217 | 23 | 39.35 | 6.00 \| 6.00 | 2217.11 |
| ring | random_400 | ramp_east | 224 | 26 | 48.09 | 6.00 \| 6.00 | 2373.64 |
| warehouse_so_energia | random_400 | ramp_east | 217 | 23 | 39.56 | 6.00 \| 6.00 | 2217.33 |
| ring_so_energia | random_400 | ramp_east | 225 | 27 | 51.17 | 6.00 \| 6.00 | 2392.25 |
| warehouse | random_400 | bump_C | 51 | 51 | 80.95 | 10.00 \| 10.00 | 588.84 |
| ring | random_400 | bump_C | 57 | 57 | 99.89 | 10.00 \| 10.00 | 713.94 |
| warehouse_so_energia | random_400 | bump_C | 51 | 51 | 80.99 | 10.00 \| 10.00 | 584.73 |
| ring_so_energia | random_400 | bump_C | 57 | 57 | 103.09 | 10.00 \| 10.00 | 707.46 |

## Ida e volta na rampa

Pares com inverso em que a ida ou a volta passa pela rampa (cada par nao ordenado uma vez). Quando os
dois usam a rampa: Hausdorff entre as partes dos caminhos BRUTOS sobre a rampa (0 = mesmas celulas) e
custo dessas partes (soma de edge_cost) na ida e na volta. Hausdorff do plano inteiro (suavizado) do
metrics.csv: mediana.

| Campo | Pares | Rampa | Pares (ida ou volta passa) | Os dois usam | Nenhum usa | So um usa | Mesmas celulas na rampa (dos que usam) | Hausdorff na rampa, mediana / max (m) | \|custo ida - custo volta\| na rampa, mediana / max | Hausdorff do plano, mediana (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| warehouse | stations | ramp_east | 5 | 0 | 5 | 0 | 0 de 0 | - | - | 0.65 |
| ring | stations | ramp_east | 5 | 0 | 3 | 2 | 0 de 0 | - | - | 2.65 |
| warehouse_so_energia | stations | ramp_east | 5 | 0 | 5 | 0 | 0 de 0 | - | - | 0.65 |
| ring_so_energia | stations | ramp_east | 5 | 0 | 2 | 3 | 0 de 0 | - | - | 2.70 |
| warehouse | stations | bump_C | 1 | 0 | 0 | 1 | 0 de 0 | - | - | 3.45 |
| ring | stations | bump_C | 1 | 0 | 0 | 1 | 0 de 0 | - | - | 2.65 |
| warehouse_so_energia | stations | bump_C | 1 | 0 | 0 | 1 | 0 de 0 | - | - | 3.45 |
| ring_so_energia | stations | bump_C | 2 | 0 | 0 | 2 | 0 de 0 | - | - | 2.71 |
| warehouse | random_400 | ramp_east | 125 | 11 | 113 | 1 | 0 de 11 | 0.07 / 2.70 | 0.181 / 2.145 | 0.65 |
| ring | random_400 | ramp_east | 132 | 9 | 115 | 8 | 0 de 9 | 0.07 / 2.70 | 0.237 / 2.145 | 1.00 |
| warehouse_so_energia | random_400 | ramp_east | 125 | 11 | 113 | 1 | 0 de 11 | 0.10 / 2.70 | 0.189 / 2.131 | 0.65 |
| ring_so_energia | random_400 | ramp_east | 133 | 9 | 115 | 9 | 0 de 9 | 0.07 / 2.70 | 0.261 / 2.131 | 1.05 |
| warehouse | random_400 | bump_C | 33 | 18 | 0 | 15 | 0 de 18 | 0.05 / 3.05 | 1.646 / 3.787 | 3.35 |
| ring | random_400 | bump_C | 39 | 18 | 0 | 21 | 0 de 18 | 2.08 / 3.05 | 1.678 / 3.787 | 3.49 |
| warehouse_so_energia | random_400 | bump_C | 33 | 18 | 0 | 15 | 0 de 18 | 0.05 / 3.05 | 1.820 / 3.862 | 3.35 |
| ring_so_energia | random_400 | bump_C | 39 | 18 | 0 | 21 | 0 de 18 | 2.25 / 3.05 | 2.093 / 3.821 | 3.42 |

## Padrao x so energia

Caminhos brutos diferentes entre as variantes; entre os planos que nao usam celula inclinada em nenhuma
das duas, quantos tem o mesmo custo (1e-9 relativo; fora das rampas os dois campos sao iguais); nos
expandidos (mediana); planos que pararam perto do objetivo pela regra de aproximacao (P26).

| Campo | Pares | Caminhos diferentes | Sem rampa nas duas: mesmo custo | Nos padrao | Nos so energia | Aprox. padrao / so energia |
|---|---|---|---|---|---|---|
| warehouse | stations | 10 de 12 | 11 de 11 | 14824 | 22207 | 0 / 0 |
| warehouse | random_400 | 316 de 400 | 328 de 330 | 6473 | 11105 | 0 / 0 |
| ring | stations | 10 de 12 | 8 de 8 | 14070 | 22274 | 0 / 0 |
| ring | random_400 | 276 de 400 | 320 de 321 | 6262 | 10758 | 0 / 1 |
