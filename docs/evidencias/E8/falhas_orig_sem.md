# Falhas do E8, Smac original + MPPI sem critico

Gerado por `experiments/scripts/gazebo_ref_falhas_i70.py` (criterios no cabecalho do script).
Execucoes: `experiments/results/E8/orig_sem`. Tempos em s de simulacao desde o envio do objetivo.
Lombada do corredor C: x 6.0-9.2, y 6.5-7.9; descida de 10 graus
ate x = 6.57, topo ate x = 8.06, rampa de 5 graus ate x = 9.2.

## Onde falhou

Instante: a primeira falha de progresso do controlador (`progresso`); sem ela, a primeira recusa do
planejador (`lethal`: partida em espaco letal; `sem_caminho`); `inicio`: nenhum evento, o envio do objetivo.

| Execucao | Fonte da pose | Evento | t (s) | x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Andou nos 10 s antes (m) | Inclinacao nos 10 s antes (graus) | Onde terminou |
|---|---|---|---|---|---|---|---|---|---|---|
| S4S2_1 | model_states | progresso | 92.2 | 6.53, 7.23 | 0.058 | -8.0 | rampa oeste (10 graus) | 0.24 | -7.5 a 21.8 | 6.31, 7.65 (rampa oeste (10 graus)) |
| S4S2_2 | model_states | progresso | 45.0 | 6.53, 7.29 | 0.059 | 1.2 | rampa oeste (10 graus) | 0.19 | -17.1 a 22.4 | 7.59, 7.41 (topo) |
| S4S2_3 | model_states | progresso | 45.0 | 6.86, 7.21 | 0.101 | -6.7 | topo | 0.49 | -17.9 a 22.1 | 6.17, 7.33 (rampa oeste (10 graus)) |

## Obstaculo fantasma e AMCL

| Execucao | Falhas de progresso | Recusas "partida letal" (estatico letal / livre) | Recusas "sem caminho" | Recuperacoes (spin/backup/wait) | Fantasmas no costmap local / global na falha (celulas, dist. min. m) | Erro AMCL na falha (m) | Erro AMCL max. (m) | AMCL > 0,5 m desde (s) |
|---|---|---|---|---|---|---|---|---|
| S4S2_1 | 2 | 12 (12 / 0) | 2 | 2/1/2 | 25 (0.91) / 10 (2.40; x 3.63-4.13 / y 6.98-7.23) | 0.52 | 1.31 | 90.0 |
| S4S2_2 | 1 | 9 (9 / 0) | 6 | 2/1/1 | 19 (1.33) / 17 (0.61; x 4.23-5.93 / y 6.98-7.43) | 0.63 | 1.48 | 44.0 |
| S4S2_3 | 2 | 2 (2 / 0) | 10 | 2/1/1 | 18 (1.28) / 0 (inf) | 0.12 | 1.51 | 66.3 |

## Celulas fantasmas no costmap global ao longo da execucao

Execucoes com costmap gravado; amostra a cada 3 s, so quando ha celulas letais onde o mapa estatico
tem custo 0. Faixa: extensao em x e y dessas celulas.

