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

Execucoes: `experiments/results/E8/campo_critico` (E8, Smac com campo + MPPI com critico).

| Par | Rep. | Resultado | Fonte da pose | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Contramao do 1o plano (m) | Planos | Erro final (m) | Erro AMCL max. / medio (m) | /odom - verdade max. (m) | /cmd_vel (Hz) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S4->S2 | 1 | sucesso | model_states | 105.2 | 16.61 | 1.049 | 0.91 | 0.00 | 97 | 0.073 | 1.208 / 0.357 | 0.010 | 20.0 |
| S1->S4 | 1 | sucesso | model_states | 70.4 | 16.35 | 0.247 | 0.00 | 0.00 | 64 | 0.101 | 0.422 / 0.177 | 0.007 | 20.0 |
| S2->S1 | 1 | sucesso | model_states | 33.6 | 6.64 | 0.182 | 0.00 | 0.00 | 28 | 0.221 | 0.137 / 0.070 | 0.007 | 20.0 |
| S1->S2 | 1 | sucesso | model_states | 33.5 | 6.68 | 0.155 | 0.00 | 0.00 | 28 | 0.111 | 0.133 / 0.071 | 0.006 | 20.0 |
| S3->S1 | 1 | sucesso | model_states | 69.7 | 16.39 | 0.282 | 0.00 | 0.00 | 63 | 0.094 | 0.170 / 0.066 | 0.006 | 20.0 |
| S3->S4 | 1 | sucesso | model_states | 32.0 | 6.39 | 0.093 | 0.00 | 0.00 | 27 | 0.078 | 0.139 / 0.076 | 0.007 | 20.0 |
| S3->S2 | 1 | sucesso | model_states | 70.0 | 16.49 | 0.336 | 0.00 | 0.00 | 64 | 0.204 | 0.343 / 0.105 | 0.006 | 20.0 |
| S4->S3 | 1 | sucesso | model_states | 32.7 | 6.59 | 0.108 | 0.00 | 0.00 | 27 | 0.058 | 0.191 / 0.088 | 0.006 | 20.0 |
| S4->S1 | 1 | sucesso | model_states | 69.2 | 16.33 | 0.480 | 0.00 | 0.00 | 63 | 0.123 | 0.396 / 0.149 | 0.006 | 20.0 |
| S2->S4 | 1 | sucesso | model_states | 71.3 | 16.60 | 0.315 | 0.00 | 0.00 | 65 | 0.128 | 0.278 / 0.131 | 0.007 | 20.0 |
| S1->S3 | 1 | sucesso | model_states | 58.5 | 13.24 | 0.223 | 0.00 | 0.00 | 52 | 0.222 | 0.467 / 0.185 | 0.006 | 20.0 |
| S2->S3 | 1 | sucesso | model_states | 70.1 | 16.31 | 0.305 | 0.00 | 0.00 | 64 | 0.053 | 0.268 / 0.089 | 0.007 | 20.0 |
| S1->S3 | 2 | sucesso | model_states | 58.2 | 13.12 | 0.134 | 0.00 | 0.00 | 52 | 0.134 | 0.320 / 0.098 | 0.006 | 20.0 |
| S4->S2 | 2 | falha | model_states | 90.0 | 10.65 | 0.851 | 1.41 | 0.00 | 61 | 5.209 | 1.470 / 0.377 | 0.012 | 16.6 |
| S2->S3 | 2 | sucesso | model_states | 70.6 | 16.38 | 0.302 | 0.00 | 0.00 | 64 | 0.028 | 0.314 / 0.106 | 0.006 | 20.0 |
| S2->S4 | 2 | sucesso | model_states | 72.3 | 16.84 | 0.346 | 0.00 | 0.00 | 66 | 0.132 | 0.468 / 0.169 | 0.006 | 20.0 |
| S3->S1 | 2 | sucesso | model_states | 70.8 | 16.70 | 0.424 | 0.00 | 0.00 | 64 | 0.140 | 0.415 / 0.153 | 0.006 | 20.0 |
| S1->S4 | 2 | sucesso | model_states | 70.6 | 16.41 | 0.287 | 0.00 | 0.00 | 64 | 0.115 | 0.390 / 0.160 | 0.006 | 20.0 |
| S3->S2 | 2 | sucesso | model_states | 69.5 | 16.38 | 0.316 | 0.00 | 0.00 | 63 | 0.116 | 0.383 / 0.139 | 0.007 | 20.0 |
| S3->S4 | 2 | sucesso | model_states | 32.3 | 6.48 | 0.100 | 0.00 | 0.00 | 27 | 0.034 | 0.177 / 0.083 | 0.006 | 20.0 |
| S1->S2 | 2 | sucesso | model_states | 33.5 | 6.70 | 0.159 | 0.00 | 0.00 | 28 | 0.083 | 0.154 / 0.072 | 0.006 | 20.0 |
| S4->S3 | 2 | sucesso | model_states | 32.6 | 6.56 | 0.104 | 0.00 | 0.00 | 27 | 0.036 | 0.172 / 0.086 | 0.006 | 20.0 |
| S4->S1 | 2 | sucesso | model_states | 69.8 | 16.44 | 0.481 | 0.00 | 0.00 | 63 | 0.157 | 0.434 / 0.153 | 0.006 | 20.0 |
| S2->S1 | 2 | sucesso | model_states | 33.5 | 6.62 | 0.194 | 0.00 | 0.00 | 28 | 0.159 | 0.159 / 0.071 | 0.007 | 20.0 |
| S3->S2 | 3 | sucesso | model_states | 69.6 | 16.40 | 0.316 | 0.00 | 0.00 | 63 | 0.129 | 0.311 / 0.143 | 0.006 | 20.0 |
| S1->S4 | 3 | sucesso | model_states | 70.0 | 16.27 | 0.248 | 0.00 | 0.00 | 64 | 0.126 | 0.335 / 0.163 | 0.006 | 20.0 |
| S2->S1 | 3 | sucesso | model_states | 33.5 | 6.64 | 0.177 | 0.00 | 0.00 | 28 | 0.165 | 0.142 / 0.072 | 0.007 | 20.0 |
| S4->S3 | 3 | sucesso | model_states | 32.4 | 6.57 | 0.099 | 0.00 | 0.00 | 27 | 0.034 | 0.171 / 0.083 | 0.006 | 20.0 |
| S2->S4 | 3 | sucesso | model_states | 70.9 | 16.46 | 0.210 | 0.00 | 0.00 | 64 | 0.162 | 0.209 / 0.097 | 0.007 | 20.0 |
| S4->S1 | 3 | sucesso | model_states | 69.0 | 16.24 | 0.315 | 0.00 | 0.00 | 63 | 0.122 | 0.231 / 0.101 | 0.007 | 20.0 |
| S3->S4 | 3 | sucesso | model_states | 32.3 | 6.51 | 0.098 | 0.00 | 0.00 | 27 | 0.020 | 0.170 / 0.083 | 0.006 | 20.0 |
| S3->S1 | 3 | sucesso | model_states | 69.6 | 16.40 | 0.270 | 0.00 | 0.00 | 63 | 0.091 | 0.188 / 0.062 | 0.006 | 20.0 |
| S1->S2 | 3 | sucesso | model_states | 33.7 | 6.69 | 0.164 | 0.00 | 0.00 | 28 | 0.154 | 0.168 / 0.093 | 0.006 | 20.0 |
| S2->S3 | 3 | sucesso | model_states | 71.0 | 16.45 | 0.348 | 0.00 | 0.00 | 65 | 0.095 | 0.280 / 0.121 | 0.007 | 20.0 |
| S4->S2 | 3 | falha | model_states | 127.5 | 16.09 | 0.731 | 4.47 | 0.00 | 99 | 6.160 | 0.981 / 0.183 | 0.015 | 18.0 |
| S1->S3 | 3 | sucesso | model_states | 59.1 | 13.41 | 0.373 | 0.00 | 0.00 | 53 | 0.342 | 0.693 / 0.239 | 0.007 | 20.0 |
| S2->S3 | 4 | sucesso | model_states | 70.6 | 16.39 | 0.424 | 0.00 | 0.00 | 64 | 0.055 | 0.290 / 0.119 | 0.007 | 20.0 |
| S4->S1 | 4 | sucesso | model_states | 69.3 | 16.33 | 0.461 | 0.00 | 0.00 | 63 | 0.149 | 0.419 / 0.146 | 0.006 | 20.0 |
| S4->S3 | 4 | sucesso | model_states | 32.3 | 6.47 | 0.121 | 0.00 | 0.00 | 27 | 0.056 | 0.099 / 0.069 | 0.006 | 20.0 |
| S3->S2 | 4 | sucesso | model_states | 69.6 | 16.37 | 0.316 | 0.00 | 0.00 | 63 | 0.126 | 0.417 / 0.134 | 0.006 | 20.0 |
| S2->S4 | 4 | sucesso | model_states | 70.8 | 16.45 | 0.261 | 0.00 | 0.00 | 64 | 0.118 | 0.232 / 0.119 | 0.006 | 20.0 |
| S3->S1 | 4 | sucesso | model_states | 71.0 | 16.73 | 0.391 | 0.00 | 0.00 | 65 | 0.119 | 0.329 / 0.147 | 0.007 | 20.0 |
| S4->S2 | 4 | falha | model_states | 82.6 | 10.16 | 0.893 | 1.27 | 0.00 | 52 | 5.614 | 1.520 / 0.429 | 0.015 | 16.9 |
| S1->S4 | 4 | sucesso | model_states | 70.6 | 16.39 | 0.355 | 0.00 | 0.00 | 64 | 0.182 | 0.452 / 0.159 | 0.006 | 20.0 |
| S2->S1 | 4 | sucesso | model_states | 33.3 | 6.56 | 0.111 | 0.00 | 0.00 | 28 | 0.188 | 0.101 / 0.051 | 0.007 | 20.0 |
| S1->S3 | 4 | sucesso | model_states | 58.6 | 13.20 | 0.218 | 0.00 | 0.00 | 53 | 0.215 | 0.458 / 0.177 | 0.006 | 20.0 |
| S1->S2 | 4 | sucesso | model_states | 33.7 | 6.67 | 0.139 | 0.00 | 0.00 | 28 | 0.151 | 0.141 / 0.077 | 0.006 | 20.0 |
| S3->S4 | 4 | sucesso | model_states | 32.2 | 6.46 | 0.087 | 0.00 | 0.00 | 27 | 0.031 | 0.183 / 0.098 | 0.007 | 20.0 |

