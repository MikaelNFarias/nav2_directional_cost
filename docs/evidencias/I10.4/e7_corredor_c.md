# E7: corredor C com a lombada (I10.4)

Gerado por `experiments/scripts/e6_e7_i104.py`. Armazem padrao, completo (lambda = 2) do E6, plano
suavizado. Corredor C: x 3-11, y 6,5-7,9, mao unica -x; lombada em x 6,0-9,2 (10 graus a oeste, 5 a
leste). Rota: "lombada" = passa por celulas inclinadas da lombada; "desvio" = sai do corredor C. q maximo:
maior q (c0 = 1) das celulas de destino do caminho. "Lombada no meio": inicio e objetivo em lados
opostos da lombada.

## Pares S2 <-> S4

| Par | Sentido | Rota | Comprimento (m) | Custo | Contramao (m) | q maximo | Inclinacao maxima (graus) |
|---|---|---|---|---|---|---|---|
| S2S4 | +x (contra) | desvio (sai do C) | 16.36 | 17.12 | 0.00 | 0.495 | 0.0 |
| S4S2 | -x (a favor) | lombada | 13.00 | 13.18 | 0.00 | 0.637 | 10.0 |

## Aleatorios com inicio e objetivo no corredor C, lombada no meio

| Par | Sentido | Rota | Comprimento (m) | Custo | Contramao (m) | q maximo | Inclinacao maxima (graus) |
|---|---|---|---|---|---|---|---|

## Resumo dos aleatorios no corredor C

| Lombada no meio | Sentido | Planos | Pela lombada | Desvio | No C sem a lombada | Contramao (soma, m) | q maximo (mediana) |
|---|---|---|---|---|---|---|---|
| nao | -x (a favor) | 1 | 1 | 0 | 0 | 0.00 | 0.636 |
| nao | +x (contra) | 1 | 1 | 0 | 0 | 2.33 | 0.636 |
