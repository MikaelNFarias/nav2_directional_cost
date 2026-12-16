# Falhas S2<->S4 da referencia no Gazebo (I7.0)

Gerado por `experiments/scripts/gazebo_ref_falhas_i70.py` (criterios no cabecalho do script).
Execucoes: `experiments/results/ref_gazebo_i70/isolada`. Tempos em s de simulacao desde o envio do objetivo.
Lombada do corredor C: x 6.0-9.2, y 6.5-7.9; descida de 10 graus
ate x = 6.57, topo ate x = 8.06, rampa de 5 graus ate x = 9.2.

## Onde falhou

Instante: a primeira falha de progresso do controlador (`progresso`); sem ela, a primeira recusa do
planejador (`lethal`: partida em espaco letal; `sem_caminho`); `inicio`: nenhum evento, o envio do objetivo.

| Execucao | Fonte da pose | Evento | t (s) | x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Andou nos 10 s antes (m) | Inclinacao nos 10 s antes (graus) | Onde terminou |
|---|---|---|---|---|---|---|---|---|---|---|
| S2S4_1 | odom | progresso | 78.2 | 8.49, 7.02 | 0.050 | -5.9 | rampa leste (5 graus) | 0.14 | -6.0 a 19.2 | 8.41, 7.50 (rampa leste (5 graus)) |
| S4S2_1 | odom | progresso | 61.2 | 6.36, 7.22 | 0.035 | -11.4 | rampa oeste (10 graus) | 0.15 | -11.4 a 23.0 | 6.65, 7.49 (topo) |
| S4S2_2 | model_states | sem_caminho | 53.4 | 7.01, 7.34 | 0.109 | -3.1 | topo | 0.92 | -8.0 a 9.0 | 6.84, 7.13 (topo) |
| S4S2_3 | model_states | progresso | 45.0 | 6.48, 7.20 | 0.050 | 1.7 | rampa oeste (10 graus) | 0.25 | -11.0 a 22.6 | 7.35, 7.23 (topo) |

## Obstaculo fantasma e AMCL

| Execucao | Falhas de progresso | Recusas "partida letal" (estatico letal / livre) | Recusas "sem caminho" | Recuperacoes (spin/backup/wait) | Fantasmas no costmap local / global na falha (celulas, dist. min. m) | Erro AMCL na falha (m) | Erro AMCL max. (m) | AMCL > 0,5 m desde (s) |
|---|---|---|---|---|---|---|---|---|
| S2S4_1 | 1 | 9 (9 / 0) | 6 | 2/1/1 | costmap nao gravado | 0.35 | 1.56 | 92.2 |
| S4S2_1 | 1 | 5 (4 / 1) | 10 | 2/1/1 | costmap nao gravado | 0.32 | 1.54 | 65.8 |
| S4S2_2 | 0 | 4 (4 / 0) | 11 | 2/1/1 | 0 (inf) / 27 (2.08; x 4.03-10.33 / y 6.98-7.43) | 0.42 | 1.86 | 57.8 |
| S4S2_3 | 1 | 7 (7 / 0) | 8 | 2/1/1 | 18 (0.80) / 79 (0.14; x 3.93-7.48 / y 6.98-7.43) | 0.70 | 1.48 | 43.5 |

## Celulas fantasmas no costmap global ao longo da execucao

Execucoes com costmap gravado; amostra a cada 3 s, so quando ha celulas letais onde o mapa estatico
tem custo 0. Faixa: extensao em x e y dessas celulas.

| Execucao | t (s) | Robo x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Celulas | Dist. min. ao robo (m) | Faixa |
|---|---|---|---|---|---|---|---|---|
| S4S2_2 | 27.1 | 8.34, 7.26 | 0.062 | -6.1 | rampa leste (5 graus) | 11 | 2.14 | x 10.48-10.53 / y 6.98-7.43 |
| S4S2_2 | 35.1 | 6.39, 7.30 | 0.035 | 19.2 | rampa oeste (10 graus) | 14 | 0.46 | x 5.88-5.93 / y 6.98-7.43 |
| S4S2_2 | 39.1 | 6.32, 7.27 | 0.028 | -3.7 | rampa oeste (10 graus) | 19 | 1.30 | x 4.03-5.03 / y 6.98-7.43 |
| S4S2_2 | 43.1 | 6.71, 7.18 | 0.085 | -7.3 | topo | 22 | 1.68 | x 4.03-5.03 / y 6.98-7.43 |
| S4S2_2 | 47.1 | 7.61, 7.17 | 0.109 | 8.9 | topo | 17 | 2.69 | x 4.03-4.93 / y 6.98-7.43 |
| S4S2_2 | 51.0 | 7.60, 7.28 | 0.109 | 4.0 | topo | 27 | 2.67 | x 4.03-10.33 / y 6.98-7.43 |
| S4S2_2 | 57.0 | 6.32, 7.35 | 0.028 | 21.8 | rampa oeste (10 graus) | 11 | 0.14 | x 6.13-6.18 / y 6.98-7.43 |
| S4S2_2 | 61.0 | 6.42, 7.28 | 0.042 | -10.1 | rampa oeste (10 graus) | 102 | 0.06 | x 4.73-9.43 / y 6.98-7.43 |
| S4S2_3 | 27.1 | 8.35, 7.30 | 0.061 | -6.2 | rampa leste (5 graus) | 21 | 1.97 | x 10.33-10.53 / y 6.98-7.43 |
| S4S2_3 | 37.1 | 6.29, 7.29 | 0.024 | 10.8 | rampa oeste (10 graus) | 14 | 0.66 | x 5.58-5.68 / y 6.98-7.43 |
| S4S2_3 | 41.0 | 6.20, 7.16 | 0.016 | 2.6 | rampa oeste (10 graus) | 10 | 2.08 | x 3.93-4.13 / y 6.98-7.43 |
| S4S2_3 | 45.0 | 6.48, 7.20 | 0.050 | 1.7 | rampa oeste (10 graus) | 79 | 0.14 | x 3.93-7.48 / y 6.98-7.43 |
| S4S2_3 | 49.0 | 6.99, 7.51 | 0.107 | -2.4 | topo | 84 | 0.43 | x 4.53-9.28 / y 7.03-7.13 |