## Por par

Medias sobre as execucoes com sucesso (tempo, distancia, afastamento, contramao);
o erro AMCL e a media dos maximos de todas as execucoes do par.

| Par | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Erro AMCL max. (m) |
|---|---|---|---|---|---|---|
| S4->S2 | 1 de 4 | 105.2 | 16.61 | 1.049 | 0.91 | 1.295 |
| S1->S4 | 4 de 4 | 70.4 | 16.36 | 0.284 | 0.00 | 0.400 |
| S2->S1 | 4 de 4 | 33.5 | 6.62 | 0.166 | 0.00 | 0.135 |
| S1->S2 | 4 de 4 | 33.6 | 6.69 | 0.154 | 0.00 | 0.149 |
| S3->S1 | 4 de 4 | 70.3 | 16.55 | 0.342 | 0.00 | 0.275 |
| S3->S4 | 4 de 4 | 32.2 | 6.46 | 0.095 | 0.00 | 0.167 |
| S3->S2 | 4 de 4 | 69.7 | 16.41 | 0.321 | 0.00 | 0.364 |
| S4->S3 | 4 de 4 | 32.5 | 6.55 | 0.108 | 0.00 | 0.159 |
| S4->S1 | 4 de 4 | 69.3 | 16.34 | 0.434 | 0.00 | 0.370 |
| S2->S4 | 4 de 4 | 71.3 | 16.59 | 0.283 | 0.00 | 0.297 |
| S1->S3 | 4 de 4 | 58.6 | 13.24 | 0.237 | 0.00 | 0.484 |
| S2->S3 | 4 de 4 | 70.6 | 16.38 | 0.345 | 0.00 | 0.288 |
