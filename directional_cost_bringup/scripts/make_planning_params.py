#!/usr/bin/env python3
"""Gera config/nav2_params_burger_planning.yaml a partir de config/nav2_params_burger.yaml.

Modo planejamento: o costmap global usa so a camada estatica e a de inflacao (sem
obstacle_layer), para que o plano dependa apenas do mapa e nao do que o LiDAR viu
(obstaculos fantasma nas rampas, por exemplo). Todo o resto e identico ao arquivo
base, e por isso a variante e gerada em vez de mantida a mao.

Uso: python3 scripts/make_planning_params.py
"""
import os
import sys

import yaml

PKG_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SRC = os.path.join(PKG_DIR, 'config', 'nav2_params_burger.yaml')
DST = os.path.join(PKG_DIR, 'config', 'nav2_params_burger_planning.yaml')
FULL = 'plugins: ["static_layer", "obstacle_layer", "inflation_layer"]'
PLANNING = 'plugins: ["static_layer", "inflation_layer"]'


def main():
    text = open(SRC).read()
    head, sep, tail = text.partition('\nglobal_costmap:\n')
    if not sep or tail.count(FULL) < 1:
        sys.exit(f'{SRC}: nao achei a lista de plugins do global_costmap ({FULL})')
    tail = tail.replace(FULL, PLANNING + '   # modo planejamento: sem obstacle_layer', 1)
    out = ('# GERADO por scripts/make_planning_params.py a partir de nav2_params_burger.yaml;\n'
           '# nao edite a mao. Modo planejamento: global_costmap so com static_layer e\n'
           '# inflation_layer (sem obstacle_layer).\n' + head + sep + tail)
    plugins = yaml.safe_load(out)['global_costmap']['global_costmap']['ros__parameters']['plugins']
    assert plugins == ['static_layer', 'inflation_layer'], plugins
    with open(DST, 'w') as f:
        f.write(out)
    print('escrito:', DST)


if __name__ == '__main__':
    main()
