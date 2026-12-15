# E5: heuristica com e sem a escala C_min (I10.3)

Gerado por `experiments/scripts/summary_e4_e5_i103.py` a partir de `experiments/results/E5/metrics.csv`.
Completo com lambda = 2. "com": heuristica x C_min (padrao, admissivel); "sem": so a distancia
(directional_cost.scale_heuristic = false). Nos e tempo: soma | mediana. Piora: (custo sem - custo com) /
custo com, custo direcional do caminho bruto (o que a busca minimiza) e do suavizado; pares pior / igual /
melhor a 1e-09 relativo. Aprox. com / sem: planos que pararam a ate 0,125 m do objetivo pela regra
de aproximacao do Smac (P26); "melhor" sem a escala so acontece nesses planos, que nao chegam ao
objetivo e por isso custam menos.

| Campo | Pares | Nos com | Nos sem | Tempo com (ms) | Tempo sem (ms) | Aprox. com / sem | Caminho | Piora media | Piora maxima | Pior / igual / melhor |
|---|---|---|---|---|---|---|---|---|---|---|
| Armazem | stations (12) | 169443 \| 14824 | 85931 \| 6268 | 78.4 \| 6.68 | 45.3 \| 3.46 | 0 / 0 | bruto | 0.000 % | 0.000 % | 0 / 12 / 0 |
| | | | | | | | suavizado | -0.016 % | 0.549 % | 6 / 2 / 4 |
| Armazem | random_400 (400) | 3388866 \| 6473 | 1970400 \| 3336 | 1603.0 \| 3.08 | 1035.9 \| 1.91 | 0 / 1 | bruto | 0.010 % | 1.246 % | 10 / 389 / 1 |
| | | | | | | | suavizado | -0.087 % | 2.274 % | 75 / 180 / 145 |
| Anel | stations (12) | 167542 \| 14070 | 106286 \| 7952 | 76.4 \| 6.17 | 53.7 \| 3.92 | 0 / 0 | bruto | 0.018 % | 0.218 % | 1 / 11 / 0 |
| | | | | | | | suavizado | -0.269 % | 0.392 % | 2 / 3 / 7 |
| Anel | random_400 (400) | 3481840 \| 6262 | 2221647 \| 3695 | 1604.4 \| 3.09 | 1100.0 \| 1.99 | 0 / 1 | bruto | -0.000 % | 0.168 % | 11 / 388 / 1 |
| | | | | | | | suavizado | -0.156 % | 1.047 % | 75 / 147 / 178 |
