# Navegacoes com o DirectionalCritic (I7.1)

Gerado por `experiments/scripts/gazebo_critic_i71_resumo.py`. Uma navegacao por lancamento
(`gazebo_critic_i71.sh`), Smac original (campo do planejador desligado), MPPI da referencia do I7.0
com o DirectionalCritic depois do CostCritic. Pose verdadeira (`/gazebo/model_states`).

## Comportamento e tempo do ciclo

| Execucao | Par | Critico | Resultado | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao (m) | Erro final (m) | Erro AMCL max. (m) | /cmd_vel (Hz) | Maior intervalo do /cmd_vel (s) | Avisos "Control loop missed" | Score do critico (ms, medio / max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| referencia I7.0 rep 1 | S1->S3 | ausente | sucesso | 58.6 | 13.23 | 0.253 | 0.00 | 0.250 | 0.556 | 20.0 | 0.053 | - | - |
| referencia I7.0 rep 1 | S3->S1 | ausente | sucesso | 58.2 | 13.15 | 0.097 | 7.69 | 0.096 | 0.377 | 20.0 | 0.050 | - | - |
| referencia I7.0 rep 2 | S1->S3 | ausente | sucesso | 58.0 | 13.04 | 0.126 | 0.00 | 0.147 | 0.253 | 20.0 | 0.050 | - | - |
| referencia I7.0 rep 2 | S3->S1 | ausente | sucesso | 58.4 | 13.16 | 0.119 | 7.71 | 0.107 | 0.384 | 20.0 | 0.051 | - | - |
| referencia I7.0 rep 3 | S1->S3 | ausente | sucesso | 58.0 | 13.09 | 0.116 | 0.00 | 0.115 | 0.303 | 20.0 | 0.051 | - | - |
| referencia I7.0 rep 3 | S3->S1 | ausente | sucesso | 58.5 | 13.20 | 0.147 | 7.70 | 0.146 | 0.447 | 20.0 | 0.050 | - | - |
| desligado | S1->S3 | desligado | sucesso | 59.0 | 13.29 | 0.271 | 0.00 | 0.250 | 0.543 | 20.0 | 0.051 | 0 | - |
| ligado | S1->S3 | ligado, peso 1 | sucesso | 58.2 | 13.12 | 0.162 | 0.00 | 0.161 | 0.396 | 20.0 | 0.050 | 0 | 3.39 / 17.02 (1000 ciclos) |
| ligado_sondas | S1->S3 | ligado, peso 1, com sondas | sucesso | 58.2 | 13.14 | 0.133 | 0.00 | 0.133 | 0.365 | 20.0 | 0.051 | 0 | 3.42 / 10.50 (1000 ciclos) |
| ligado_sondas | S3->S1 | ligado, peso 1, com sondas | sucesso | 58.1 | 13.10 | 0.071 | 7.71 | 0.070 | 0.282 | 20.0 | 0.051 | 1 | 3.10 / 7.92 (1000 ciclos) |

## Magnitude de cada critico por ciclo (execucoes ligado_sondas)

Por ciclo, o incremento que cada critico somou ao custo das 2000 trajetorias amostradas: media,
desvio (o que pesa no softmax de temperatura 0,3, que usa custo menos o minimo) e faixa p05-p95.
Tipico = mediana sobre os ciclos; max. = maior ciclo. Tempo: relogio entre as sondas.
Corredor A: x 3.0-11.0, y 0.1-1.5, mao unica para leste (S1->S3 a favor, S3->S1 contra). A pose
do ciclo e `data.state.pose` (frame odom = pose do mundo no Gazebo). DirectionalCritic com peso 1 e
potencia 1.

### S1->S3, dentro do corredor A

Ciclos: 617.

| Critico | Media tipica | Media max. | Desvio tipico | Desvio max. | Faixa p05-p95 tipica | Faixa p05-p95 max. | Ciclos com desvio > 0 | Tempo (ms, mediana / max) |
|---|---|---|---|---|---|---|---|---|
| ConstraintCritic | 0.06186 | 0.06186 | 0.04338 | 0.04338 | 0.1386 | 0.1386 | 100% | 0.885 / 1.268 |
| CostCritic | 0.0001779 | 0.001352 | 0.002356 | 0.008573 | 0 | 0 | 100% | 1.116 / 1.856 |
| DirectionalCritic | 0.0549 | 0.0583 | 0.02793 | 0.02852 | 0.09001 | 0.09242 | 100% | 4.184 / 10.510 |
| GoalCritic | 0 | 5.158 | 0 | 0.2157 | 0 | 0.7008 | 11% | 0.000 / 2.875 |
| GoalAngleCritic | 0 | 0 | 0 | 0 | 0 | 0 | 0% | 0.000 / 0.023 |
| PathAlignCritic | 0.6233 | 0.8903 | 0.2787 | 0.3479 | 0.857 | 1.134 | 100% | 0.677 / 1.620 |
| PathFollowCritic | 2.731 | 2.873 | 0.3653 | 0.3656 | 1.204 | 1.213 | 89% | 0.091 / 0.253 |
| PathAngleCritic | 0 | 0 | 0 | 0 | 0 | 0 | 0% | 0.001 / 0.026 |
| PreferForwardCritic | 0.1257 | 0.1285 | 0.06857 | 0.0694 | 0.2238 | 0.2247 | 100% | 0.041 / 0.177 |

Tempo de todos os criticos por ciclo (soma entre as sondas): mediana 7.09 ms, p95 9.15 ms, max 15.20 ms.

### S1->S3, fora do corredor A

Ciclos: 448.

| Critico | Media tipica | Media max. | Desvio tipico | Desvio max. | Faixa p05-p95 tipica | Faixa p05-p95 max. | Ciclos com desvio > 0 | Tempo (ms, mediana / max) |
|---|---|---|---|---|---|---|---|---|
| ConstraintCritic | 0.06186 | 0.06186 | 0.04338 | 0.04338 | 0.1386 | 0.1387 | 100% | 0.968 / 1.810 |
| CostCritic | 1.071e-05 | 0.004241 | 0.0003454 | 0.01707 | 0 | 0.03857 | 64% | 1.116 / 2.113 |
| DirectionalCritic | 0 | 0.0482 | 0 | 0.02495 | 0 | 0.08056 | 24% | 1.825 / 9.070 |
| GoalCritic | 0 | 5.158 | 0 | 0.2156 | 0 | 0.7011 | 38% | 0.001 / 2.851 |
| GoalAngleCritic | 0 | 8.942 | 0 | 0.2619 | 0 | 0.869 | 17% | 0.000 / 0.323 |
| PathAlignCritic | 0.5901 | 0.9571 | 0.275 | 0.3237 | 0.8421 | 1.007 | 73% | 0.696 / 1.917 |
| PathFollowCritic | 2.67 | 2.873 | 0.3651 | 0.3666 | 1.201 | 1.21 | 62% | 0.093 / 0.356 |
| PathAngleCritic | 0 | 0 | 0 | 0 | 0 | 0 | 0% | 0.001 / 0.008 |
| PreferForwardCritic | 0.1257 | 1.101 | 0.06857 | 0.2131 | 0.2238 | 0.6943 | 83% | 0.043 / 0.130 |

Tempo de todos os criticos por ciclo (soma entre as sondas): mediana 5.40 ms, p95 7.52 ms, max 13.83 ms.

### S3->S1, dentro do corredor A

Ciclos: 617.

| Critico | Media tipica | Media max. | Desvio tipico | Desvio max. | Faixa p05-p95 tipica | Faixa p05-p95 max. | Ciclos com desvio > 0 | Tempo (ms, mediana / max) |
|---|---|---|---|---|---|---|---|---|
| ConstraintCritic | 0.05933 | 0.06186 | 0.04245 | 0.04338 | 0.1361 | 0.1388 | 100% | 0.747 / 1.478 |
| CostCritic | 0 | 8.357e-05 | 0 | 0.00137 | 0 | 0 | 44% | 0.945 / 2.176 |
| DirectionalCritic | 1.441 | 1.475 | 0.1344 | 0.1382 | 0.4404 | 0.4561 | 100% | 3.799 / 7.931 |
| GoalCritic | 0 | 5.304 | 0 | 0.2157 | 0 | 0.6995 | 30% | 0.000 / 1.770 |
| GoalAngleCritic | 0 | 0 | 0 | 0 | 0 | 0 | 0% | 0.000 / 0.025 |
| PathAlignCritic | 0.5945 | 0.9351 | 0.28 | 0.3512 | 0.863 | 1.141 | 73% | 0.650 / 1.290 |
| PathFollowCritic | 2.687 | 2.872 | 0.365 | 0.3656 | 1.199 | 1.207 | 70% | 0.087 / 0.193 |
| PathAngleCritic | 0 | 0 | 0 | 0 | 0 | 0 | 0% | 0.001 / 0.020 |
| PreferForwardCritic | 0.1318 | 0.259 | 0.07037 | 0.1014 | 0.2275 | 0.3314 | 100% | 0.039 / 0.090 |

Tempo de todos os criticos por ciclo (soma entre as sondas): mediana 6.53 ms, p95 8.31 ms, max 12.52 ms.

### S3->S1, fora do corredor A

Ciclos: 445.

| Critico | Media tipica | Media max. | Desvio tipico | Desvio max. | Faixa p05-p95 tipica | Faixa p05-p95 max. | Ciclos com desvio > 0 | Tempo (ms, mediana / max) |
|---|---|---|---|---|---|---|---|---|
| ConstraintCritic | 0.06102 | 0.06186 | 0.04306 | 0.04338 | 0.1381 | 0.1387 | 100% | 0.839 / 1.993 |
| CostCritic | 0 | 4.929e-05 | 0 | 0.001044 | 0 | 0 | 7% | 1.013 / 2.060 |
| DirectionalCritic | 0 | 1.283 | 0 | 0.1479 | 0 | 0.4923 | 23% | 1.671 / 4.296 |
| GoalCritic | 0.8546 | 5.164 | 0.1165 | 0.2157 | 0.3752 | 0.7005 | 57% | 1.343 / 3.709 |
| GoalAngleCritic | 0 | 8.869 | 0 | 0.2619 | 0 | 0.869 | 17% | 0.000 / 0.372 |
| PathAlignCritic | 0.5835 | 0.9298 | 0.2765 | 0.3279 | 0.8459 | 1.021 | 74% | 0.675 / 1.862 |
| PathFollowCritic | 0 | 2.868 | 0 | 0.3666 | 0 | 1.209 | 43% | 0.001 / 0.263 |
| PathAngleCritic | 0 | 0 | 0 | 0 | 0 | 0 | 0% | 0.001 / 0.008 |
| PreferForwardCritic | 0.1261 | 1.101 | 0.0687 | 0.2131 | 0.2238 | 0.6943 | 83% | 0.039 / 0.123 |

Tempo de todos os criticos por ciclo (soma entre as sondas): mediana 5.26 ms, p95 6.86 ms, max 9.03 ms.
