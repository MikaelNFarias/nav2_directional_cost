# E8: navegacao completa 2 x 2 no Gazebo

Gerado por `experiments/scripts/e8_resumo.py`. 4 configuracoes x 12 pares ordenados x 4 repeticoes,
uma navegacao por lancamento, em ordem intercalada (`experiments/config/E8_ordem.csv`). Pose verdadeira
(`/gazebo/model_states`). Critico direcional: peso 2,5, potencia 1. Campo do planejador: field_warehouse
(lambda = 2). Medias sobre as execucoes com sucesso; erro do AMCL, /cmd_vel e avisos sobre todas.

## Por configuracao

| Configuracao | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Contramao do 1o plano (m) | Erro final (m) | Erro AMCL max. (m) | /cmd_vel (Hz) | Avisos "loop missed" (execucoes com aviso) |
|---|---|---|---|---|---|---|---|---|---|---|
| Smac original + MPPI sem critico | 45 de 48 | 56.9 | 12.21 | 0.226 | 2.35 | 2.64 | 0.128 | 0.358 | 19.8 | 9 (6) |
| Smac original + MPPI com critico | 46 de 48 | 62.6 | 12.40 | 0.222 | 1.40 | 2.42 | 0.126 | 0.345 | 19.9 | 10 (6) |
| Smac com campo + MPPI sem critico | 44 de 48 | 55.6 | 12.54 | 0.247 | 0.01 | 0.00 | 0.121 | 0.380 | 19.7 | 4 (3) |
| Smac com campo + MPPI com critico | 45 de 48 | 56.7 | 12.65 | 0.269 | 0.02 | 0.00 | 0.121 | 0.365 | 19.8 | 4 (3) |

## Por configuracao e par

