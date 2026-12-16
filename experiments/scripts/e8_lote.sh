#!/usr/bin/env bash
# E8: roda as execucoes de experiments/config/E8_ordem.csv (e8_prepara.py), uma por lancamento,
# na ordem do arquivo. Cada execucao chama gazebo_ref_isolada_i70.sh (conferencia de nos
# sobrando, relancamento se o objetivo nao sair em 180 s, rosbag com a pose verdadeira, /scan e
# os costmaps) com o par, a repeticao, o arquivo de parametros do E8 e os argumentos da
# configuracao. Saida: experiments/results/E8/<config>/.
# Retomavel: o gazebo_ref_isolada_i70.sh pula as execucoes que ja estao no runs.csv da
# configuracao; como a ordem cresce por repeticao, as repeticoes anteriores do mesmo par ja
# estao feitas quando uma e chamada. Progresso em experiments/results/E8/lote.log.
# Uso (da raiz do repositorio, workspace carregado): bash experiments/scripts/e8_lote.sh
set -u
ORDEM=experiments/config/E8_ordem.csv
PARAMS=$(realpath experiments/config/E8_nav2_params.yaml)
OUT=experiments/results/E8
mkdir -p "$OUT"
grep -v '^#' "$ORDEM" | tail -n +2 | while IFS=, read -r ordem config par rep extra; do
  if grep -q "^${par}_${rep}," "$OUT/$config/runs.csv" 2> /dev/null; then
    continue
  fi
  echo "$(date '+%F %T') ${ordem}/192 ${config} ${par} rep ${rep}" | tee -a "$OUT/lote.log"
  PARES=$par LAUNCH_EXTRA="params_file:=$PARAMS $extra" \
    bash experiments/scripts/gazebo_ref_isolada_i70.sh "$OUT/$config" "$rep" < /dev/null 2>&1 \
    | grep -v "ja executado" | tee -a "$OUT/lote.log"
done
echo "$(date '+%F %T') fim do lote" | tee -a "$OUT/lote.log"
