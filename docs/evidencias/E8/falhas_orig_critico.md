# Falhas do E8, Smac original + MPPI com critico

Gerado por `experiments/scripts/gazebo_ref_falhas_i70.py` (criterios no cabecalho do script).
Execucoes: `experiments/results/E8/orig_critico`. Tempos em s de simulacao desde o envio do objetivo.
Lombada do corredor C: x 6.0-9.2, y 6.5-7.9; descida de 10 graus
ate x = 6.57, topo ate x = 8.06, rampa de 5 graus ate x = 9.2.

## Onde falhou

Instante: a primeira falha de progresso do controlador (`progresso`); sem ela, a primeira recusa do
planejador (`lethal`: partida em espaco letal; `sem_caminho`); `inicio`: nenhum evento, o envio do objetivo.

| Execucao | Fonte da pose | Evento | t (s) | x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Andou nos 10 s antes (m) | Inclinacao nos 10 s antes (graus) | Onde terminou |
|---|---|---|---|---|---|---|---|---|---|---|
| S4S2_1 | model_states | progresso | 45.0 | 6.14, 7.23 | 0.013 | 3.0 | rampa oeste (10 graus) | 0.39 | -2.4 a 22.4 | 6.72, 6.93 (topo) |
| S2S4_1 | model_states | progresso | 53.3 | 7.59, 7.37 | 0.108 | -0.8 | topo | 0.50 | -5.8 a 7.2 | 6.07, 7.67 (fora) |

## Obstaculo fantasma e AMCL

| Execucao | Falhas de progresso | Recusas "partida letal" (estatico letal / livre) | Recusas "sem caminho" | Recuperacoes (spin/backup/wait) | Fantasmas no costmap local / global na falha (celulas, dist. min. m) | Erro AMCL na falha (m) | Erro AMCL max. (m) | AMCL > 0,5 m desde (s) |
|---|---|---|---|---|---|---|---|---|
| S4S2_1 | 1 | 7 (6 / 1) | 8 | 2/1/1 | 10 (0.77) / 17 (1.28; x 3.98-4.88 / y 6.98-7.43) | 0.71 | 1.51 | 41.6 |
| S2S4_1 | 3 | 12 (12 / 0) | 3 | 2/1/2 | 0 (inf) / 14 (3.23; x 10.83-10.88 / y 6.98-7.43) | 0.35 | 1.83 | 67.4 |

## Celulas fantasmas no costmap global ao longo da execucao

Execucoes com costmap gravado; amostra a cada 3 s, so quando ha celulas letais onde o mapa estatico
tem custo 0. Faixa: extensao em x e y dessas celulas.