| Par | Configuracao | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Contramao do 1o plano (m) | Erro final (m) | Erro AMCL max. (m) | /cmd_vel (Hz) | Avisos |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S1->S2 | orig_sem | 4 de 4 | 33.4 | 6.67 | 0.148 | 0.00 | 0.00 | 0.140 | 0.159 | 20.0 | 0 |
| S1->S2 | orig_critico | 4 de 4 | 33.5 | 6.68 | 0.158 | 0.00 | 0.00 | 0.126 | 0.160 | 20.0 | 0 |
| S1->S2 | campo_sem | 4 de 4 | 33.7 | 6.68 | 0.168 | 0.00 | 0.00 | 0.144 | 0.165 | 20.0 | 0 |
| S1->S2 | campo_critico | 4 de 4 | 33.6 | 6.69 | 0.154 | 0.00 | 0.00 | 0.125 | 0.149 | 20.0 | 0 |
| S1->S3 | orig_sem | 4 de 4 | 58.4 | 13.16 | 0.186 | 0.00 | 0.00 | 0.185 | 0.399 | 20.0 | 0 |
| S1->S3 | orig_critico | 4 de 4 | 58.4 | 13.18 | 0.197 | 0.00 | 0.00 | 0.187 | 0.454 | 20.0 | 0 |
| S1->S3 | campo_sem | 4 de 4 | 58.7 | 13.26 | 0.257 | 0.00 | 0.00 | 0.252 | 0.550 | 20.0 | 0 |
| S1->S3 | campo_critico | 4 de 4 | 58.6 | 13.24 | 0.237 | 0.00 | 0.00 | 0.228 | 0.484 | 20.0 | 0 |
| S1->S4 | orig_sem | 4 de 4 | 68.3 | 15.80 | 0.311 | 3.59 | 3.57 | 0.096 | 0.246 | 20.0 | 0 |
| S1->S4 | orig_critico | 4 de 4 | 73.5 | 16.12 | 0.301 | 0.00 | 3.57 | 0.109 | 0.308 | 20.0 | 0 |
| S1->S4 | campo_sem | 4 de 4 | 70.2 | 16.32 | 0.266 | 0.00 | 0.00 | 0.148 | 0.335 | 20.0 | 0 |
| S1->S4 | campo_critico | 4 de 4 | 70.4 | 16.36 | 0.284 | 0.00 | 0.00 | 0.131 | 0.400 | 20.0 | 0 |
| S2->S1 | orig_sem | 4 de 4 | 33.4 | 6.60 | 0.136 | 0.00 | 0.00 | 0.159 | 0.123 | 20.0 | 0 |
| S2->S1 | orig_critico | 4 de 4 | 33.4 | 6.62 | 0.149 | 0.00 | 0.00 | 0.163 | 0.127 | 20.0 | 0 |
| S2->S1 | campo_sem | 4 de 4 | 33.5 | 6.62 | 0.166 | 0.00 | 0.00 | 0.177 | 0.140 | 20.0 | 0 |
| S2->S1 | campo_critico | 4 de 4 | 33.5 | 6.62 | 0.166 | 0.00 | 0.00 | 0.183 | 0.135 | 20.0 | 0 |
| S2->S3 | orig_sem | 4 de 4 | 69.2 | 15.99 | 0.443 | 0.36 | 3.47 | 0.071 | 0.418 | 20.0 | 0 |
| S2->S3 | orig_critico | 4 de 4 | 69.4 | 16.01 | 0.318 | 0.00 | 3.47 | 0.049 | 0.263 | 20.0 | 0 |
| S2->S3 | campo_sem | 4 de 4 | 70.7 | 16.39 | 0.374 | 0.00 | 0.00 | 0.043 | 0.320 | 20.0 | 0 |
| S2->S3 | campo_critico | 4 de 4 | 70.6 | 16.38 | 0.345 | 0.00 | 0.00 | 0.058 | 0.288 | 20.0 | 0 |
| S2->S4 | orig_sem | 4 de 4 | 99.3 | 17.73 | 0.430 | 9.84 | 7.70 | 0.327 | 0.660 | 20.0 | 5 |
| S2->S4 | orig_critico | 3 de 4 | 117.5 | 16.57 | 0.444 | 9.27 | 7.70 | 0.332 | 0.942 | 19.4 | 5 |
| S2->S4 | campo_sem | 4 de 4 | 71.1 | 16.52 | 0.263 | 0.00 | 0.00 | 0.124 | 0.284 | 20.0 | 0 |
| S2->S4 | campo_critico | 4 de 4 | 71.3 | 16.59 | 0.283 | 0.00 | 0.00 | 0.135 | 0.297 | 20.0 | 0 |
| S3->S1 | orig_sem | 4 de 4 | 58.0 | 13.07 | 0.099 | 7.71 | 7.70 | 0.094 | 0.237 | 20.0 | 0 |
| S3->S1 | orig_critico | 4 de 4 | 73.6 | 13.15 | 0.117 | 7.70 | 7.70 | 0.111 | 0.308 | 20.0 | 0 |
| S3->S1 | campo_sem | 4 de 4 | 70.0 | 16.54 | 0.402 | 0.06 | 0.00 | 0.103 | 0.337 | 20.0 | 0 |
| S3->S1 | campo_critico | 4 de 4 | 70.3 | 16.55 | 0.342 | 0.00 | 0.00 | 0.111 | 0.275 | 20.0 | 0 |
| S3->S2 | orig_sem | 4 de 4 | 68.3 | 16.03 | 0.236 | 0.34 | 2.62 | 0.177 | 0.299 | 20.0 | 0 |
| S3->S2 | orig_critico | 4 de 4 | 68.6 | 16.09 | 0.253 | 0.00 | 2.62 | 0.147 | 0.272 | 20.0 | 0 |
| S3->S2 | campo_sem | 4 de 4 | 69.5 | 16.34 | 0.295 | 0.00 | 0.00 | 0.115 | 0.289 | 20.0 | 0 |
| S3->S2 | campo_critico | 4 de 4 | 69.7 | 16.41 | 0.321 | 0.00 | 0.00 | 0.144 | 0.364 | 20.0 | 0 |
| S3->S4 | orig_sem | 4 de 4 | 32.3 | 6.48 | 0.085 | 0.00 | 0.00 | 0.047 | 0.190 | 20.0 | 0 |
| S3->S4 | orig_critico | 4 de 4 | 32.2 | 6.48 | 0.093 | 0.00 | 0.00 | 0.042 | 0.171 | 20.0 | 0 |
| S3->S4 | campo_sem | 4 de 4 | 32.2 | 6.47 | 0.085 | 0.00 | 0.00 | 0.053 | 0.170 | 20.0 | 0 |
| S3->S4 | campo_critico | 4 de 4 | 32.2 | 6.46 | 0.095 | 0.00 | 0.00 | 0.041 | 0.167 | 20.0 | 0 |
| S4->S1 | orig_sem | 4 de 4 | 67.8 | 15.91 | 0.313 | 4.59 | 4.68 | 0.055 | 0.274 | 20.0 | 0 |
| S4->S1 | orig_critico | 4 de 4 | 74.1 | 16.16 | 0.309 | 0.00 | 4.68 | 0.100 | 0.269 | 20.0 | 0 |
| S4->S1 | campo_sem | 4 de 4 | 69.1 | 16.25 | 0.336 | 0.00 | 0.00 | 0.137 | 0.290 | 20.0 | 0 |
| S4->S1 | campo_critico | 4 de 4 | 69.3 | 16.34 | 0.434 | 0.00 | 0.00 | 0.138 | 0.370 | 20.0 | 0 |
| S4->S2 | orig_sem | 1 de 4 | 74.9 | 13.61 | 0.196 | 0.00 | 0.00 | 0.146 | 1.181 | 17.6 | 4 |
| S4->S2 | orig_critico | 3 de 4 | 109.6 | 17.48 | 0.282 | 1.98 | 0.00 | 0.155 | 0.709 | 18.9 | 5 |
| S4->S2 | campo_sem | 0 de 4 | - | - | - | - | - | - | 1.527 | 16.9 | 4 |
| S4->S2 | campo_critico | 1 de 4 | 105.2 | 16.61 | 1.049 | 0.91 | 0.00 | 0.073 | 1.295 | 17.9 | 4 |
| S4->S3 | orig_sem | 4 de 4 | 32.4 | 6.51 | 0.101 | 0.00 | 0.00 | 0.048 | 0.106 | 20.0 | 0 |
| S4->S3 | orig_critico | 4 de 4 | 32.5 | 6.55 | 0.111 | 0.00 | 0.00 | 0.052 | 0.157 | 20.0 | 0 |
| S4->S3 | campo_sem | 4 de 4 | 32.5 | 6.56 | 0.104 | 0.00 | 0.00 | 0.034 | 0.157 | 20.0 | 0 |
| S4->S3 | campo_critico | 4 de 4 | 32.5 | 6.55 | 0.108 | 0.00 | 0.00 | 0.046 | 0.159 | 20.0 | 0 |

