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

Execucoes: `experiments/results/E8/orig_sem` (E8, Smac original + MPPI sem critico).

| Par | Rep. | Resultado | Fonte da pose | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Contramao do 1o plano (m) | Planos | Erro final (m) | Erro AMCL max. / medio (m) | /odom - verdade max. (m) | /cmd_vel (Hz) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S3->S4 | 1 | sucesso | model_states | 32.4 | 6.53 | 0.101 | 0.00 | 0.00 | 27 | 0.052 | 0.231 / 0.103 | 0.006 | 20.0 |
| S2->S4 | 1 | sucesso | model_states | 63.2 | 13.42 | 0.245 | 7.80 | 7.70 | 57 | 0.233 | 0.466 / 0.164 | 0.007 | 20.0 |
| S1->S4 | 1 | sucesso | model_states | 68.2 | 15.75 | 0.301 | 3.61 | 3.57 | 62 | 0.114 | 0.172 / 0.081 | 0.007 | 20.0 |
| S4->S1 | 1 | sucesso | model_states | 67.8 | 15.89 | 0.266 | 4.63 | 4.68 | 62 | 0.085 | 0.291 / 0.130 | 0.007 | 20.0 |
| S3->S2 | 1 | sucesso | model_states | 68.2 | 15.97 | 0.256 | 0.41 | 2.62 | 62 | 0.156 | 0.354 / 0.142 | 0.007 | 20.0 |
| S1->S2 | 1 | sucesso | model_states | 33.3 | 6.66 | 0.141 | 0.00 | 0.00 | 28 | 0.141 | 0.168 / 0.077 | 0.007 | 20.0 |
| S3->S1 | 1 | sucesso | model_states | 58.2 | 13.05 | 0.102 | 7.71 | 7.70 | 52 | 0.099 | 0.222 / 0.073 | 0.007 | 20.0 |
| S4->S3 | 1 | sucesso | model_states | 32.3 | 6.46 | 0.092 | 0.00 | 0.00 | 27 | 0.078 | 0.065 / 0.048 | 0.006 | 20.0 |
| S1->S3 | 1 | sucesso | model_states | 58.5 | 13.18 | 0.196 | 0.00 | 0.00 | 52 | 0.196 | 0.445 / 0.147 | 0.006 | 20.0 |
| S2->S1 | 1 | sucesso | model_states | 33.4 | 6.59 | 0.130 | 0.00 | 0.00 | 28 | 0.195 | 0.100 / 0.057 | 0.006 | 20.0 |
| S4->S2 | 1 | falha | model_states | 125.1 | 16.71 | 0.959 | 4.41 | 0.00 | 94 | 5.359 | 1.308 / 0.303 | 0.012 | 17.9 |
| S2->S3 | 1 | sucesso | model_states | 69.2 | 15.98 | 0.358 | 0.36 | 3.47 | 63 | 0.059 | 0.315 / 0.140 | 0.006 | 20.0 |
| S2->S1 | 2 | sucesso | model_states | 33.3 | 6.60 | 0.127 | 0.00 | 0.00 | 28 | 0.153 | 0.128 / 0.066 | 0.007 | 20.0 |
| S2->S3 | 2 | sucesso | model_states | 69.3 | 16.03 | 0.555 | 0.34 | 3.47 | 63 | 0.090 | 0.534 / 0.198 | 0.006 | 20.0 |
| S3->S2 | 2 | sucesso | model_states | 68.3 | 16.03 | 0.192 | 0.26 | 2.62 | 62 | 0.177 | 0.269 / 0.096 | 0.006 | 20.0 |
| S2->S4 | 2 | sucesso | model_states | 121.9 | 21.49 | 0.503 | 11.64 | 7.70 | 113 | 0.414 | 0.721 / 0.274 | 0.008 | 20.0 |
| S1->S4 | 2 | sucesso | model_states | 68.6 | 15.88 | 0.364 | 3.52 | 3.57 | 62 | 0.099 | 0.392 / 0.157 | 0.007 | 20.0 |
| S1->S2 | 2 | sucesso | model_states | 33.3 | 6.64 | 0.138 | 0.00 | 0.00 | 28 | 0.139 | 0.152 / 0.067 | 0.006 | 20.0 |
| S3->S1 | 2 | sucesso | model_states | 58.0 | 13.10 | 0.117 | 7.71 | 7.70 | 52 | 0.097 | 0.293 / 0.098 | 0.007 | 20.0 |
| S4->S3 | 2 | sucesso | model_states | 32.4 | 6.51 | 0.131 | 0.00 | 0.00 | 27 | 0.028 | 0.101 / 0.071 | 0.006 | 20.0 |
| S4->S1 | 2 | sucesso | model_states | 67.8 | 15.86 | 0.317 | 4.58 | 4.68 | 61 | 0.031 | 0.262 / 0.091 | 0.007 | 20.0 |
| S1->S3 | 2 | sucesso | model_states | 58.5 | 13.20 | 0.212 | 0.00 | 0.00 | 53 | 0.210 | 0.395 / 0.134 | 0.007 | 20.0 |
| S3->S4 | 2 | sucesso | model_states | 32.2 | 6.44 | 0.080 | 0.00 | 0.00 | 27 | 0.032 | 0.157 / 0.072 | 0.006 | 20.0 |
| S4->S2 | 2 | falha | model_states | 74.1 | 9.47 | 0.955 | 1.56 | 0.00 | 45 | 6.617 | 1.475 / 0.499 | 0.011 | 15.7 |
| S1->S2 | 3 | sucesso | model_states | 33.5 | 6.69 | 0.156 | 0.00 | 0.00 | 28 | 0.164 | 0.182 / 0.084 | 0.006 | 20.0 |
| S2->S4 | 3 | sucesso | model_states | 78.2 | 14.51 | 0.452 | 8.25 | 7.70 | 72 | 0.341 | 0.648 / 0.313 | 0.006 | 20.0 |
| S2->S1 | 3 | sucesso | model_states | 33.6 | 6.63 | 0.146 | 0.00 | 0.00 | 28 | 0.136 | 0.143 / 0.070 | 0.007 | 20.0 |
| S4->S2 | 3 | falha | model_states | 93.4 | 10.77 | 0.570 | 1.38 | 0.00 | 65 | 5.200 | 1.513 / 0.411 | 0.007 | 16.8 |
| S4->S1 | 3 | sucesso | model_states | 67.8 | 15.93 | 0.305 | 4.55 | 4.68 | 62 | 0.024 | 0.228 / 0.109 | 0.006 | 20.0 |
| S1->S4 | 3 | sucesso | model_states | 68.2 | 15.80 | 0.285 | 3.67 | 3.57 | 62 | 0.098 | 0.225 / 0.098 | 0.006 | 20.0 |
| S3->S1 | 3 | sucesso | model_states | 57.9 | 13.05 | 0.092 | 7.71 | 7.70 | 52 | 0.096 | 0.181 / 0.062 | 0.006 | 20.0 |
| S4->S3 | 3 | sucesso | model_states | 32.3 | 6.51 | 0.091 | 0.00 | 0.00 | 27 | 0.040 | 0.095 / 0.062 | 0.006 | 20.0 |
| S1->S3 | 3 | sucesso | model_states | 58.2 | 13.08 | 0.152 | 0.00 | 0.00 | 52 | 0.151 | 0.363 / 0.156 | 0.006 | 20.0 |
| S3->S2 | 3 | sucesso | model_states | 68.0 | 15.93 | 0.215 | 0.38 | 2.62 | 62 | 0.176 | 0.257 / 0.076 | 0.007 | 20.0 |
| S3->S4 | 3 | sucesso | model_states | 32.4 | 6.53 | 0.075 | 0.00 | 0.00 | 27 | 0.052 | 0.237 / 0.110 | 0.007 | 20.0 |
| S2->S3 | 3 | sucesso | model_states | 69.2 | 15.99 | 0.563 | 0.40 | 3.47 | 63 | 0.067 | 0.563 / 0.195 | 0.006 | 20.0 |
| S2->S1 | 4 | sucesso | model_states | 33.4 | 6.58 | 0.144 | 0.00 | 0.00 | 28 | 0.154 | 0.120 / 0.061 | 0.007 | 20.0 |
| S3->S2 | 4 | sucesso | model_states | 68.6 | 16.19 | 0.283 | 0.30 | 2.62 | 62 | 0.202 | 0.317 / 0.147 | 0.007 | 20.0 |
| S1->S4 | 4 | sucesso | model_states | 68.2 | 15.76 | 0.293 | 3.58 | 3.57 | 62 | 0.074 | 0.196 / 0.094 | 0.007 | 20.0 |
| S2->S4 | 4 | sucesso | model_states | 134.1 | 21.49 | 0.520 | 11.67 | 7.70 | 123 | 0.322 | 0.805 / 0.280 | 0.016 | 20.0 |
| S3->S1 | 4 | sucesso | model_states | 58.0 | 13.09 | 0.088 | 7.70 | 7.70 | 52 | 0.086 | 0.251 / 0.100 | 0.007 | 20.0 |
| S3->S4 | 4 | sucesso | model_states | 32.1 | 6.43 | 0.085 | 0.00 | 0.00 | 27 | 0.052 | 0.136 / 0.076 | 0.006 | 20.0 |
| S1->S2 | 4 | sucesso | model_states | 33.4 | 6.66 | 0.156 | 0.00 | 0.00 | 28 | 0.118 | 0.133 / 0.062 | 0.007 | 20.0 |
| S1->S3 | 4 | sucesso | model_states | 58.4 | 13.18 | 0.182 | 0.00 | 0.00 | 52 | 0.182 | 0.394 / 0.170 | 0.006 | 20.0 |
| S4->S1 | 4 | sucesso | model_states | 67.9 | 15.98 | 0.364 | 4.60 | 4.68 | 62 | 0.081 | 0.313 / 0.101 | 0.007 | 20.0 |
| S4->S3 | 4 | sucesso | model_states | 32.6 | 6.55 | 0.089 | 0.00 | 0.00 | 27 | 0.047 | 0.165 / 0.086 | 0.007 | 20.0 |
| S2->S3 | 4 | sucesso | model_states | 69.2 | 15.96 | 0.296 | 0.32 | 3.47 | 63 | 0.069 | 0.259 / 0.099 | 0.006 | 20.0 |
| S4->S2 | 4 | sucesso | model_states | 74.9 | 13.61 | 0.196 | 0.00 | 0.00 | 68 | 0.146 | 0.429 / 0.143 | 0.006 | 20.0 |

