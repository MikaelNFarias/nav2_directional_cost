#!/usr/bin/env bash
# I7.0: referencia no Gazebo, uma navegacao por lancamento (robo nascido na estacao de inicio).
# Para cada repeticao e cada par (S1S3, S3S1, S2S4, S4S2): sobe a simulacao no modo de
# navegacao completa (Smac original, campo desligado, MPPI), espera o Nav2 ativo, navega e
# grava o rosbag (gazebo_ref_i70.py --pair), e derruba a simulacao (SIGINT no ros2 launch,
# SIGTERM no grupo se nao encerrar em 60 s).
# Se o navegador nao enviar o objetivo em 180 s (travado no waitUntilNav2Active, diario P34),
# a simulacao e derrubada e relancada (ate 3 tentativas); os logs da tentativa travada ficam
# como *_travadoN.log. Execucoes ja presentes em runs.csv sao puladas.
# Antes de cada lancamento, `ros2 node list` confere se sobrou algum no de simulacao anterior;
# processos de simulacao que sobrarem sao encerrados pelo PID e registrados em
# logs/pre_<execucao>.log. Se um travamento acontecer sem nos sobrando, as tentativas seguintes
# passam a usar um ROS_DOMAIN_ID proprio por tentativa (80, 81, ...), registrado no mesmo log.
# Uso (da raiz do repositorio, workspace carregado):
#   bash experiments/scripts/gazebo_ref_isolada_i70.sh [saida] [repeticoes]
# Variaveis de ambiente (I7.1): PARES (padrao "S1S3 S3S1 S2S4 S4S2") e LAUNCH_EXTRA
# (argumentos a mais para o simulation.launch.py, ex. "mppi_directional:=true").
set -u
# controle de jobs: sem ele, o bash nao interativo lanca os processos em segundo plano com
# SIGINT ignorado e o ros2 launch nao encerra com kill -INT (diario P33)
set -m
OUT=${1:-experiments/results/ref_gazebo_i70/isolada}
REPS=${2:-3}
PARES=${PARES:-"S1S3 S3S1 S2S4 S4S2"}
LAUNCH_EXTRA=${LAUNCH_EXTRA:-}
mkdir -p "$OUT/logs"

# processos que pertencem a simulacao (um padrao por executavel)
PADROES=("gzserver" "gzclient" "component_container_isolated" "robot_state_publisher"
  "publish_stations.py" "field_visualizer" "spawn_entity.py" "ros2 launch directional_cost_bringup"
  "gazebo_ref_i70.py" "ros2 bag record")
DOMINIO_PROPRIO=0
PROXIMO_DOMINIO=80

confere_nos() {  # $1 = arquivo de log da checagem
  local pre="$1" nos pids p
  nos=$(ros2 node list --no-daemon --spin-time 3 2> /dev/null | sort)
  {
    echo "$(date '+%F %T') ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0}"
    if [ -z "$nos" ]; then echo "nenhum no no grafo"; else echo "nos no grafo:"; echo "$nos"; fi
    pids=""
    for p in "${PADROES[@]}"; do pids="$pids $(pgrep -f -- "$p" | tr '\n' ' ')"; done
    for p in $pids; do
      [ "$p" = "$$" ] && continue
      echo "encerrando sobra pid $p: $(ps -o cmd= -p "$p" | cut -c1-150)"
      kill -INT "$p" 2> /dev/null
    done
    sleep 3
    for p in $pids; do kill -0 "$p" 2> /dev/null && { echo "pid $p ainda vivo, SIGTERM"; kill -TERM "$p"; }; done
  } >> "$pre"
  [ -n "$nos" ]
}

derruba() {  # $1 = pid do ros2 launch
  kill -INT "$1"
  for _ in $(seq 1 60); do kill -0 "$1" 2> /dev/null || break; sleep 1; done
  if kill -0 "$1" 2> /dev/null; then
    echo "launch $1 nao encerrou com SIGINT em 60 s, enviando SIGTERM ao grupo"
    kill -TERM -- "-$1"
  fi
  wait "$1"
  for _ in $(seq 1 30); do pgrep -x gzserver > /dev/null || break; sleep 1; done
}

