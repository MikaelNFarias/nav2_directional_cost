# Falhas S2<->S4 da referencia no Gazebo (I7.0)

Gerado por `experiments/scripts/gazebo_ref_falhas_i70.py` (criterios no cabecalho do script).
Execucoes: `experiments/results/ref_gazebo_i70/encadeada`. Tempos em s de simulacao desde o envio do objetivo.
Lombada do corredor C: x 6.0-9.2, y 6.5-7.9; descida de 10 graus
ate x = 6.57, topo ate x = 8.06, rampa de 5 graus ate x = 9.2.

## Onde falhou

Instante: a primeira falha de progresso do controlador (`progresso`); sem ela, a primeira recusa do
planejador (`lethal`: partida em espaco letal; `sem_caminho`); `inicio`: nenhum evento, o envio do objetivo.

| Execucao | Fonte da pose | Evento | t (s) | x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Andou nos 10 s antes (m) | Inclinacao nos 10 s antes (graus) | Onde terminou |
|---|---|---|---|---|---|---|---|---|---|---|
| 08_S4S2_1 | odom | progresso | 44.2 | 6.78, 7.34 | 0.096 | -9.9 | topo | 0.26 | -11.0 a 22.3 | 6.71, 7.70 (topo) |
| 09_S2S4_2 | odom | sem_caminho | 4.3 | 6.71, 7.69 | 0.086 | -7.0 | topo | 0.00 | -8.4 a -6.6 | 6.71, 7.29 (topo) |
| 10_S4S2_2 | odom | sem_caminho | 4.2 | 6.71, 7.29 | 0.085 | 4.8 | topo | 0.00 | 4.8 a 7.7 | 6.87, 7.55 (topo) |
| 11_S2S4_3 | odom | sem_caminho | 4.3 | 6.87, 7.55 | 0.101 | -3.6 | topo | 0.00 | -5.5 a -3.7 | 6.45, 7.42 (rampa oeste (10 graus)) |
| 12_S4S2_3 | odom | sem_caminho | 4.2 | 6.45, 7.41 | 0.045 | -4.5 | rampa oeste (10 graus) | 0.00 | -4.6 a -4.4 | 6.74, 7.30 (topo) |

## Obstaculo fantasma e AMCL

| Execucao | Falhas de progresso | Recusas "partida letal" (estatico letal / livre) | Recusas "sem caminho" | Recuperacoes (spin/backup/wait) | Fantasmas no costmap local / global na falha (celulas, dist. min. m) | Erro AMCL na falha (m) | Erro AMCL max. (m) | AMCL > 0,5 m desde (s) |
|---|---|---|---|---|---|---|---|---|
| 08_S4S2_1 | 2 | 7 (7 / 0) | 6 | 2/1/1 | costmap nao gravado | 0.07 | 1.48 | 72.9 |
| 09_S2S4_2 | 0 | 1 (1 / 0) | 13 | 1/2/2 | costmap nao gravado | 1.44 | 1.48 | 2.0 |
| 10_S4S2_2 | 0 | 0 (0 / 0) | 14 | 2/1/1 | costmap nao gravado | 1.47 | 1.50 | 7.4 |
| 11_S2S4_3 | 0 | 0 (0 / 0) | 14 | 1/2/2 | costmap nao gravado | 1.50 | 1.50 | 0.1 |
| 12_S4S2_3 | 0 | 0 (0 / 0) | 14 | 2/1/1 | costmap nao gravado | 1.49 | 1.49 | 7.5 |
