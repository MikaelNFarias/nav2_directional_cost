# Falhas do E8, Smac com campo + MPPI com critico

Gerado por `experiments/scripts/gazebo_ref_falhas_i70.py` (criterios no cabecalho do script).
Execucoes: `experiments/results/E8/campo_critico`. Tempos em s de simulacao desde o envio do objetivo.
Lombada do corredor C: x 6.0-9.2, y 6.5-7.9; descida de 10 graus
ate x = 6.57, topo ate x = 8.06, rampa de 5 graus ate x = 9.2.

## Onde falhou

Instante: a primeira falha de progresso do controlador (`progresso`); sem ela, a primeira recusa do
planejador (`lethal`: partida em espaco letal; `sem_caminho`); `inicio`: nenhum evento, o envio do objetivo.

| Execucao | Fonte da pose | Evento | t (s) | x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Andou nos 10 s antes (m) | Inclinacao nos 10 s antes (graus) | Onde terminou |
|---|---|---|---|---|---|---|---|---|---|---|
| S4S2_2 | model_states | progresso | 45.1 | 6.35, 7.28 | 0.031 | -5.0 | rampa oeste (10 graus) | 0.10 | -8.9 a 22.7 | 6.18, 7.01 (rampa oeste (10 graus)) |
| S4S2_3 | model_states | progresso | 45.1 | 6.62, 7.11 | 0.075 | -12.8 | topo | 0.31 | -12.8 a 22.1 | 7.13, 7.26 (topo) |
| S4S2_4 | model_states | progresso | 45.0 | 6.81, 7.33 | 0.097 | -2.4 | topo | 0.41 | -15.2 a 22.0 | 6.57, 7.66 (topo) |

## Obstaculo fantasma e AMCL

| Execucao | Falhas de progresso | Recusas "partida letal" (estatico letal / livre) | Recusas "sem caminho" | Recuperacoes (spin/backup/wait) | Fantasmas no costmap local / global na falha (celulas, dist. min. m) | Erro AMCL na falha (m) | Erro AMCL max. (m) | AMCL > 0,5 m desde (s) |
|---|---|---|---|---|---|---|---|---|
| S4S2_2 | 1 | 5 (4 / 1) | 10 | 2/1/1 | 14 (0.99) / 11 (2.03; x 4.23-4.33 / y 6.98-7.43) | 0.12 | 1.47 | 64.6 |
| S4S2_3 | 4 | 10 (10 / 0) | 1 | 2/1/1 | 14 (1.10) / 38 (1.65; x 3.98-4.98 / y 6.98-7.43) | 0.06 | 0.98 | 104.0 |
| S4S2_4 | 2 | 4 (4 / 0) | 10 | 2/1/2 | 15 (1.28) / 13 (1.88; x 4.48-4.93 / y 6.98-7.43) | 0.29 | 1.52 | 52.6 |

## Celulas fantasmas no costmap global ao longo da execucao

Execucoes com costmap gravado; amostra a cada 3 s, so quando ha celulas letais onde o mapa estatico
tem custo 0. Faixa: extensao em x e y dessas celulas.