| Execucao | t (s) | Robo x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Celulas | Dist. min. ao robo (m) | Faixa |
|---|---|---|---|---|---|---|---|---|
| S4S2_1 | 27.2 | 8.32, 7.32 | 0.064 | -5.9 | rampa leste (5 graus) | 11 | 2.26 | x 10.58-10.63 / y 6.98-7.43 |
| S4S2_1 | 35.2 | 6.36, 7.33 | 0.033 | 19.9 | rampa oeste (10 graus) | 18 | 0.49 | x 5.83-5.88 / y 6.98-7.43 |
| S4S2_1 | 39.2 | 6.31, 7.30 | 0.026 | -1.3 | rampa oeste (10 graus) | 11 | 2.13 | x 4.13-4.18 / y 6.98-7.43 |
| S4S2_1 | 51.2 | 6.30, 7.12 | 0.026 | 20.4 | rampa oeste (10 graus) | 15 | 0.58 | x 5.68-5.73 / y 6.98-7.43 |
| S4S2_1 | 55.2 | 6.28, 7.12 | 0.024 | -3.0 | rampa oeste (10 graus) | 16 | 1.86 | x 3.83-4.43 / y 6.98-7.43 |
| S4S2_1 | 59.2 | 6.64, 7.02 | 0.077 | -10.7 | topo | 36 | 1.47 | x 3.78-5.18 / y 6.98-7.43 |
| S4S2_1 | 63.2 | 7.61, 7.04 | 0.109 | 3.5 | topo | 28 | 2.58 | x 3.78-5.03 / y 6.98-7.43 |
| S4S2_1 | 67.2 | 8.57, 7.07 | 0.042 | 14.6 | rampa leste (5 graus) | 38 | 0.80 | x 3.78-9.38 / y 6.98-7.43 |
| S4S2_1 | 71.1 | 8.80, 7.07 | 0.025 | -5.3 | rampa leste (5 graus) | 12 | 1.88 | x 10.68-11.13 / y 6.93-7.43 |
| S4S2_1 | 75.1 | 7.94, 7.18 | 0.097 | -6.7 | topo | 21 | 2.19 | x 10.13-11.13 / y 6.93-7.43 |
| S4S2_1 | 79.1 | 7.07, 7.19 | 0.109 | -0.8 | topo | 31 | 2.96 | x 10.03-11.13 / y 6.93-7.43 |
| S4S2_1 | 83.1 | 6.32, 7.18 | 0.028 | 21.0 | rampa oeste (10 graus) | 48 | 0.84 | x 5.43-11.13 / y 6.93-7.43 |
| S4S2_1 | 87.1 | 6.14, 7.16 | 0.013 | 8.4 | rampa oeste (10 graus) | 22 | 1.52 | x 3.58-4.63 / y 6.98-7.43 |
| S4S2_1 | 91.1 | 6.41, 7.19 | 0.038 | -2.2 | rampa oeste (10 graus) | 10 | 2.28 | x 3.63-4.13 / y 6.98-7.23 |
| S4S2_1 | 95.1 | 6.79, 7.41 | 0.095 | -5.5 | topo | 57 | 0.02 | x 4.13-7.48 / y 7.43-7.43 |
| S4S2_1 | 99.1 | 6.92, 7.42 | 0.105 | 2.6 | topo | 235 | 0.01 | x 4.13-9.03 / y 7.18-7.43 |
| S4S2_1 | 103.1 | 6.32, 7.54 | 0.027 | 18.5 | rampa oeste (10 graus) | 2 | 0.57 | x 6.13-6.43 / y 6.98-6.98 |
| S4S2_2 | 27.1 | 8.34, 7.35 | 0.062 | -6.1 | rampa leste (5 graus) | 10 | 2.29 | x 10.63-10.63 / y 6.98-7.43 |
| S4S2_2 | 35.1 | 6.39, 7.36 | 0.035 | 19.1 | rampa oeste (10 graus) | 16 | 0.41 | x 5.93-5.98 / y 6.98-7.43 |
| S4S2_2 | 39.1 | 6.31, 7.35 | 0.027 | -4.8 | rampa oeste (10 graus) | 19 | 1.18 | x 4.13-5.13 / y 6.98-7.43 |
| S4S2_2 | 43.1 | 6.56, 7.31 | 0.064 | -11.9 | rampa oeste (10 graus) | 17 | 0.64 | x 4.23-5.93 / y 6.98-7.43 |
| S4S2_2 | 47.1 | 6.65, 7.22 | 0.079 | -10.8 | topo | 132 | 0.11 | x 5.53-9.23 / y 6.98-7.43 |
| S4S2_2 | 51.1 | 7.22, 7.56 | 0.109 | -0.8 | topo | 91 | 0.48 | x 6.38-9.58 / y 6.98-7.33 |
| S4S2_3 | 27.6 | 8.20, 7.33 | 0.074 | -4.7 | rampa leste (5 graus) | 9 | 2.57 | x 10.78-10.78 / y 7.03-7.43 |
| S4S2_3 | 35.5 | 6.33, 7.35 | 0.030 | 21.8 | rampa oeste (10 graus) | 19 | 0.46 | x 5.83-5.88 / y 6.98-7.43 |
| S4S2_3 | 39.5 | 6.29, 7.35 | 0.024 | -2.1 | rampa oeste (10 graus) | 17 | 1.99 | x 3.93-4.33 / y 6.98-7.43 |
| S4S2_3 | 45.5 | 6.89, 7.23 | 0.103 | -4.7 | topo | 1 | 0.26 | x 6.83-6.83 / y 6.98-6.98 |
| S4S2_3 | 55.5 | 6.26, 7.34 | 0.020 | 6.4 | rampa oeste (10 graus) | 13 | 1.14 | x 5.08-5.13 / y 6.98-7.43 |
| S4S2_3 | 59.5 | 6.20, 7.37 | 0.017 | 15.9 | rampa oeste (10 graus) | 50 | 0.53 | x 5.03-5.68 / y 6.98-7.43 |
| S4S2_3 | 67.5 | 6.24, 7.39 | 0.020 | 2.1 | rampa oeste (10 graus) | 73 | 0.04 | x 4.08-8.78 / y 7.38-7.43 |
| S4S2_3 | 71.5 | 5.91, 7.50 | 0.009 | -1.2 | fora | 250 | 0.08 | x 3.93-8.78 / y 6.98-7.43 |