## Comparacao pareada

Para cada par com ao menos um sucesso nas duas configuracoes, a diferenca das medias (B - A). Resumo: media e
mediana das diferencas sobre os pares em comum e quantos pares tem B abaixo / acima de A (diferenca acima de
0,05 em modulo; o resto conta como igual).

### efeito do campo no planejador (MPPI sem critico): A = orig_sem, B = campo_sem

Sucessos: A 45 de 48, B 44 de 48. Pares em comum: 11 de 12.

| Par | Sucessos A / B | d Tempo (s) | d Distancia (m) | d Afastamento max. (m) | d Contramao do trajeto (m) | d Contramao do 1o plano (m) | d Erro final (m) |
|---|---|---|---|---|---|---|---|
| S1->S2 | 4 / 4 | +0.3 | +0.01 | +0.020 | +0.00 | +0.00 | +0.003 |
| S1->S3 | 4 / 4 | +0.3 | +0.09 | +0.071 | +0.00 | +0.00 | +0.067 |
| S1->S4 | 4 / 4 | +1.9 | +0.52 | -0.045 | -3.59 | -3.57 | +0.052 |
| S2->S1 | 4 / 4 | +0.1 | +0.02 | +0.029 | +0.00 | +0.00 | +0.018 |
| S2->S3 | 4 / 4 | +1.5 | +0.41 | -0.069 | -0.36 | -3.47 | -0.028 |
| S2->S4 | 4 / 4 | -28.3 | -1.21 | -0.167 | -9.84 | -7.70 | -0.203 |
| S3->S1 | 4 / 4 | +11.9 | +3.47 | +0.303 | -7.65 | -7.70 | +0.008 |
| S3->S2 | 4 / 4 | +1.2 | +0.31 | +0.058 | -0.34 | -2.62 | -0.063 |
| S3->S4 | 4 / 4 | -0.0 | -0.01 | +0.000 | +0.00 | +0.00 | +0.006 |
| S4->S1 | 4 / 4 | +1.3 | +0.33 | +0.023 | -4.59 | -4.68 | +0.082 |
| S4->S2 | 1 / 0 | - | - | - | - | - | - |
| S4->S3 | 4 / 4 | +0.1 | +0.05 | +0.003 | +0.00 | +0.00 | -0.014 |
| **media / mediana** | | -0.9 / +0.3 (1 abaixo, 9 acima) | +0.36 / +0.09 (1 abaixo, 7 acima) | +0.021 / +0.020 (2 abaixo, 3 acima) | -2.40 / -0.34 (6 abaixo, 0 acima) | -2.70 / -2.62 (6 abaixo, 0 acima) | -0.007 / +0.006 (2 abaixo, 3 acima) |

