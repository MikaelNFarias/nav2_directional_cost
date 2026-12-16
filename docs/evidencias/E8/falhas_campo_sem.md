# Falhas do E8, Smac com campo + MPPI sem critico

Gerado por `experiments/scripts/gazebo_ref_falhas_i70.py` (criterios no cabecalho do script).
Execucoes: `experiments/results/E8/campo_sem`. Tempos em s de simulacao desde o envio do objetivo.
Lombada do corredor C: x 6.0-9.2, y 6.5-7.9; descida de 10 graus
ate x = 6.57, topo ate x = 8.06, rampa de 5 graus ate x = 9.2.

## Onde falhou

Instante: a primeira falha de progresso do controlador (`progresso`); sem ela, a primeira recusa do
planejador (`lethal`: partida em espaco letal; `sem_caminho`); `inicio`: nenhum evento, o envio do objetivo.

| Execucao | Fonte da pose | Evento | t (s) | x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Andou nos 10 s antes (m) | Inclinacao nos 10 s antes (graus) | Onde terminou |
|---|---|---|---|---|---|---|---|---|---|---|
| S4S2_1 | model_states | progresso | 62.8 | 6.76, 7.54 | 0.093 | -9.1 | topo | 0.38 | -11.9 a 22.2 | 6.85, 7.26 (topo) |
| S4S2_2 | model_states | progresso | 45.0 | 6.67, 7.16 | 0.080 | -3.6 | topo | 0.29 | -15.1 a 21.9 | 6.49, 7.50 (rampa oeste (10 graus)) |
| S4S2_3 | model_states | progresso | 44.9 | 6.85, 7.13 | 0.102 | -8.2 | topo | 0.46 | -12.3 a 22.8 | 6.40, 6.98 (rampa oeste (10 graus)) |
| S4S2_4 | model_states | progresso | 45.1 | 6.22, 7.37 | 0.018 | 2.3 | rampa oeste (10 graus) | 0.18 | -6.1 a 22.4 | 3.55, 7.65 (fora) |

## Obstaculo fantasma e AMCL

| Execucao | Falhas de progresso | Recusas "partida letal" (estatico letal / livre) | Recusas "sem caminho" | Recuperacoes (spin/backup/wait) | Fantasmas no costmap local / global na falha (celulas, dist. min. m) | Erro AMCL na falha (m) | Erro AMCL max. (m) | AMCL > 0,5 m desde (s) |
|---|---|---|---|---|---|---|---|---|
| S4S2_1 | 1 | 2 (2 / 0) | 11 | 2/1/1 | 49 (1.29) / 388 (0.11; x 3.83-11.23 / y 6.98-7.43) | 0.86 | 1.50 | 49.4 |
| S4S2_2 | 1 | 13 (13 / 0) | 1 | 2/1/1 | 0 (inf) / 0 (inf) | 0.16 | 1.57 | 54.2 |
| S4S2_3 | 3 | 3 (2 / 1) | 10 | 2/1/1 | 24 (1.33) / 11 (1.83; x 4.98-5.03 / y 6.98-7.43) | 0.15 | 1.53 | 64.8 |
| S4S2_4 | 1 | 12 (11 / 1) | 4 | 2/1/2 | 0 (inf) / 80 (0.01; x 3.98-8.73 / y 6.98-7.43) | 0.65 | 1.51 | 44.0 |

## Celulas fantasmas no costmap global ao longo da execucao

Execucoes com costmap gravado; amostra a cada 3 s, so quando ha celulas letais onde o mapa estatico
tem custo 0. Faixa: extensao em x e y dessas celulas.