| Execucao | t (s) | Robo x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Celulas | Dist. min. ao robo (m) | Faixa |
|---|---|---|---|---|---|---|---|---|
| S4S2_2 | 27.1 | 8.34, 7.29 | 0.062 | -6.2 | rampa leste (5 graus) | 20 | 1.98 | x 10.33-10.43 / y 6.98-7.43 |
| S4S2_2 | 35.1 | 6.38, 7.33 | 0.035 | 19.6 | rampa oeste (10 graus) | 20 | 0.66 | x 5.68-5.73 / y 6.98-7.43 |
| S4S2_2 | 39.1 | 6.30, 7.33 | 0.026 | -1.2 | rampa oeste (10 graus) | 19 | 1.68 | x 3.88-4.63 / y 6.98-7.43 |
| S4S2_2 | 43.1 | 6.28, 7.33 | 0.024 | -4.8 | rampa oeste (10 graus) | 37 | 1.40 | x 3.78-4.88 / y 6.98-7.43 |
| S4S2_2 | 47.1 | 6.42, 7.21 | 0.040 | -2.5 | rampa oeste (10 graus) | 23 | 2.00 | x 4.23-4.43 / y 6.98-7.43 |
| S4S2_2 | 51.0 | 6.91, 7.15 | 0.104 | -0.6 | topo | 46 | 1.44 | x 4.23-5.48 / y 6.98-7.43 |
| S4S2_2 | 55.0 | 7.21, 7.18 | 0.109 | 0.3 | topo | 46 | 1.73 | x 4.23-5.48 / y 6.98-7.43 |
| S4S2_2 | 59.0 | 6.44, 7.38 | 0.043 | 14.7 | rampa oeste (10 graus) | 46 | 0.96 | x 4.23-5.48 / y 6.98-7.43 |
| S4S2_2 | 63.0 | 6.23, 7.40 | 0.021 | -1.3 | rampa oeste (10 graus) | 7 | 2.45 | x 3.73-3.78 / y 6.98-7.43 |
| S4S2_2 | 67.0 | 6.11, 7.41 | 0.018 | -7.4 | rampa oeste (10 graus) | 103 | 0.02 | x 3.28-6.83 / y 7.13-7.43 |
| S4S2_2 | 71.0 | 6.12, 7.32 | 0.014 | -5.1 | rampa oeste (10 graus) | 58 | 0.30 | x 5.53-8.13 / y 6.98-7.03 |
| S4S2_3 | 27.6 | 8.22, 7.29 | 0.072 | -5.1 | rampa leste (5 graus) | 10 | 2.45 | x 10.68-10.73 / y 6.98-7.43 |
| S4S2_3 | 35.6 | 6.33, 7.30 | 0.030 | 22.0 | rampa oeste (10 graus) | 10 | 0.55 | x 5.78-5.78 / y 6.98-7.43 |
| S4S2_3 | 39.6 | 6.28, 7.29 | 0.023 | -1.2 | rampa oeste (10 graus) | 21 | 1.87 | x 3.98-4.43 / y 6.98-7.43 |
| S4S2_3 | 43.6 | 6.39, 7.16 | 0.037 | -6.7 | rampa oeste (10 graus) | 38 | 1.42 | x 3.98-4.98 / y 6.98-7.43 |
| S4S2_3 | 47.6 | 6.96, 7.10 | 0.107 | -3.2 | topo | 29 | 2.13 | x 3.98-4.83 / y 6.98-7.43 |
| S4S2_3 | 51.6 | 7.74, 7.12 | 0.107 | -1.7 | topo | 29 | 2.92 | x 3.98-4.83 / y 6.98-7.43 |
| S4S2_3 | 55.6 | 8.53, 7.15 | 0.045 | 7.8 | rampa leste (5 graus) | 10 | 1.54 | x 10.08-10.08 / y 6.98-7.43 |
| S4S2_3 | 59.6 | 8.53, 7.21 | 0.046 | -5.3 | rampa leste (5 graus) | 20 | 2.25 | x 10.78-10.93 / y 6.98-7.43 |
| S4S2_3 | 63.6 | 7.69, 7.27 | 0.107 | -3.0 | topo | 2 | 3.14 | x 10.83-10.93 / y 7.28-7.28 |
| S4S2_3 | 67.6 | 6.77, 7.33 | 0.093 | 5.0 | topo | 2 | 4.06 | x 10.83-10.93 / y 7.28-7.28 |
| S4S2_3 | 71.6 | 6.33, 7.32 | 0.029 | 3.6 | rampa oeste (10 graus) | 14 | 1.45 | x 4.83-10.93 / y 6.98-7.43 |
| S4S2_3 | 75.6 | 6.32, 7.28 | 0.029 | -7.7 | rampa oeste (10 graus) | 33 | 1.21 | x 3.93-10.93 / y 6.98-7.43 |
| S4S2_3 | 79.6 | 6.74, 7.21 | 0.090 | -7.5 | topo | 12 | 1.57 | x 5.13-5.18 / y 6.98-7.43 |
| S4S2_3 | 83.6 | 6.96, 7.24 | 0.105 | 1.3 | topo | 5 | 1.79 | x 5.13-5.18 / y 7.28-7.43 |
| S4S2_3 | 87.5 | 6.32, 7.37 | 0.028 | 20.5 | rampa oeste (10 graus) | 5 | 1.15 | x 5.13-5.18 / y 7.28-7.43 |
| S4S2_3 | 91.5 | 6.23, 7.33 | 0.021 | 8.6 | rampa oeste (10 graus) | 20 | 1.10 | x 4.88-5.18 / y 6.98-7.43 |
| S4S2_3 | 95.5 | 6.25, 7.29 | 0.024 | -9.7 | rampa oeste (10 graus) | 35 | 0.98 | x 4.73-5.28 / y 6.98-7.43 |
| S4S2_3 | 99.5 | 6.36, 7.28 | 0.034 | -9.5 | rampa oeste (10 graus) | 31 | 1.06 | x 3.88-5.33 / y 6.98-7.43 |
| S4S2_3 | 103.5 | 6.38, 7.28 | 0.037 | -6.3 | rampa oeste (10 graus) | 53 | 1.28 | x 3.88-5.13 / y 6.98-7.43 |
| S4S2_3 | 107.5 | 6.77, 7.39 | 0.093 | -5.8 | topo | 196 | 0.07 | x 3.88-9.28 / y 6.98-7.43 |
| S4S2_3 | 111.5 | 7.43, 7.18 | 0.108 | 1.3 | topo | 142 | 0.06 | x 5.13-9.88 / y 7.08-7.13 |
| S4S2_3 | 115.5 | 7.43, 7.18 | 0.109 | -1.3 | topo | 145 | 0.06 | x 5.18-9.93 / y 7.03-7.13 |
| S4S2_3 | 119.5 | 7.29, 7.22 | 0.108 | 0.8 | topo | 80 | 0.11 | x 5.03-9.88 / y 7.08-7.13 |
| S4S2_3 | 123.5 | 7.13, 7.26 | 0.109 | 0.2 | topo | 81 | 0.14 | x 4.88-9.68 / y 7.08-7.13 |
| S4S2_3 | 127.5 | 7.13, 7.26 | 0.109 | -0.1 | topo | 64 | 0.24 | x 4.78-8.03 / y 6.98-7.08 |
| S4S2_4 | 26.6 | 8.47, 7.36 | 0.051 | -6.8 | rampa leste (5 graus) | 12 | 1.91 | x 10.38-10.43 / y 6.98-7.43 |
| S4S2_4 | 36.6 | 6.32, 7.35 | 0.028 | 15.7 | rampa oeste (10 graus) | 15 | 0.60 | x 5.68-5.73 / y 6.98-7.43 |
| S4S2_4 | 40.6 | 6.47, 7.26 | 0.048 | -4.4 | rampa oeste (10 graus) | 1 | 2.00 | x 4.48-4.48 / y 7.13-7.13 |
| S4S2_4 | 44.6 | 6.73, 7.32 | 0.089 | -5.8 | topo | 13 | 1.81 | x 4.48-4.93 / y 6.98-7.43 |
| S4S2_4 | 48.6 | 7.35, 7.34 | 0.109 | 3.2 | topo | 12 | 2.42 | x 4.48-4.93 / y 6.98-7.38 |
| S4S2_4 | 52.6 | 7.29, 7.28 | 0.109 | 0.9 | topo | 42 | 0.14 | x 4.48-7.68 / y 6.98-7.43 |
| S4S2_4 | 58.6 | 6.98, 7.42 | 0.107 | 0.4 | topo | 78 | 0.30 | x 4.68-9.28 / y 7.03-7.13 |