### efeito do campo no planejador (MPPI com critico): A = orig_critico, B = campo_critico

Sucessos: A 46 de 48, B 45 de 48. Pares em comum: 12 de 12.

| Par | Sucessos A / B | d Tempo (s) | d Distancia (m) | d Afastamento max. (m) | d Contramao do trajeto (m) | d Contramao do 1o plano (m) | d Erro final (m) |
|---|---|---|---|---|---|---|---|
| S1->S2 | 4 / 4 | +0.1 | +0.00 | -0.003 | +0.00 | +0.00 | -0.001 |
| S1->S3 | 4 / 4 | +0.2 | +0.06 | +0.040 | +0.00 | +0.00 | +0.041 |
| S1->S4 | 4 / 4 | -3.1 | +0.23 | -0.017 | +0.00 | -3.57 | +0.022 |
| S2->S1 | 4 / 4 | +0.1 | -0.00 | +0.017 | +0.00 | +0.00 | +0.020 |
| S2->S3 | 4 / 4 | +1.2 | +0.37 | +0.027 | +0.00 | -3.47 | +0.008 |
| S2->S4 | 3 / 4 | -46.1 | +0.02 | -0.161 | -9.27 | -7.70 | -0.197 |
| S3->S1 | 4 / 4 | -3.3 | +3.41 | +0.225 | -7.70 | -7.70 | -0.000 |
| S3->S2 | 4 / 4 | +1.0 | +0.32 | +0.068 | +0.00 | -2.62 | -0.004 |
| S3->S4 | 4 / 4 | -0.0 | -0.02 | +0.002 | +0.00 | +0.00 | -0.002 |
| S4->S1 | 4 / 4 | -4.8 | +0.18 | +0.126 | +0.00 | -4.68 | +0.038 |
| S4->S2 | 3 / 1 | -4.4 | -0.87 | +0.767 | -1.07 | +0.00 | -0.082 |
| S4->S3 | 4 / 4 | -0.0 | +0.00 | -0.004 | +0.00 | +0.00 | -0.006 |
| **media / mediana** | | -4.9 / -0.0 (5 abaixo, 5 acima) | +0.31 / +0.04 (1 abaixo, 6 acima) | +0.090 / +0.022 (1 abaixo, 4 acima) | -1.50 / +0.00 (3 abaixo, 0 acima) | -2.48 / -1.31 (6 abaixo, 0 acima) | -0.014 / -0.001 (2 abaixo, 0 acima) |

### efeito do critico (Smac original): A = orig_sem, B = orig_critico

Sucessos: A 45 de 48, B 46 de 48. Pares em comum: 12 de 12.

| Par | Sucessos A / B | d Tempo (s) | d Distancia (m) | d Afastamento max. (m) | d Contramao do trajeto (m) | d Contramao do 1o plano (m) | d Erro final (m) |
|---|---|---|---|---|---|---|---|
| S1->S2 | 4 / 4 | +0.1 | +0.02 | +0.010 | +0.00 | +0.00 | -0.015 |
| S1->S3 | 4 / 4 | +0.0 | +0.02 | +0.012 | +0.00 | +0.00 | +0.002 |
| S1->S4 | 4 / 4 | +5.2 | +0.33 | -0.009 | -3.59 | +0.00 | +0.013 |
| S2->S1 | 4 / 4 | -0.0 | +0.02 | +0.012 | +0.00 | +0.00 | +0.004 |
| S2->S3 | 4 / 4 | +0.2 | +0.03 | -0.125 | -0.36 | +0.00 | -0.022 |
| S2->S4 | 4 / 3 | +18.1 | -1.16 | +0.014 | -0.57 | +0.00 | +0.004 |
| S3->S1 | 4 / 4 | +15.6 | +0.07 | +0.017 | -0.00 | +0.00 | +0.017 |
| S3->S2 | 4 / 4 | +0.3 | +0.06 | +0.017 | -0.34 | +0.00 | -0.030 |
| S3->S4 | 4 / 4 | -0.0 | -0.00 | +0.008 | +0.00 | +0.00 | -0.005 |
| S4->S1 | 4 / 4 | +6.3 | +0.24 | -0.004 | -4.59 | +0.00 | +0.045 |
| S4->S2 | 1 / 3 | +34.7 | +3.87 | +0.086 | +1.98 | +0.00 | +0.009 |
| S4->S3 | 4 / 4 | +0.1 | +0.04 | +0.010 | +0.00 | +0.00 | +0.004 |
| **media / mediana** | | +6.7 / +0.2 (0 abaixo, 9 acima) | +0.29 / +0.03 (1 abaixo, 5 acima) | +0.004 / +0.011 (1 abaixo, 1 acima) | -0.62 / -0.00 (5 abaixo, 1 acima) | +0.00 / +0.00 (0 abaixo, 0 acima) | +0.002 / +0.004 (0 abaixo, 0 acima) |

