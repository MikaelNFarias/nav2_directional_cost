# Navegacoes no Gazebo (E8)

Gerado por `experiments/scripts/gazebo_ref_metrics_i70.py` a partir dos rosbags de
`<execucoes>/bags/`. Modo de navegacao completa; configuracao do planejador e do
MPPI na linha "Execucoes" abaixo. Tempo de simulacao.

Trajeto = pose verdadeira do robo. Fonte `model_states`: estado do modelo no Gazebo
(`/gazebo/model_states`, gravado a partir de S3S1_2). Fonte `odom`: bags anteriores, sem o model_states;
usa o `/odom` do plugin de tracao do Gazebo, que da a pose do mundo (a coluna "/odom - verdade" confere
isso nas execucoes que tem as duas). Afastamento: maior distancia ao plano global vigente. Contramao:
metrica dos experimentos no campo do armazem. Erro AMCL: `/amcl_pose` contra a pose verdadeira (medida so
de localizacao).

Execucoes: `experiments/results/E8/campo_sem` (E8, Smac com campo + MPPI sem critico).

| Par | Rep. | Resultado | Fonte da pose | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Contramao do 1o plano (m) | Planos | Erro final (m) | Erro AMCL max. / medio (m) | /odom - verdade max. (m) | /cmd_vel (Hz) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1->S3 | 1 | sucesso | model_states | 59.0 | 13.34 | 0.342 | 0.00 | 0.00 | 53 | 0.337 | 0.649 / 0.247 | 0.006 | 20.0 |
| S1->S2 | 1 | sucesso | model_states | 33.6 | 6.67 | 0.142 | 0.00 | 0.00 | 28 | 0.153 | 0.169 / 0.073 | 0.007 | 20.0 |
| S2->S1 | 1 | sucesso | model_states | 33.5 | 6.62 | 0.143 | 0.00 | 0.00 | 28 | 0.193 | 0.114 / 0.065 | 0.007 | 20.0 |
| S4->S2 | 1 | falha | model_states | 83.5 | 10.83 | 0.743 | 1.93 | 0.00 | 56 | 5.873 | 1.504 / 0.433 | 0.012 | 16.3 |
| S1->S4 | 1 | sucesso | model_states | 70.0 | 16.28 | 0.280 | 0.00 | 0.00 | 64 | 0.192 | 0.361 / 0.152 | 0.007 | 20.0 |
| S3->S4 | 1 | sucesso | model_states | 32.2 | 6.45 | 0.097 | 0.00 | 0.00 | 27 | 0.034 | 0.136 / 0.076 | 0.006 | 20.0 |
| S2->S4 | 1 | sucesso | model_states | 70.5 | 16.38 | 0.388 | 0.00 | 0.00 | 64 | 0.103 | 0.337 / 0.133 | 0.007 | 20.0 |
| S3->S1 | 1 | sucesso | model_states | 70.1 | 16.57 | 0.416 | 0.00 | 0.00 | 64 | 0.087 | 0.311 / 0.142 | 0.006 | 20.0 |
| S3->S2 | 1 | sucesso | model_states | 69.7 | 16.38 | 0.300 | 0.00 | 0.00 | 63 | 0.124 | 0.321 / 0.128 | 0.006 | 20.0 |
| S4->S1 | 1 | sucesso | model_states | 69.0 | 16.20 | 0.294 | 0.00 | 0.00 | 63 | 0.087 | 0.179 / 0.078 | 0.006 | 20.0 |
| S4->S3 | 1 | sucesso | model_states | 32.5 | 6.53 | 0.117 | 0.00 | 0.00 | 27 | 0.004 | 0.125 / 0.076 | 0.006 | 20.0 |
| S2->S3 | 1 | sucesso | model_states | 70.6 | 16.37 | 0.354 | 0.00 | 0.00 | 64 | 0.072 | 0.313 / 0.132 | 0.006 | 20.0 |
| S1->S3 | 2 | sucesso | model_states | 58.6 | 13.17 | 0.196 | 0.00 | 0.00 | 53 | 0.195 | 0.437 / 0.171 | 0.007 | 20.0 |
| S1->S4 | 2 | sucesso | model_states | 69.6 | 16.18 | 0.222 | 0.00 | 0.00 | 63 | 0.154 | 0.193 / 0.086 | 0.007 | 20.0 |
| S3->S4 | 2 | sucesso | model_states | 32.6 | 6.56 | 0.081 | 0.00 | 0.00 | 27 | 0.081 | 0.252 / 0.102 | 0.006 | 20.0 |
| S3->S2 | 2 | sucesso | model_states | 69.4 | 16.34 | 0.300 | 0.00 | 0.00 | 63 | 0.089 | 0.323 / 0.108 | 0.006 | 20.0 |
| S2->S4 | 2 | sucesso | model_states | 70.9 | 16.44 | 0.125 | 0.00 | 0.00 | 64 | 0.120 | 0.160 / 0.071 | 0.007 | 20.0 |
| S4->S3 | 2 | sucesso | model_states | 32.4 | 6.52 | 0.101 | 0.00 | 0.00 | 27 | 0.033 | 0.135 / 0.083 | 0.006 | 20.0 |
| S4->S1 | 2 | sucesso | model_states | 69.0 | 16.24 | 0.367 | 0.00 | 0.00 | 63 | 0.123 | 0.323 / 0.101 | 0.007 | 20.0 |
| S1->S2 | 2 | sucesso | model_states | 33.6 | 6.65 | 0.170 | 0.00 | 0.00 | 28 | 0.170 | 0.137 / 0.072 | 0.007 | 20.0 |
| S4->S2 | 2 | falha | model_states | 80.0 | 10.35 | 0.784 | 1.37 | 0.00 | 52 | 5.526 | 1.570 / 0.341 | 0.009 | 16.5 |
| S3->S1 | 2 | sucesso | model_states | 70.2 | 16.65 | 0.442 | 0.06 | 0.00 | 64 | 0.137 | 0.402 / 0.165 | 0.007 | 20.0 |
| S2->S1 | 2 | sucesso | model_states | 33.5 | 6.61 | 0.139 | 0.00 | 0.00 | 28 | 0.163 | 0.129 / 0.075 | 0.006 | 20.0 |
| S2->S3 | 2 | sucesso | model_states | 70.8 | 16.39 | 0.329 | 0.00 | 0.00 | 64 | 0.024 | 0.254 / 0.123 | 0.007 | 20.0 |
| S1->S3 | 3 | sucesso | model_states | 58.8 | 13.32 | 0.288 | 0.00 | 0.00 | 53 | 0.274 | 0.502 / 0.186 | 0.006 | 20.0 |
| S4->S3 | 3 | sucesso | model_states | 32.8 | 6.60 | 0.094 | 0.00 | 0.00 | 27 | 0.062 | 0.181 / 0.086 | 0.006 | 20.0 |
| S2->S3 | 3 | sucesso | model_states | 70.6 | 16.42 | 0.436 | 0.00 | 0.00 | 64 | 0.058 | 0.326 / 0.153 | 0.007 | 20.0 |
| S1->S4 | 3 | sucesso | model_states | 70.4 | 16.36 | 0.244 | 0.00 | 0.00 | 64 | 0.105 | 0.343 / 0.133 | 0.007 | 20.0 |
| S4->S2 | 3 | falha | model_states | 123.5 | 15.26 | 0.599 | 3.49 | 0.00 | 94 | 5.433 | 1.527 / 0.403 | 0.020 | 17.7 |
| S1->S2 | 3 | sucesso | model_states | 33.8 | 6.72 | 0.179 | 0.00 | 0.00 | 28 | 0.143 | 0.182 / 0.084 | 0.007 | 20.0 |
| S2->S1 | 3 | sucesso | model_states | 33.3 | 6.59 | 0.171 | 0.00 | 0.00 | 28 | 0.176 | 0.143 / 0.068 | 0.007 | 20.0 |
| S4->S1 | 3 | sucesso | model_states | 69.1 | 16.22 | 0.345 | 0.00 | 0.00 | 63 | 0.172 | 0.304 / 0.104 | 0.006 | 20.0 |
| S3->S4 | 3 | sucesso | model_states | 32.1 | 6.44 | 0.082 | 0.00 | 0.00 | 27 | 0.041 | 0.169 / 0.073 | 0.007 | 20.0 |
| S2->S4 | 3 | sucesso | model_states | 71.5 | 16.63 | 0.278 | 0.00 | 0.00 | 65 | 0.154 | 0.337 / 0.124 | 0.007 | 20.0 |
| S3->S1 | 3 | sucesso | model_states | 70.1 | 16.57 | 0.388 | 0.03 | 0.00 | 64 | 0.125 | 0.388 / 0.155 | 0.006 | 20.0 |
| S3->S2 | 3 | sucesso | model_states | 69.3 | 16.30 | 0.275 | 0.00 | 0.00 | 63 | 0.141 | 0.260 / 0.084 | 0.007 | 20.0 |
| S1->S3 | 4 | sucesso | model_states | 58.5 | 13.20 | 0.201 | 0.00 | 0.00 | 53 | 0.201 | 0.611 / 0.234 | 0.007 | 20.0 |
| S3->S1 | 4 | sucesso | model_states | 69.4 | 16.36 | 0.361 | 0.14 | 0.00 | 63 | 0.063 | 0.247 / 0.099 | 0.007 | 20.0 |
| S4->S2 | 4 | falha | model_states | 78.0 | 10.65 | 0.971 | 0.00 | 0.00 | 49 | 2.619 | 1.506 / 0.515 | 0.007 | 16.8 |
| S4->S3 | 4 | sucesso | model_states | 32.5 | 6.57 | 0.106 | 0.00 | 0.00 | 27 | 0.034 | 0.186 / 0.091 | 0.006 | 20.0 |
| S1->S2 | 4 | sucesso | model_states | 33.7 | 6.68 | 0.181 | 0.00 | 0.00 | 28 | 0.109 | 0.174 / 0.079 | 0.007 | 20.0 |
| S4->S1 | 4 | sucesso | model_states | 69.4 | 16.32 | 0.337 | 0.00 | 0.00 | 63 | 0.164 | 0.354 / 0.117 | 0.007 | 20.0 |
| S3->S2 | 4 | sucesso | model_states | 69.6 | 16.36 | 0.304 | 0.00 | 0.00 | 63 | 0.104 | 0.251 / 0.098 | 0.007 | 20.0 |
| S2->S1 | 4 | sucesso | model_states | 33.7 | 6.67 | 0.209 | 0.00 | 0.00 | 28 | 0.175 | 0.173 / 0.081 | 0.007 | 20.0 |
| S3->S4 | 4 | sucesso | model_states | 32.1 | 6.44 | 0.081 | 0.00 | 0.00 | 27 | 0.055 | 0.123 / 0.074 | 0.007 | 20.0 |
| S1->S4 | 4 | sucesso | model_states | 70.8 | 16.45 | 0.317 | 0.00 | 0.00 | 64 | 0.139 | 0.442 / 0.147 | 0.006 | 20.0 |
| S2->S4 | 4 | sucesso | model_states | 71.4 | 16.61 | 0.263 | 0.00 | 0.00 | 65 | 0.121 | 0.304 / 0.128 | 0.007 | 20.0 |
| S2->S3 | 4 | sucesso | model_states | 70.7 | 16.39 | 0.377 | 0.00 | 0.00 | 64 | 0.018 | 0.385 / 0.153 | 0.007 | 20.0 |

