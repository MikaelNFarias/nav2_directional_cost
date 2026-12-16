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

Execucoes: `experiments/results/E8/orig_critico` (E8, Smac original + MPPI com critico).

| Par | Rep. | Resultado | Fonte da pose | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Contramao do 1o plano (m) | Planos | Erro final (m) | Erro AMCL max. / medio (m) | /odom - verdade max. (m) | /cmd_vel (Hz) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1->S2 | 1 | sucesso | model_states | 33.7 | 6.70 | 0.154 | 0.00 | 0.00 | 28 | 0.128 | 0.166 / 0.084 | 0.006 | 20.0 |
| S4->S2 | 1 | falha | model_states | 70.0 | 9.38 | 0.684 | 0.89 | 0.00 | 41 | 5.747 | 1.506 / 0.431 | 0.008 | 15.5 |
| S2->S4 | 1 | falha | model_states | 122.5 | 15.62 | 1.486 | 8.11 | 7.70 | 92 | 7.920 | 1.829 / 0.619 | 0.008 | 18.3 |
| S2->S1 | 1 | sucesso | model_states | 33.4 | 6.60 | 0.148 | 0.00 | 0.00 | 28 | 0.167 | 0.140 / 0.065 | 0.007 | 20.0 |
| S1->S4 | 1 | sucesso | model_states | 73.4 | 16.06 | 0.226 | 0.00 | 3.57 | 67 | 0.144 | 0.180 / 0.092 | 0.007 | 20.0 |
| S4->S3 | 1 | sucesso | model_states | 32.6 | 6.55 | 0.096 | 0.00 | 0.00 | 27 | 0.031 | 0.146 / 0.073 | 0.007 | 20.0 |
| S3->S1 | 1 | sucesso | model_states | 73.8 | 13.19 | 0.133 | 7.70 | 7.70 | 67 | 0.132 | 0.395 / 0.129 | 0.007 | 20.0 |
| S4->S1 | 1 | sucesso | model_states | 74.7 | 16.24 | 0.374 | 0.00 | 4.68 | 68 | 0.162 | 0.417 / 0.135 | 0.006 | 20.0 |
| S3->S4 | 1 | sucesso | model_states | 32.5 | 6.52 | 0.079 | 0.00 | 0.00 | 27 | 0.056 | 0.219 / 0.104 | 0.007 | 20.0 |
| S3->S2 | 1 | sucesso | model_states | 68.6 | 16.07 | 0.264 | 0.00 | 2.62 | 62 | 0.138 | 0.245 / 0.106 | 0.006 | 20.0 |
| S2->S3 | 1 | sucesso | model_states | 69.5 | 16.03 | 0.333 | 0.00 | 3.47 | 63 | 0.083 | 0.313 / 0.113 | 0.007 | 20.0 |
| S1->S3 | 1 | sucesso | model_states | 58.8 | 13.27 | 0.257 | 0.00 | 0.00 | 53 | 0.249 | 0.589 / 0.275 | 0.007 | 20.0 |
| S2->S3 | 2 | sucesso | model_states | 69.6 | 16.08 | 0.338 | 0.00 | 3.47 | 63 | 0.069 | 0.307 / 0.103 | 0.007 | 20.0 |
| S3->S4 | 2 | sucesso | model_states | 32.3 | 6.49 | 0.105 | 0.00 | 0.00 | 27 | 0.014 | 0.184 / 0.087 | 0.007 | 20.0 |
| S2->S1 | 2 | sucesso | model_states | 33.5 | 6.62 | 0.133 | 0.00 | 0.00 | 28 | 0.142 | 0.099 / 0.054 | 0.006 | 20.0 |
| S1->S3 | 2 | sucesso | model_states | 58.7 | 13.26 | 0.255 | 0.00 | 0.00 | 53 | 0.241 | 0.529 / 0.181 | 0.007 | 20.0 |
| S3->S2 | 2 | sucesso | model_states | 68.9 | 16.18 | 0.292 | 0.00 | 2.62 | 63 | 0.194 | 0.361 / 0.125 | 0.006 | 20.0 |
| S1->S4 | 2 | sucesso | model_states | 74.0 | 16.12 | 0.317 | 0.00 | 3.57 | 68 | 0.103 | 0.377 / 0.156 | 0.007 | 20.0 |
| S4->S1 | 2 | sucesso | model_states | 74.0 | 16.14 | 0.299 | 0.00 | 4.68 | 68 | 0.092 | 0.220 / 0.101 | 0.007 | 20.0 |
| S1->S2 | 2 | sucesso | model_states | 33.5 | 6.67 | 0.178 | 0.00 | 0.00 | 28 | 0.139 | 0.171 / 0.085 | 0.006 | 20.0 |
| S2->S4 | 2 | sucesso | model_states | 194.8 | 22.97 | 0.682 | 12.29 | 7.70 | 171 | 0.372 | 0.847 / 0.359 | 0.006 | 19.3 |
| S4->S2 | 2 | sucesso | model_states | 151.2 | 21.03 | 0.392 | 3.50 | 0.00 | 140 | 0.277 | 0.647 / 0.148 | 0.011 | 20.0 |
| S4->S3 | 2 | sucesso | model_states | 32.4 | 6.49 | 0.153 | 0.00 | 0.00 | 27 | 0.042 | 0.130 / 0.075 | 0.006 | 20.0 |
| S3->S1 | 2 | sucesso | model_states | 74.3 | 13.19 | 0.135 | 7.71 | 7.70 | 68 | 0.134 | 0.380 / 0.129 | 0.006 | 20.0 |
| S4->S2 | 3 | sucesso | model_states | 105.5 | 18.13 | 0.276 | 2.43 | 0.00 | 97 | 0.102 | 0.399 / 0.123 | 0.009 | 20.0 |
| S2->S1 | 3 | sucesso | model_states | 33.3 | 6.62 | 0.157 | 0.00 | 0.00 | 28 | 0.197 | 0.138 / 0.069 | 0.006 | 20.0 |
| S3->S4 | 3 | sucesso | model_states | 32.0 | 6.44 | 0.101 | 0.00 | 0.00 | 27 | 0.048 | 0.145 / 0.071 | 0.006 | 20.0 |
| S2->S4 | 3 | sucesso | model_states | 81.0 | 13.45 | 0.368 | 7.77 | 7.70 | 74 | 0.346 | 0.686 / 0.272 | 0.007 | 20.0 |
| S3->S2 | 3 | sucesso | model_states | 68.4 | 16.02 | 0.231 | 0.00 | 2.62 | 62 | 0.132 | 0.207 / 0.078 | 0.006 | 20.0 |
| S4->S3 | 3 | sucesso | model_states | 32.3 | 6.50 | 0.090 | 0.00 | 0.00 | 27 | 0.034 | 0.142 / 0.079 | 0.006 | 20.0 |
| S1->S3 | 3 | sucesso | model_states | 58.0 | 13.06 | 0.112 | 0.00 | 0.00 | 52 | 0.094 | 0.318 / 0.107 | 0.006 | 20.0 |
| S4->S1 | 3 | sucesso | model_states | 73.8 | 16.12 | 0.254 | 0.00 | 4.68 | 67 | 0.066 | 0.209 / 0.091 | 0.007 | 20.0 |
| S3->S1 | 3 | sucesso | model_states | 72.3 | 13.02 | 0.083 | 7.69 | 7.70 | 66 | 0.064 | 0.139 / 0.051 | 0.006 | 20.0 |
| S1->S4 | 3 | sucesso | model_states | 72.9 | 16.14 | 0.311 | 0.00 | 3.57 | 67 | 0.129 | 0.321 / 0.129 | 0.006 | 20.0 |
| S1->S2 | 3 | sucesso | model_states | 33.5 | 6.71 | 0.146 | 0.00 | 0.00 | 28 | 0.116 | 0.170 / 0.082 | 0.007 | 20.0 |
| S2->S3 | 3 | sucesso | model_states | 69.3 | 16.00 | 0.333 | 0.00 | 3.47 | 63 | 0.020 | 0.250 / 0.101 | 0.006 | 20.0 |
| S1->S4 | 4 | sucesso | model_states | 73.7 | 16.18 | 0.350 | 0.00 | 3.57 | 67 | 0.060 | 0.355 / 0.163 | 0.007 | 20.0 |
| S4->S2 | 4 | sucesso | model_states | 72.0 | 13.27 | 0.177 | 0.00 | 0.00 | 65 | 0.087 | 0.282 / 0.102 | 0.009 | 20.0 |
| S4->S1 | 4 | sucesso | model_states | 73.8 | 16.12 | 0.307 | 0.00 | 4.68 | 67 | 0.082 | 0.230 / 0.104 | 0.006 | 20.0 |
| S1->S2 | 4 | sucesso | model_states | 33.3 | 6.65 | 0.152 | 0.00 | 0.00 | 28 | 0.121 | 0.136 / 0.066 | 0.006 | 20.0 |
| S3->S4 | 4 | sucesso | model_states | 32.1 | 6.46 | 0.087 | 0.00 | 0.00 | 27 | 0.052 | 0.137 / 0.076 | 0.006 | 20.0 |
| S3->S2 | 4 | sucesso | model_states | 68.6 | 16.10 | 0.226 | 0.00 | 2.62 | 62 | 0.125 | 0.275 / 0.105 | 0.006 | 20.0 |
| S4->S3 | 4 | sucesso | model_states | 32.9 | 6.64 | 0.107 | 0.00 | 0.00 | 28 | 0.101 | 0.210 / 0.102 | 0.007 | 20.0 |
| S2->S4 | 4 | sucesso | model_states | 76.6 | 13.30 | 0.282 | 7.75 | 7.70 | 70 | 0.278 | 0.405 / 0.160 | 0.006 | 20.0 |
| S2->S1 | 4 | sucesso | model_states | 33.4 | 6.64 | 0.156 | 0.00 | 0.00 | 28 | 0.146 | 0.132 / 0.058 | 0.006 | 20.0 |
| S1->S3 | 4 | sucesso | model_states | 58.2 | 13.13 | 0.164 | 0.00 | 0.00 | 52 | 0.164 | 0.378 / 0.131 | 0.007 | 20.0 |
| S3->S1 | 4 | sucesso | model_states | 74.1 | 13.18 | 0.115 | 7.70 | 7.70 | 68 | 0.114 | 0.316 / 0.138 | 0.007 | 20.0 |
| S2->S3 | 4 | sucesso | model_states | 69.1 | 15.95 | 0.269 | 0.00 | 3.47 | 63 | 0.026 | 0.182 / 0.077 | 0.007 | 20.0 |