## Por par

Medias sobre as execucoes com sucesso (tempo, distancia, afastamento, contramao);
o erro AMCL e a media dos maximos de todas as execucoes do par.

| Par | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Erro AMCL max. (m) |
|---|---|---|---|---|---|---|
| S3->S4 | 4 de 4 | 32.3 | 6.48 | 0.085 | 0.00 | 0.190 |
| S2->S4 | 4 de 4 | 99.3 | 17.73 | 0.430 | 9.84 | 0.660 |
| S1->S4 | 4 de 4 | 68.3 | 15.80 | 0.311 | 3.59 | 0.246 |
| S4->S1 | 4 de 4 | 67.8 | 15.91 | 0.313 | 4.59 | 0.274 |
| S3->S2 | 4 de 4 | 68.3 | 16.03 | 0.236 | 0.34 | 0.299 |
| S1->S2 | 4 de 4 | 33.4 | 6.67 | 0.148 | 0.00 | 0.159 |
| S3->S1 | 4 de 4 | 58.0 | 13.07 | 0.099 | 7.71 | 0.237 |
| S4->S3 | 4 de 4 | 32.4 | 6.51 | 0.101 | 0.00 | 0.106 |
| S1->S3 | 4 de 4 | 58.4 | 13.16 | 0.186 | 0.00 | 0.399 |
| S2->S1 | 4 de 4 | 33.4 | 6.60 | 0.136 | 0.00 | 0.123 |
| S4->S2 | 1 de 4 | 74.9 | 13.61 | 0.196 | 0.00 | 1.181 |
| S2->S3 | 4 de 4 | 69.2 | 15.99 | 0.443 | 0.36 | 0.418 |