| Execucao | t (s) | Robo x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Celulas | Dist. min. ao robo (m) | Faixa |
|---|---|---|---|---|---|---|---|---|
| S4S2_1 | 25.6 | 8.72, 7.28 | 0.029 | -5.2 | rampa leste (5 graus) | 10 | 2.46 | x 11.18-11.23 / y 6.98-7.43 |
| S4S2_1 | 29.6 | 7.71, 7.30 | 0.107 | -3.0 | topo | 10 | 3.47 | x 11.18-11.23 / y 6.98-7.43 |
| S4S2_1 | 33.6 | 6.75, 7.26 | 0.090 | 5.5 | topo | 10 | 4.43 | x 11.18-11.23 / y 6.98-7.43 |
| S4S2_1 | 37.5 | 6.31, 7.27 | 0.027 | 3.4 | rampa oeste (10 graus) | 23 | 1.69 | x 4.53-11.23 / y 6.98-7.43 |
| S4S2_1 | 41.5 | 6.51, 7.14 | 0.057 | -11.9 | rampa oeste (10 graus) | 42 | 0.95 | x 3.83-11.23 / y 6.98-7.43 |
| S4S2_1 | 45.5 | 7.13, 7.27 | 0.108 | 0.4 | topo | 15 | 3.00 | x 3.83-11.23 / y 6.98-7.43 |
| S4S2_1 | 49.5 | 7.04, 7.20 | 0.109 | 0.0 | topo | 15 | 2.91 | x 3.83-11.23 / y 6.98-7.43 |
| S4S2_1 | 53.5 | 6.35, 7.38 | 0.032 | 22.1 | rampa oeste (10 graus) | 144 | 0.02 | x 3.83-11.23 / y 6.98-7.43 |
| S4S2_1 | 57.5 | 6.30, 7.39 | 0.026 | 4.5 | rampa oeste (10 graus) | 214 | 0.03 | x 3.83-11.23 / y 6.98-7.43 |
| S4S2_1 | 61.5 | 6.52, 7.48 | 0.056 | -9.7 | rampa oeste (10 graus) | 388 | 0.06 | x 3.83-11.23 / y 6.98-7.43 |
| S4S2_2 | 26.1 | 8.60, 7.26 | 0.040 | -6.4 | rampa leste (5 graus) | 10 | 1.83 | x 10.43-10.43 / y 6.98-7.43 |
| S4S2_2 | 36.1 | 6.30, 7.28 | 0.026 | 20.5 | rampa oeste (10 graus) | 23 | 0.50 | x 5.73-5.83 / y 6.98-7.43 |
| S4S2_2 | 40.1 | 6.36, 7.22 | 0.032 | 0.1 | rampa oeste (10 graus) | 10 | 1.99 | x 4.38-4.38 / y 6.98-7.43 |
| S4S2_2 | 46.1 | 6.64, 7.16 | 0.078 | -9.5 | topo | 15 | 1.34 | x 5.18-5.33 / y 6.98-7.43 |
| S4S2_2 | 50.1 | 6.74, 7.06 | 0.091 | -9.1 | topo | 15 | 2.26 | x 4.28-4.48 / y 6.98-7.43 |
| S4S2_2 | 54.1 | 7.17, 7.02 | 0.109 | 4.6 | topo | 17 | 2.19 | x 4.33-4.98 / y 6.98-7.33 |
| S4S2_2 | 58.0 | 6.71, 7.22 | 0.086 | 8.5 | topo | 93 | 0.01 | x 5.13-8.83 / y 7.23-7.28 |
| S4S2_2 | 62.0 | 6.71, 7.23 | 0.086 | 6.6 | topo | 154 | 0.01 | x 4.93-8.88 / y 6.98-7.28 |
| S4S2_2 | 66.0 | 6.69, 7.23 | 0.083 | 10.8 | topo | 166 | 0.02 | x 4.18-8.78 / y 6.98-7.28 |
| S4S2_2 | 70.0 | 6.78, 7.33 | 0.094 | 6.5 | topo | 96 | 0.16 | x 4.23-8.93 / y 6.98-7.23 |
| S4S2_2 | 74.0 | 6.88, 7.43 | 0.102 | 1.8 | topo | 94 | 0.25 | x 4.53-8.93 / y 7.13-7.23 |
| S4S2_3 | 35.6 | 6.34, 7.28 | 0.031 | 22.7 | rampa oeste (10 graus) | 10 | 0.36 | x 5.98-5.98 / y 6.98-7.43 |
| S4S2_3 | 39.6 | 6.30, 7.28 | 0.026 | -1.4 | rampa oeste (10 graus) | 12 | 2.04 | x 3.98-4.28 / y 6.98-7.43 |
| S4S2_3 | 43.6 | 6.68, 7.12 | 0.082 | -8.3 | topo | 11 | 1.66 | x 4.98-5.03 / y 6.98-7.43 |
| S4S2_3 | 53.6 | 6.41, 7.22 | 0.039 | 13.7 | rampa oeste (10 graus) | 16 | 0.69 | x 5.68-5.73 / y 6.98-7.43 |
| S4S2_3 | 57.6 | 6.24, 7.22 | 0.023 | -6.4 | rampa oeste (10 graus) | 13 | 1.62 | x 4.38-4.63 / y 6.98-7.43 |
| S4S2_3 | 61.6 | 6.93, 7.13 | 0.105 | -2.6 | topo | 46 | 0.96 | x 4.38-5.98 / y 6.98-7.43 |
| S4S2_3 | 65.6 | 7.29, 7.13 | 0.109 | -0.1 | topo | 46 | 1.33 | x 4.38-5.98 / y 6.98-7.43 |
| S4S2_3 | 69.6 | 6.44, 7.40 | 0.043 | 15.7 | rampa oeste (10 graus) | 46 | 0.47 | x 4.38-5.98 / y 6.98-7.43 |
| S4S2_3 | 73.6 | 6.27, 7.41 | 0.024 | -1.4 | rampa oeste (10 graus) | 4 | 1.99 | x 4.23-4.33 / y 6.98-7.08 |
| S4S2_3 | 77.6 | 6.41, 7.47 | 0.039 | -7.3 | rampa oeste (10 graus) | 39 | 1.09 | x 4.23-5.33 / y 6.98-7.43 |
| S4S2_3 | 85.6 | 6.71, 7.25 | 0.086 | 11.6 | topo | 12 | 0.96 | x 5.68-5.78 / y 6.98-7.43 |
| S4S2_3 | 89.5 | 6.68, 7.28 | 0.085 | -11.2 | topo | 22 | 0.89 | x 5.23-5.83 / y 6.98-7.43 |
| S4S2_3 | 95.5 | 6.82, 7.33 | 0.099 | 0.2 | topo | 26 | 0.46 | x 7.28-9.53 / y 7.43-7.43 |
| S4S2_3 | 99.5 | 6.20, 7.38 | 0.016 | 11.5 | rampa oeste (10 graus) | 14 | 0.27 | x 5.88-6.03 / y 6.98-7.43 |
| S4S2_3 | 103.5 | 6.38, 7.28 | 0.035 | -3.6 | rampa oeste (10 graus) | 90 | 0.16 | x 4.13-8.73 / y 7.08-7.13 |
| S4S2_3 | 107.5 | 6.43, 7.30 | 0.042 | 0.1 | rampa oeste (10 graus) | 5 | 2.32 | x 8.73-9.23 / y 6.98-7.03 |
| S4S2_3 | 111.5 | 6.42, 7.30 | 0.042 | -3.4 | rampa oeste (10 graus) | 5 | 2.32 | x 8.73-9.23 / y 6.98-7.03 |
| S4S2_4 | 27.1 | 8.35, 7.33 | 0.061 | -6.2 | rampa leste (5 graus) | 22 | 2.12 | x 10.48-10.58 / y 6.98-7.43 |
| S4S2_4 | 35.1 | 6.40, 7.33 | 0.038 | 18.2 | rampa oeste (10 graus) | 11 | 0.53 | x 5.83-5.88 / y 6.98-7.43 |
| S4S2_4 | 41.1 | 6.29, 7.37 | 0.025 | 5.5 | rampa oeste (10 graus) | 4 | 1.87 | x 4.38-4.43 / y 7.28-7.38 |
| S4S2_4 | 45.1 | 6.22, 7.37 | 0.018 | 2.3 | rampa oeste (10 graus) | 80 | 0.01 | x 3.98-8.73 / y 6.98-7.43 |
| S4S2_4 | 49.1 | 5.91, 7.43 | 0.008 | 0.6 | fora | 77 | 0.21 | x 3.78-8.48 / y 7.18-7.23 |
| S4S2_4 | 53.1 | 4.91, 7.60 | 0.009 | -1.6 | fora | 148 | 0.52 | x 3.08-8.03 / y 6.98-7.13 |
| S4S2_4 | 57.0 | 3.90, 7.63 | 0.009 | -0.3 | fora | 166 | 0.58 | x 1.93-8.03 / y 6.88-7.13 |
| S4S2_4 | 61.0 | 3.56, 7.62 | 0.009 | 0.2 | fora | 4 | 1.33 | x 1.88-2.58 / y 6.73-6.73 |
| S4S2_4 | 65.0 | 3.56, 7.63 | 0.009 | 0.3 | fora | 9 | 1.30 | x 1.73-2.63 / y 6.58-6.73 |
| S4S2_4 | 69.0 | 3.55, 7.65 | 0.009 | 0.4 | fora | 3 | 1.52 | x 1.88-2.43 / y 6.63-6.63 |
| S4S2_4 | 73.0 | 3.55, 7.65 | 0.009 | 0.3 | fora | 6 | 1.52 | x 1.98-2.53 / y 6.48-6.53 |
| S4S2_4 | 77.0 | 3.55, 7.65 | 0.009 | 0.3 | fora | 6 | 1.52 | x 1.98-2.53 / y 6.48-6.53 |