## Por par

Medias sobre as execucoes com sucesso (tempo, distancia, afastamento, contramao);
o erro AMCL e a media dos maximos de todas as execucoes do par.

| Par | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Erro AMCL max. (m) |
|---|---|---|---|---|---|---|
| S1->S2 | 4 de 4 | 33.5 | 6.68 | 0.158 | 0.00 | 0.160 |
| S4->S2 | 3 de 4 | 109.6 | 17.48 | 0.282 | 1.98 | 0.709 |
| S2->S4 | 3 de 4 | 117.5 | 16.57 | 0.444 | 9.27 | 0.942 |
| S2->S1 | 4 de 4 | 33.4 | 6.62 | 0.149 | 0.00 | 0.127 |
| S1->S4 | 4 de 4 | 73.5 | 16.12 | 0.301 | 0.00 | 0.308 |
| S4->S3 | 4 de 4 | 32.5 | 6.55 | 0.111 | 0.00 | 0.157 |
| S3->S1 | 4 de 4 | 73.6 | 13.15 | 0.117 | 7.70 | 0.308 |
| S4->S1 | 4 de 4 | 74.1 | 16.16 | 0.309 | 0.00 | 0.269 |
| S3->S4 | 4 de 4 | 32.2 | 6.48 | 0.093 | 0.00 | 0.171 |
| S3->S2 | 4 de 4 | 68.6 | 16.09 | 0.253 | 0.00 | 0.272 |
| S2->S3 | 4 de 4 | 69.4 | 16.01 | 0.318 | 0.00 | 0.263 |
| S1->S3 | 4 de 4 | 58.4 | 13.18 | 0.197 | 0.00 | 0.454 |
