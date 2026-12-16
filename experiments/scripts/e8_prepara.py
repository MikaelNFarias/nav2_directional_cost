#!/usr/bin/env python3
"""E8: prepara o lote de navegacao completa 2 x 2 no Gazebo.

Grava:
- experiments/config/E8_nav2_params.yaml: copia de directional_cost_bringup/config/
  nav2_params_burger.yaml com uma unica mudanca, FollowPath.DirectionalCritic.cost_weight = 2,5
  (o critico continua com enabled = false no arquivo; e ligado pelo launch, mppi_directional);
- experiments/config/E8_ordem.csv: as 192 execucoes (4 configuracoes x 12 pares ordenados entre
  S1-S4 x 4 repeticoes) em ordem intercalada: repeticao por repeticao, as 48 combinacoes
  (configuracao, par) daquela repeticao sorteadas com semente fixa. Assim toda configuracao
  aparece ao longo do lote inteiro, e uma variacao da maquina no tempo afeta todas igualmente.

Configuracoes (argumentos do simulation.launch.py, alem de params_file):
  orig_sem       Smac original, MPPI sem o critico
  orig_critico   Smac original, MPPI com o critico direcional (peso 2,5, potencia 1)
  campo_sem      Smac com o field_warehouse (lambda = 2), MPPI sem o critico
  campo_critico  Smac com o field_warehouse, MPPI com o critico
"""
import csv
import itertools
import os
import random

import yaml

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SEED = 20261216
REPS = 4
STATIONS = ['S1', 'S2', 'S3', 'S4']
CONFIGS = {
    'orig_sem': '',
    'orig_critico': 'mppi_directional:=true',
    'campo_sem': 'directional_cost:=true',
    'campo_critico': 'directional_cost:=true mppi_directional:=true',
}
WEIGHT = 2.5


def main():
    base = os.path.join(REPO, 'directional_cost_bringup', 'config', 'nav2_params_burger.yaml')
    params = yaml.safe_load(open(base))
    crit = params['controller_server']['ros__parameters']['FollowPath']['DirectionalCritic']
    crit['cost_weight'] = WEIGHT
    crit['cost_power'] = 1
    out = os.path.join(REPO, 'experiments', 'config', 'E8_nav2_params.yaml')
    with open(out, 'w') as f:
        f.write('# GERADO por experiments/scripts/e8_prepara.py: nav2_params_burger.yaml com\n'
                f'# FollowPath.DirectionalCritic.cost_weight = {WEIGHT} (unica mudanca). Usado nas 4 configuracoes do E8.\n')
        yaml.safe_dump(params, f, sort_keys=False)
    pairs = [a + b for a, b in itertools.permutations(STATIONS, 2)]
    rng = random.Random(SEED)
    order = []
    for rep in range(1, REPS + 1):
        combos = [(c, p) for c in CONFIGS for p in pairs]
        rng.shuffle(combos)
        order += [(c, p, rep) for c, p in combos]
    oc = os.path.join(REPO, 'experiments', 'config', 'E8_ordem.csv')
    with open(oc, 'w') as f:
        f.write(f'# GERADO por experiments/scripts/e8_prepara.py (semente {SEED}): ordem das execucoes do E8\n')
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['ordem', 'config', 'par', 'rep', 'launch_extra'])
        for k, (c, p, r) in enumerate(order, start=1):
            w.writerow([k, c, p, r, CONFIGS[c]])
    print(f'{out}\n{oc}: {len(order)} execucoes, {len(pairs)} pares')


if __name__ == '__main__':
    main()