### efeito do critico (Smac com campo): A = campo_sem, B = campo_critico

Sucessos: A 44 de 48, B 45 de 48. Pares em comum: 11 de 12.

| Par | Sucessos A / B | d Tempo (s) | d Distancia (m) | d Afastamento max. (m) | d Contramao do trajeto (m) | d Contramao do 1o plano (m) | d Erro final (m) |
|---|---|---|---|---|---|---|---|
| S1->S2 | 4 / 4 | -0.1 | +0.01 | -0.014 | +0.00 | +0.00 | -0.019 |
| S1->S3 | 4 / 4 | -0.1 | -0.01 | -0.020 | +0.00 | +0.00 | -0.023 |
| S1->S4 | 4 / 4 | +0.2 | +0.04 | +0.019 | +0.00 | +0.00 | -0.017 |
| S2->S1 | 4 / 4 | -0.0 | -0.01 | +0.000 | +0.00 | +0.00 | +0.007 |
| S2->S3 | 4 / 4 | -0.1 | -0.01 | -0.029 | +0.00 | +0.00 | +0.015 |
| S2->S4 | 4 / 4 | +0.2 | +0.07 | +0.020 | +0.00 | +0.00 | +0.011 |
| S3->S1 | 4 / 4 | +0.3 | +0.01 | -0.060 | -0.06 | +0.00 | +0.008 |
| S3->S2 | 4 / 4 | +0.2 | +0.07 | +0.026 | +0.00 | +0.00 | +0.029 |
| S3->S4 | 4 / 4 | -0.0 | -0.01 | +0.009 | +0.00 | +0.00 | -0.012 |
| S4->S1 | 4 / 4 | +0.2 | +0.09 | +0.099 | +0.00 | +0.00 | +0.001 |
| S4->S2 | 0 / 1 | - | - | - | - | - | - |
| S4->S3 | 4 / 4 | -0.0 | -0.01 | +0.003 | +0.00 | +0.00 | +0.012 |
| **media / mediana** | | +0.1 / -0.0 (3 abaixo, 5 acima) | +0.02 / +0.01 (0 abaixo, 3 acima) | +0.005 / +0.003 (1 abaixo, 1 acima) | -0.01 / +0.00 (1 abaixo, 0 acima) | +0.00 / +0.00 (0 abaixo, 0 acima) | +0.001 / +0.007 (0 abaixo, 0 acima) |

## Falhas

Uma linha por execucao que falhou (detalhes em `docs/evidencias/E8/falhas_<config>.md`). Instante: primeira
falha de progresso do controlador; sem ela, a primeira recusa do planejador. Parte: lombada do corredor C
(rampa oeste de 10 graus, topo, rampa leste de 5 graus), `ramp_east` (rampa da area leste) ou fora delas.
Fantasmas: celulas letais no costmap onde o mapa estatico tem custo 0. AMCL divergiu: erro acima de 0,5 m.

