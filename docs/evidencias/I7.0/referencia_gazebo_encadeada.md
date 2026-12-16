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

Execucoes: `experiments/results/ref_gazebo_i70/encadeada` (encadeada: um lancamento para todas as navegacoes, robo parte de onde parou).

| Par | Rep. | Resultado | Fonte da pose | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Contramao do 1o plano (m) | Planos | Erro final (m) | Erro AMCL max. / medio (m) | /odom - verdade max. (m) | /cmd_vel (Hz) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1->S3 | 1 | sucesso | odom | 59.0 | 13.37 | 0.338 | 0.00 | 0.00 | 53 | 0.312 | 0.638 / 0.220 | - | 20.0 |
| S3->S1 | 1 | sucesso | odom | 59.1 | 13.50 | 0.155 | 7.71 | 7.70 | 54 | 0.140 | 0.459 / 0.144 | - | 20.0 |
| S1->S3 | 2 | sucesso | odom | 58.1 | 13.35 | 0.149 | 0.00 | 0.00 | 53 | 0.145 | 0.383 / 0.119 | - | 20.0 |
| S3->S1 | 2 | sucesso | odom | 58.1 | 13.33 | 0.139 | 7.71 | 7.70 | 53 | 0.128 | 0.413 / 0.151 | - | 20.0 |
| S1->S3 | 3 | sucesso | odom | 58.1 | 13.38 | 0.208 | 0.00 | 0.00 | 53 | 0.205 | 0.558 / 0.245 | - | 20.0 |
| S3->S1 | 3 | sucesso | odom | 58.9 | 13.47 | 0.224 | 7.69 | 7.70 | 54 | 0.216 | 0.548 / 0.166 | - | 20.0 |
| S2->S4 | 1 | sucesso | odom | 58.7 | 13.05 | 0.434 | 7.72 | 7.70 | 53 | 0.145 | 0.437 / 0.220 | - | 20.0 |
| S4->S2 | 1 | falha | odom | 104.5 | 14.49 | 0.911 | 3.33 | 0.00 | 77 | 5.761 | 1.484 / 0.368 | - | 17.4 |
| S2->S4 | 2 | falha | odom | 35.0 | 0.64 | 0.000 | 0.32 | nan | 0 | nan | 1.480 / 1.456 | - | 6.2 |
| S4->S2 | 2 | falha | odom | 25.9 | 0.33 | 0.000 | 0.31 | nan | 0 | nan | 1.498 / 1.479 | - | 5.2 |
| S2->S4 | 3 | falha | odom | 35.0 | 0.64 | 0.000 | 0.00 | nan | 0 | nan | 1.503 / 1.488 | - | 6.1 |
| S4->S2 | 3 | falha | odom | 25.9 | 0.34 | 0.000 | 0.32 | nan | 0 | nan | 1.492 / 1.480 | - | 5.3 |

## Por par

Medias sobre as execucoes com sucesso (tempo, distancia, afastamento, contramao);
o erro AMCL e a media dos maximos de todas as execucoes do par.

| Par | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Erro AMCL max. (m) |
|---|---|---|---|---|---|---|
| S1->S3 | 3 de 3 | 58.4 | 13.37 | 0.232 | 0.00 | 0.527 |
| S3->S1 | 3 de 3 | 58.7 | 13.43 | 0.173 | 7.70 | 0.474 |
| S2->S4 | 1 de 3 | 58.7 | 13.05 | 0.434 | 7.72 | 1.140 |
| S4->S2 | 0 de 3 | - | - | - | - | 1.491 |