for rep in $(seq 1 "$REPS"); do
  for pair in $PARES; do
    run="${pair}_${rep}"
    if grep -q "^${run}," "$OUT/runs.csv" 2> /dev/null; then
      echo "${run}: ja executado, pulando"; continue
    fi
    for tent in 1 2 3; do
      log="$OUT/logs/sim_${run}.log"
      nav="$OUT/logs/nav_${run}.log"
      pre="$OUT/logs/pre_${run}.log"
      echo "--- tentativa ${tent}" >> "$pre"
      if [ "$DOMINIO_PROPRIO" = 1 ]; then
        export ROS_DOMAIN_ID=$PROXIMO_DOMINIO; PROXIMO_DOMINIO=$((PROXIMO_DOMINIO + 1))
      fi
      if confere_nos "$pre"; then sobrou=1; else sobrou=0; fi
      ros2 launch directional_cost_bringup simulation.launch.py headless:=true use_rviz:=false \
        start_station:="${pair:0:2}" $LAUNCH_EXTRA > "$log" 2>&1 &
      lpid=$!
      for _ in $(seq 1 90); do
        grep -q "lifecycle_manager_navigation.*Managed nodes are active" "$log" 2> /dev/null && break
        sleep 2
      done
      python3 -B experiments/scripts/gazebo_ref_i70.py --out "$OUT" --pair "$pair" --rep "$rep" \
        > "$nav" 2>&1 &
      npid=$!
      enviado=0
      for _ in $(seq 1 180); do
        grep -q "Navigating to goal" "$nav" && { enviado=1; break; }
        kill -0 "$npid" 2> /dev/null || break
        sleep 1
      done
      if [ "$enviado" = 0 ] && kill -0 "$npid" 2> /dev/null; then
        echo "${run}: objetivo nao enviado em 180 s (tentativa ${tent}, ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0}, sobras antes: ${sobrou}), relancando"
        echo "travou (sobras antes do lancamento: ${sobrou})" >> "$pre"
        if [ "$sobrou" = 0 ] && [ "$DOMINIO_PROPRIO" = 0 ]; then
          DOMINIO_PROPRIO=1
          echo "travamento sem nos sobrando: proximas tentativas com ROS_DOMAIN_ID proprio" | tee -a "$pre"
        fi
        kill -INT "$npid"; sleep 3; kill -0 "$npid" 2> /dev/null && kill -TERM "$npid"
        wait "$npid"
        derruba "$lpid"
        mv "$log" "$OUT/logs/sim_${run}_travado${tent}.log"
        mv "$nav" "$OUT/logs/nav_${run}_travado${tent}.log"
        continue
      fi
      # E8 (diario P38): se o container do Nav2 morre durante a navegacao (antes do SIGINT do
      # fim), o navegador espera ate o limite e trava no cancelamento. A execucao e encerrada,
      # registrada em quedas.csv, os logs e o bag ficam com o sufixo _queda<tentativa> e a
      # navegacao e relancada (dentro das 3 tentativas).
      caiu=0
      while kill -0 "$npid" 2> /dev/null; do
        if grep -q "process has died" "$log" 2> /dev/null; then caiu=1; break; fi
        sleep 1
      done
      if [ "$caiu" = 1 ]; then
        echo "${run}: o container do Nav2 morreu durante a navegacao (tentativa ${tent}), relancando"
        [ -f "$OUT/quedas.csv" ] || echo "run,tentativa,horario" > "$OUT/quedas.csv"
        echo "${run},${tent},$(date '+%F %T')" >> "$OUT/quedas.csv"
        kill -INT "$npid"; sleep 3; kill -0 "$npid" 2> /dev/null && kill -TERM "$npid"
        wait "$npid"
        derruba "$lpid"
        mv "$log" "$OUT/logs/sim_${run}_queda${tent}.log"
        mv "$nav" "$OUT/logs/nav_${run}_queda${tent}.log"
        [ -d "$OUT/bags/${run}" ] && mv "$OUT/bags/${run}" "$OUT/bags/${run}_queda${tent}"
        continue
      fi
      wait "$npid"
      grep -v "^\[INFO\]" "$nav"
      derruba "$lpid"
      break
    done
  done
done
