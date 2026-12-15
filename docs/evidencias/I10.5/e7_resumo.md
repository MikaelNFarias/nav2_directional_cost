# E7 ampliado: corredor C com a lombada (I10.5)

Gerado por `experiments/scripts/e7_i105.py` a partir de `experiments/results/E7`. Armazem padrao,
lambda = 2, plano suavizado. Pares: 50 aleatorios com inicio e objetivo em celulas livres (custo 0)
do corredor C (semente 20261218, >= 1 m) e os 50 inversos. Corredor C: mao unica -x; lombada em
x 6,0-9,2 (10 graus a oeste, 5 a leste). Rota: "lombada" = passa por celula inclinada da lombada;
"outro corredor" = sai do corredor C. Comprimento, custo e contramao: mediana | soma de contramao.
Custo e contramao medidos no campo completo para os tres metodos. q maximo: mediana (maximo).
Inclinacao maxima: maior valor entre os planos.

## Os 100 pares do corredor C

| Metodo | Sentido | Planos | Pela lombada | Por outro corredor | No C, sem a lombada | Comprimento (m) | Custo | Contramao (m): mediana \| soma | Planos com contramao | q maximo | Inclinacao maxima (graus) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| original | a favor (-x) | 50 | 48 | 0 | 2 | 3.20 | 3.35 | 0.00 \| 0.00 | 0 | 0.637 (0.637) | 10.0 |
| original | contra (+x) | 50 | 48 | 0 | 2 | 3.20 | 9.70 | 3.20 \| 178.75 | 50 | 0.637 (0.637) | 10.0 |
| congelado | a favor (-x) | 50 | 48 | 0 | 2 | 3.20 | 3.33 | 0.00 \| 0.00 | 0 | 0.637 (0.637) | 10.0 |
| congelado | contra (+x) | 50 | 48 | 0 | 2 | 3.20 | 9.70 | 3.20 \| 179.18 | 50 | 0.637 (0.637) | 10.0 |
| completo | a favor (-x) | 50 | 48 | 0 | 2 | 3.20 | 3.34 | 0.00 \| 0.00 | 0 | 0.637 (0.637) | 10.0 |
| completo | contra (+x) | 50 | 42 | 6 | 2 | 3.20 | 9.70 | 2.66 \| 137.20 | 44 | 0.637 (0.637) | 10.0 |

## So os pares com a lombada entre o inicio e o objetivo

| Metodo | Sentido | Planos | Pela lombada | Por outro corredor | No C, sem a lombada | Comprimento (m) | Custo | Contramao (m): mediana \| soma | Planos com contramao | q maximo | Inclinacao maxima (graus) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| original | a favor (-x) | 15 | 15 | 0 | 0 | 5.85 | 6.03 | 0.00 \| 0.00 | 0 | 0.637 (0.637) | 10.0 |
| original | contra (+x) | 15 | 15 | 0 | 0 | 5.85 | 17.46 | 5.85 \| 85.67 | 15 | 0.637 (0.637) | 10.0 |
| congelado | a favor (-x) | 15 | 15 | 0 | 0 | 5.85 | 6.03 | 0.00 \| 0.00 | 0 | 0.637 (0.637) | 10.0 |
| congelado | contra (+x) | 15 | 15 | 0 | 0 | 5.85 | 17.47 | 5.85 \| 85.69 | 15 | 0.637 (0.637) | 10.0 |
| completo | a favor (-x) | 15 | 15 | 0 | 0 | 5.85 | 6.03 | 0.00 \| 0.00 | 0 | 0.637 (0.637) | 10.0 |
| completo | contra (+x) | 15 | 9 | 6 | 0 | 5.85 | 16.04 | 4.06 \| 44.07 | 9 | 0.637 (0.637) | 10.0 |

## Pares que passam pela lombada

Pares nao ordenados (ida Cnnn e volta Cnnni): quantos tem a ida, a volta, as duas ou nenhuma pela lombada.

| Metodo | Pares | Ida e volta pela lombada | So a favor (-x) | So contra (+x) | Nenhuma |
|---|---|---|---|---|---|
| original | 50 | 48 | 0 | 0 | 2 |
| congelado | 50 | 48 | 0 | 0 | 2 |
| completo | 50 | 42 | 6 | 0 | 2 |

## S2 <-> S4

| Par | Metodo | Sentido | Rota | Comprimento (m) | Custo | Contramao (m) | q maximo | Inclinacao maxima (graus) |
|---|---|---|---|---|---|---|---|---|
| S2S4 | original | contra (+x) | lombada | 13.00 | 28.32 | 7.70 | 0.637 | 10.0 |
| S2S4 | congelado | contra (+x) | outro corredor | 16.41 | 17.17 | 0.00 | 0.500 | 0.0 |
| S2S4 | completo | contra (+x) | outro corredor | 16.36 | 17.12 | 0.00 | 0.495 | 0.0 |
| S4S2 | original | a favor (-x) | lombada | 13.00 | 13.18 | 0.00 | 0.637 | 10.0 |
| S4S2 | congelado | a favor (-x) | lombada | 13.00 | 13.18 | 0.00 | 0.637 | 10.0 |
| S4S2 | completo | a favor (-x) | lombada | 13.00 | 13.18 | 0.00 | 0.637 | 10.0 |