| Configuracao | Execucao | Evento | t (s) | x, y (m) | Inclinacao (graus) | Parte | Andou nos 10 s antes (m) | Fantasmas local / global na falha | Recusas "partida letal" (estatico letal / livre) | Erro AMCL na falha / max. (m) | AMCL > 0,5 m desde (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| orig_sem | S4S2_1 | progresso | 92.2 | 6.53, 7.23 | -8.0 | rampa oeste (10 graus) | 0.24 | 25 / 10 (x 3.63-4.13 / y 6.98-7.23) | 12 (12 / 0) | 0.52 / 1.31 | 90.0 |
| orig_sem | S4S2_2 | progresso | 45.0 | 6.53, 7.29 | 1.2 | rampa oeste (10 graus) | 0.19 | 19 / 17 (x 4.23-5.93 / y 6.98-7.43) | 9 (9 / 0) | 0.63 / 1.48 | 44.0 |
| orig_sem | S4S2_3 | progresso | 45.0 | 6.86, 7.21 | -6.7 | topo | 0.49 | 18 / 0 | 2 (2 / 0) | 0.12 / 1.51 | 66.3 |
| orig_critico | S4S2_1 | progresso | 45.0 | 6.14, 7.23 | 3.0 | rampa oeste (10 graus) | 0.39 | 10 / 17 (x 3.98-4.88 / y 6.98-7.43) | 7 (6 / 1) | 0.71 / 1.51 | 41.6 |
| orig_critico | S2S4_1 | progresso | 53.3 | 7.59, 7.37 | -0.8 | topo | 0.50 | 0 / 14 (x 10.83-10.88 / y 6.98-7.43) | 12 (12 / 0) | 0.35 / 1.83 | 67.4 |
| campo_sem | S4S2_1 | progresso | 62.8 | 6.76, 7.54 | -9.1 | topo | 0.38 | 49 / 388 (x 3.83-11.23 / y 6.98-7.43) | 2 (2 / 0) | 0.86 / 1.50 | 49.4 |
| campo_sem | S4S2_2 | progresso | 45.0 | 6.67, 7.16 | -3.6 | topo | 0.29 | 0 / 0 | 13 (13 / 0) | 0.16 / 1.57 | 54.2 |
| campo_sem | S4S2_3 | progresso | 44.9 | 6.85, 7.13 | -8.2 | topo | 0.46 | 24 / 11 (x 4.98-5.03 / y 6.98-7.43) | 3 (2 / 1) | 0.15 / 1.53 | 64.8 |
| campo_sem | S4S2_4 | progresso | 45.1 | 6.22, 7.37 | 2.3 | rampa oeste (10 graus) | 0.18 | 0 / 80 (x 3.98-8.73 / y 6.98-7.43) | 12 (11 / 1) | 0.65 / 1.51 | 44.0 |
| campo_critico | S4S2_2 | progresso | 45.1 | 6.35, 7.28 | -5.0 | rampa oeste (10 graus) | 0.10 | 14 / 11 (x 4.23-4.33 / y 6.98-7.43) | 5 (4 / 1) | 0.12 / 1.47 | 64.6 |
| campo_critico | S4S2_3 | progresso | 45.1 | 6.62, 7.11 | -12.8 | topo | 0.31 | 14 / 38 (x 3.98-4.98 / y 6.98-7.43) | 10 (10 / 0) | 0.06 / 0.98 | 104.0 |
| campo_critico | S4S2_4 | progresso | 45.0 | 6.81, 7.33 | -2.4 | topo | 0.41 | 15 / 13 (x 4.48-4.93 / y 6.98-7.43) | 4 (4 / 0) | 0.29 / 1.52 | 52.6 |

### Contagem das falhas

Quedas do Nav2: tentativas em que o container morreu no meio da navegacao (diario P38); foram relancadas e
nao entram nas 48 execucoes da configuracao (`<config>/quedas.csv`, logs e bags `_queda<n>`).

| Configuracao | Falhas | Por par | Por parte | Com fantasma no costmap global na falha | AMCL divergiu | Quedas do Nav2 (relancadas) |
|---|---|---|---|---|---|---|
| orig_sem | 3 | S4->S2 3 | rampa oeste (10 graus) 2, topo 1 | 2 | 3 | 0 |
| orig_critico | 2 | S2->S4 1, S4->S2 1 | rampa oeste (10 graus) 1, topo 1 | 2 | 2 | 1 (S1S4_1) |
| campo_sem | 4 | S4->S2 4 | rampa oeste (10 graus) 1, topo 3 | 3 | 4 | 0 |
| campo_critico | 3 | S4->S2 3 | rampa oeste (10 graus) 1, topo 2 | 3 | 3 | 0 |