| Execucao | t (s) | Robo x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Celulas | Dist. min. ao robo (m) | Faixa |
|---|---|---|---|---|---|---|---|---|
| S4S2_1 | 26.1 | 8.59, 7.25 | 0.040 | -6.4 | rampa leste (5 graus) | 12 | 1.93 | x 10.53-10.58 / y 6.98-7.43 |
| S4S2_1 | 36.1 | 6.31, 7.28 | 0.027 | 20.1 | rampa oeste (10 graus) | 15 | 0.34 | x 5.93-5.98 / y 6.98-7.43 |
| S4S2_1 | 40.1 | 6.19, 7.33 | 0.015 | 6.2 | rampa oeste (10 graus) | 11 | 1.96 | x 4.08-4.23 / y 6.98-7.43 |
| S4S2_1 | 44.1 | 6.00, 7.34 | 0.009 | 1.5 | fora | 17 | 1.17 | x 3.98-4.88 / y 6.98-7.43 |
| S4S2_1 | 48.0 | 6.47, 7.27 | 0.048 | -7.2 | rampa oeste (10 graus) | 85 | 0.04 | x 5.28-9.08 / y 6.98-7.43 |
| S4S2_1 | 52.0 | 6.76, 7.23 | 0.093 | -7.3 | topo | 105 | 0.11 | x 4.63-9.43 / y 6.98-7.13 |
| S4S2_1 | 56.0 | 6.76, 7.24 | 0.092 | -2.6 | topo | 126 | 0.22 | x 4.73-9.28 / y 6.98-7.03 |
| S4S2_1 | 60.0 | 6.76, 7.20 | 0.090 | 0.0 | topo | 48 | 0.22 | x 4.63-8.03 / y 6.98-6.98 |
| S4S2_1 | 64.0 | 6.73, 7.00 | 0.087 | 2.2 | topo | 59 | 0.03 | x 4.63-8.03 / y 6.98-6.98 |
| S4S2_1 | 68.0 | 6.71, 6.94 | 0.086 | 1.6 | topo | 20 | 0.39 | x 5.28-6.33 / y 6.98-6.98 |
| S2S4_1 | 34.6 | 6.45, 7.33 | 0.045 | -9.6 | rampa oeste (10 graus) | 25 | 1.38 | x 4.13-5.08 / y 6.98-7.43 |
| S2S4_1 | 38.6 | 7.14, 7.33 | 0.109 | 0.1 | topo | 35 | 2.01 | x 4.13-5.13 / y 6.98-7.43 |
| S2S4_1 | 42.6 | 7.94, 7.32 | 0.096 | 4.0 | topo | 35 | 2.81 | x 4.13-5.13 / y 6.98-7.43 |
| S2S4_1 | 46.6 | 8.48, 7.34 | 0.050 | 5.4 | rampa leste (5 graus) | 11 | 2.05 | x 10.53-10.58 / y 6.98-7.43 |
| S2S4_1 | 50.6 | 8.30, 7.43 | 0.066 | -5.7 | rampa leste (5 graus) | 25 | 2.18 | x 10.48-10.88 / y 6.98-7.43 |
| S2S4_1 | 54.6 | 7.27, 7.36 | 0.108 | 1.9 | topo | 14 | 3.56 | x 10.83-10.88 / y 6.98-7.43 |
| S2S4_1 | 58.6 | 6.36, 7.37 | 0.033 | 20.9 | rampa oeste (10 graus) | 25 | 0.89 | x 5.48-10.88 / y 6.98-7.43 |
| S2S4_1 | 62.6 | 6.28, 7.36 | 0.023 | -2.9 | rampa oeste (10 graus) | 10 | 2.25 | x 4.03-4.03 / y 6.98-7.43 |
| S2S4_1 | 68.6 | 6.80, 7.35 | 0.096 | -7.0 | topo | 12 | 2.33 | x 4.43-4.48 / y 6.98-7.43 |
| S2S4_1 | 72.6 | 7.46, 7.34 | 0.108 | 2.0 | topo | 11 | 2.99 | x 4.43-4.48 / y 6.98-7.38 |
| S2S4_1 | 76.6 | 8.19, 7.33 | 0.075 | 8.3 | rampa leste (5 graus) | 11 | 3.72 | x 4.43-4.48 / y 6.98-7.38 |
| S2S4_1 | 80.6 | 8.86, 7.32 | 0.019 | 6.4 | rampa leste (5 graus) | 23 | 1.09 | x 9.93-10.08 / y 6.98-7.43 |
| S2S4_1 | 84.6 | 8.89, 7.35 | 0.020 | -4.5 | rampa leste (5 graus) | 132 | 0.03 | x 5.83-10.53 / y 7.38-7.43 |
| S2S4_1 | 88.6 | 8.92, 7.37 | 0.017 | 10.2 | rampa leste (5 graus) | 249 | 0.01 | x 5.73-10.53 / y 6.98-7.43 |
| S2S4_1 | 92.6 | 8.50, 7.50 | 0.048 | -0.0 | rampa leste (5 graus) | 423 | 0.08 | x 5.58-10.53 / y 6.98-7.43 |
| S2S4_1 | 96.5 | 7.58, 7.61 | 0.109 | -1.5 | topo | 507 | 0.19 | x 4.33-10.53 / y 6.98-7.43 |
| S2S4_1 | 100.5 | 6.61, 7.64 | 0.071 | 10.4 | topo | 508 | 0.27 | x 3.93-10.53 / y 6.98-7.43 |
