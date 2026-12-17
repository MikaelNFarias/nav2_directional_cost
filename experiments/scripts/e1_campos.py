#!/usr/bin/env python3
"""E1 (verificacao da Secao 4.3 no Smac): gera os cinco campos de teste do armazem.

Cada campo tem um unico tipo de regra; o resto vem de rules_warehouse.yaml (w = 2,
lam = 2, beta = beta_c = 0,3, phi_lim = 15 graus, penalidade da linha central gamma = 0,5 e
w = 0,3, que so age em regras de mao dupla):

- rampa_energia: lombada e rampa leste, eps = 4 e delta_max = rho_f = rho_l = 0, sem
  corredores (omega = eps grad h, M = c0^2 I: campo gradiente);
- rampa_par: lombada e rampa leste, rho_f = 10, rho_l = 20, eps = delta_max = 0, sem
  corredores (omega = 0: so a parte par muda);
- uniforme: uma regra de mao unica, sentido +x, kappa0 = 1, de (-1, 4) a (16, 4) com
  largura 10 m: cobre o mapa (x 0-15, y 0-8) com folga maior que beta, entao kappa = 1 em
  todas as celulas;
- mao_dupla: so o corredor B (com a penalidade da linha central);
- mao_unica: so os corredores A e C.

Grava experiments/results/E1/fields/{rules,field}_<campo>.yaml (+ .bin), o relatorio do
gerador (gerador_<campo>.txt), campos.csv (q maximo e C_min) e experiments/config/E1.yaml.
O gerador e o de sempre (directional_cost_bringup/scripts/generate_field.py); se recusar,
a recusa fica no log e o campo nao entra (sem contornar).
"""
import csv
import os
import subprocess
import sys

import yaml

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
CFG = os.path.join(REPO, 'directional_cost_bringup', 'config')
OUT = os.path.join(REPO, 'experiments', 'results', 'E1', 'fields')

BASE = yaml.safe_load(open(os.path.join(CFG, 'rules_warehouse.yaml')))
CORR = {c['name']: c for c in BASE['corridors']}
RAMPS = [{'name': 'bump_C'}, {'name': 'ramp_east'}]

FIELDS = {
    'rampa_energia': ('rampa só energia (campo gradiente)',
                      dict(ramp_params=dict(eps=4.0, delta_max=0.0, rho_f=0.0, rho_l=0.0), corridors=[], ramps=RAMPS)),
    'rampa_par': ('rampa só parte par',
                  dict(ramp_params=dict(eps=0.0, delta_max=0.0, rho_f=10.0, rho_l=20.0), corridors=[], ramps=RAMPS)),
    'uniforme': ('sentido uniforme (+x, κ = 1)',
                 dict(corridors=[dict(name='mapa', type='mao_unica', points=[[-1.0, 4.0], [16.0, 4.0]],
                                      width=10.0, kappa0=1.0)], ramps=[])),
    'mao_dupla': ('mão dupla (corredor B, com penalidade da linha central)',
                  dict(corridors=[CORR['B']], ramps=[])),
    'mao_unica': ('mão única (corredores A e C)', dict(corridors=[CORR['A'], CORR['C']], ramps=[])),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    made, table = [], []
    for name, (desc, change) in FIELDS.items():
        rules = {k: v for k, v in BASE.items()}
        rules['spec'] = os.path.relpath(os.path.join(CFG, BASE['spec']), OUT)
        rp = dict(BASE['ramp_params'])
        rp.update(change.get('ramp_params', {}))
        rules['ramp_params'] = rp
        rules['corridors'] = change['corridors']
        rules['ramps'] = change['ramps']
        rpath = os.path.join(OUT, f'rules_{name}.yaml')
        with open(rpath, 'w') as f:
            f.write(f'# GERADO por experiments/scripts/e1_campos.py: campo de teste do E1, {desc}\n')
            yaml.safe_dump(rules, f, sort_keys=False, allow_unicode=True)
        fpath = os.path.join(OUT, f'field_{name}.yaml')
        r = subprocess.run([sys.executable, os.path.join(REPO, 'directional_cost_bringup', 'scripts',
                                                         'generate_field.py'), '--rules', rpath, '--out', fpath],
                           cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        with open(os.path.join(OUT, f'gerador_{name}.txt'), 'w') as f:
            f.write(f'$ generate_field.py --rules {os.path.relpath(rpath, REPO)} --out {os.path.relpath(fpath, REPO)}\n'
                    f'(saida {r.returncode})\n' + r.stdout)
        if r.returncode != 0:
            print(f'{name}: RECUSADO pelo gerador (saida {r.returncode})\n{r.stdout}')
            continue
        v = yaml.safe_load(open(fpath))['validation']
        table.append(dict(campo=name, descricao=desc, q_max=v['q_max'], q_max_xy=v['q_max_xy'],
                          C_min=v['C_min'], C_min_xy=v['C_min_xy'], celulas_q_ge_0_9=v['cells_q_ge_0_9'],
                          celulas_q_ge_1=v['cells_q_ge_1']))
        print(f'{name}: q_max {v["q_max"]:.4f} em {v["q_max_xy"]}, C_min {v["C_min"]:.4f} em {v["C_min_xy"]}')
        made.append((name, os.path.relpath(fpath, REPO)))
    with open(os.path.join(OUT, 'campos.csv'), 'w') as f:
        f.write('# GERADO por experiments/scripts/e1_campos.py: validacao dos campos do E1 (c0 = 1, celulas livres)\n')
        w = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(table)
    with open(os.path.join(REPO, 'experiments', 'config', 'E1.yaml'), 'w') as f:
        f.write('# GERADO por experiments/scripts/e1_campos.py. Experimento E1 (verificacao da Secao 4.3 no Smac):\n'
                '# cinco campos de teste, cada um com um tipo de regra; Smac original e completo (lambda = 2).\n'
                '# Mesmos pares do E2.\n'
                'experiment: E1\ncostmap: experiments/data/costmap_global_planning.yaml\n'
                'params: directional_cost_bringup/config/nav2_params_burger_planning.yaml\nplanner_id: GridBased\n'
                'fields:\n' + ''.join(f'  {n}: {p}\n' for n, p in made)
                + 'pair_sets:\n  stations: experiments/pairs/stations.csv\n'
                '  random_400: experiments/pairs/random_200_ida_volta.csv\nmethods: [original, completo]\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
