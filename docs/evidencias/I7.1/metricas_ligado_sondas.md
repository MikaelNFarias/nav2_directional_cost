# Navegacoes no Gazebo (I7.1)

Gerado por `experiments/scripts/gazebo_ref_metrics_i70.py` a partir dos rosbags de
`experiments/results/ref_gazebo_i70/<execucoes>/bags/`. Modo de navegacao completa, Smac 2D original (campo
desligado), controlador MPPI sem critico novo. Tempo de simulacao.

Trajeto = pose verdadeira do robo. Fonte `model_states`: estado do modelo no Gazebo
(`/gazebo/model_states`, gravado a partir de S3S1_2). Fonte `odom`: bags anteriores, sem o model_states;
usa o `/odom` do plugin de tracao do Gazebo, que da a pose do mundo (a coluna "/odom - verdade" confere
isso nas execucoes que tem as duas). Afastamento: maior distancia ao plano global vigente. Contramao:
metrica dos experimentos no campo do armazem. Erro AMCL: `/amcl_pose` contra a pose verdadeira (medida so
de localizacao).

Execucoes: `experiments/results/mppi_critic_i71/ligado_sondas` (ligado_sondas).

| Par | Rep. | Resultado | Fonte da pose | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Contramao do 1o plano (m) | Planos | Erro final (m) | Erro AMCL max. / medio (m) | /odom - verdade max. (m) | /cmd_vel (Hz) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1->S3 | 1 | sucesso | model_states | 58.2 | 13.14 | 0.133 | 0.00 | 0.00 | 52 | 0.133 | 0.365 / 0.129 | 0.006 | 20.0 |
| S3->S1 | 1 | sucesso | model_states | 58.1 | 13.10 | 0.071 | 7.71 | 7.70 | 52 | 0.070 | 0.282 / 0.078 | 0.006 | 20.0 |

## Por par

Medias sobre as execucoes com sucesso (tempo, distancia, afastamento, contramao);
o erro AMCL e a media dos maximos de todas as execucoes do par.

| Par | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | Erro AMCL max. (m) |
|---|---|---|---|---|---|---|
| S1->S3 | 1 de 1 | 58.2 | 13.14 | 0.133 | 0.00 | 0.365 |
| S3->S1 | 1 de 1 | 58.1 | 13.10 | 0.071 | 7.71 | 0.282 |