## Por par

Medias sobre as execucoes com sucesso (tempo, distancia, afastamento, contramao);
o erro AMCL e a media dos maximos de todas as execucoes do par.

| Par | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Erro AMCL max. (m) |
|---|---|---|---|---|---|---|
| S1->S3 | 4 de 4 | 58.7 | 13.26 | 0.257 | 0.00 | 0.550 |
| S1->S2 | 4 de 4 | 33.7 | 6.68 | 0.168 | 0.00 | 0.165 |
| S2->S1 | 4 de 4 | 33.5 | 6.62 | 0.166 | 0.00 | 0.140 |
| S4->S2 | 0 de 4 | - | - | - | - | 1.527 |
| S1->S4 | 4 de 4 | 70.2 | 16.32 | 0.266 | 0.00 | 0.335 |
| S3->S4 | 4 de 4 | 32.2 | 6.47 | 0.085 | 0.00 | 0.170 |
| S2->S4 | 4 de 4 | 71.1 | 16.52 | 0.263 | 0.00 | 0.284 |
| S3->S1 | 4 de 4 | 70.0 | 16.54 | 0.402 | 0.06 | 0.337 |
| S3->S2 | 4 de 4 | 69.5 | 16.34 | 0.295 | 0.00 | 0.289 |
| S4->S1 | 4 de 4 | 69.1 | 16.25 | 0.336 | 0.00 | 0.290 |
| S4->S3 | 4 de 4 | 32.5 | 6.56 | 0.104 | 0.00 | 0.157 |
| S2->S3 | 4 de 4 | 70.7 | 16.39 | 0.374 | 0.00 | 0.320 |
