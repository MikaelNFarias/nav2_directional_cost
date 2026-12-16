# Referencia no Gazebo (I7.0)

Gerado por `experiments/scripts/gazebo_ref_metrics_i70.py` a partir dos rosbags de
`experiments/results/ref_gazebo_i70/<execucoes>/bags/`. Modo de navegacao completa, Smac 2D original (campo
desligado), controlador MPPI sem critico novo. Tempo de simulacao.

Trajeto = pose verdadeira do robo. Fonte `model_states`: estado do modelo no Gazebo
(`/gazebo/model_states`, gravado a partir de S3S1_2). Fonte `odom`: bags anteriores, sem o model_states;
usa o `/odom` do plugin de tracao do Gazebo, que da a pose do mundo (a coluna "/odom - verdade" confere
isso nas execucoes que tem as duas). Afastamento: maior distancia ao plano global vigente. Contramao:
metrica dos experimentos no campo do armazem. Erro AMCL: `/amcl_pose` contra a pose verdadeira (medida so
de localizacao).

Execucoes: `experiments/results/ref_gazebo_i70/isolada` (isolada: um lancamento do Gazebo por navegacao, robo nascido na estacao de inicio).

| Par | Rep. | Resultado | Fonte da pose | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Contramao do 1o plano (m) | Planos | Erro final (m) | Erro AMCL max. / medio (m) | /odom - verdade max. (m) | /cmd_vel (Hz) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1->S3 | 1 | sucesso | odom | 58.6 | 13.23 | 0.253 | 0.00 | 0.00 | 53 | 0.250 | 0.556 / 0.218 | - | 20.0 |
| S3->S1 | 1 | sucesso | odom | 58.2 | 13.15 | 0.097 | 7.69 | 7.70 | 52 | 0.096 | 0.377 / 0.095 | - | 20.0 |
| S2->S4 | 1 | falha | odom | 152.4 | 18.52 | 0.728 | 10.61 | 7.70 | 122 | 5.579 | 1.558 / 0.448 | - | 18.0 |
| S4->S2 | 1 | falha | odom | 98.0 | 11.88 | 0.882 | 2.02 | 0.00 | 68 | 5.679 | 1.536 / 0.405 | - | 16.7 |
| S1->S3 | 2 | sucesso | odom | 58.0 | 13.04 | 0.126 | 0.00 | 0.00 | 52 | 0.147 | 0.253 / 0.128 | - | 20.0 |
| S3->S1 | 2 | sucesso | model_states | 58.4 | 13.16 | 0.119 | 7.71 | 7.70 | 52 | 0.107 | 0.384 / 0.135 | 0.006 | 20.0 |
| S2->S4 | 2 | sucesso | model_states | 62.4 | 13.17 | 0.140 | 7.76 | 7.70 | 56 | 0.072 | 0.279 / 0.112 | 0.006 | 20.0 |
| S4->S2 | 2 | falha | model_states | 83.0 | 11.62 | 0.775 | 2.22 | 0.00 | 54 | 5.864 | 1.858 / 0.493 | 0.012 | 16.2 |
| S1->S3 | 3 | sucesso | model_states | 58.0 | 13.09 | 0.116 | 0.00 | 0.00 | 52 | 0.115 | 0.303 / 0.111 | 0.007 | 20.0 |
| S3->S1 | 3 | sucesso | model_states | 58.5 | 13.20 | 0.147 | 7.70 | 7.70 | 53 | 0.146 | 0.447 / 0.174 | 0.006 | 20.0 |
| S2->S4 | 3 | sucesso | model_states | 76.1 | 14.19 | 0.426 | 8.13 | 7.70 | 70 | 0.239 | 0.595 / 0.262 | 0.007 | 20.0 |
| S4->S2 | 3 | falha | model_states | 71.0 | 9.67 | 0.571 | 1.60 | 0.00 | 42 | 6.375 | 1.482 / 0.424 | 0.014 | 15.5 |

## Por par

Medias sobre as execucoes com sucesso (tempo, distancia, afastamento, contramao);
o erro AMCL e a media dos maximos de todas as execucoes do par.

| Par | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Erro AMCL max. (m) |
|---|---|---|---|---|---|---|
| S1->S3 | 3 de 3 | 58.2 | 13.12 | 0.165 | 0.00 | 0.371 |
| S3->S1 | 3 de 3 | 58.4 | 13.17 | 0.121 | 7.70 | 0.403 |
| S2->S4 | 2 de 3 | 69.2 | 13.68 | 0.283 | 7.95 | 0.811 |
| S4->S2 | 0 de 3 | - | - | - | - | 1.625 |
