#!/usr/bin/env bash
# I7.1: navegacoes S1->S3 com o DirectionalCritic na configuracao (Smac original, campo do
# planejador desligado). Uma por lancamento, com gazebo_ref_isolada_i70.sh:
#   desligado      configuracao normal (DirectionalCritic com enabled = false)
#   ligado         mppi_directional:=true (peso 1): tempo do ciclo e avisos de laco atrasado
#   ligado_sondas  ligado e com as sondas CostProbe entre os criticos: magnitude de cada
#                  critico por ciclo (sondas.csv); separado porque as sondas tem custo proprio.
#                  S1->S3 (a favor da seta no corredor A) e S3->S1 (contramao no corredor A).
# Uso (da raiz do repositorio, workspace carregado): bash experiments/scripts/gazebo_critic_i71.sh
set -u
BASE=experiments/results/mppi_critic_i71
export PARES=S1S3
LAUNCH_EXTRA="" bash experiments/scripts/gazebo_ref_isolada_i70.sh "$BASE/desligado" 1
LAUNCH_EXTRA="mppi_directional:=true" bash experiments/scripts/gazebo_ref_isolada_i70.sh "$BASE/ligado" 1
for pair in S1S3 S3S1; do
  PARES=$pair LAUNCH_EXTRA="mppi_directional:=true mppi_probe_file:=$BASE/ligado_sondas/sondas_$pair.csv" \
    bash experiments/scripts/gazebo_ref_isolada_i70.sh "$BASE/ligado_sondas" 1
done
