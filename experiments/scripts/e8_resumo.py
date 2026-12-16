#!/usr/bin/env python3
"""E8: metricas, resumo por configuracao e par, comparacao pareada e falhas.

Com --recalcular, roda antes, para cada configuracao em experiments/results/E8/<config>/:
- gazebo_ref_metrics_i70.py (metricas.csv e docs/evidencias/E8/metricas_<config>.md):
  sucesso, tempo, distancia, afastamento maximo do plano, contramao do trajeto (pose
  verdadeira) e do primeiro plano, erro final, erro do AMCL, frequencia do /cmd_vel;
- gazebo_ref_falhas_i70.py --pares todos (falhas.csv e docs/evidencias/E8/falhas_<config>.md):
  onde falhou, parte da lombada (ou rampa leste), obstaculo fantasma, AMCL.
Depois le esses arquivos e os logs (avisos "Control loop missed its desired rate" por
execucao) e grava docs/evidencias/E8/resumo.md e experiments/results/E8/resumo_por_par.csv.

Resumo por configuracao e par: sucessos e media das execucoes com sucesso (o erro do AMCL, a
frequencia do /cmd_vel e os avisos usam todas). Comparacao pareada: para cada par com ao menos
um sucesso nas duas configuracoes comparadas, a diferenca das medias (B - A); resumida pela
media e mediana das diferencas e pela contagem de pares em que B fica abaixo/acima de A.
"""
import argparse
import csv
import itertools
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
BASE = os.path.join(REPO, 'experiments', 'results', 'E8')
CONFIGS = ['orig_sem', 'orig_critico', 'campo_sem', 'campo_critico']
NOMES = {'orig_sem': 'Smac original + MPPI sem critico', 'orig_critico': 'Smac original + MPPI com critico',
         'campo_sem': 'Smac com campo + MPPI sem critico', 'campo_critico': 'Smac com campo + MPPI com critico'}
PAIRS = [a + b for a, b in itertools.permutations(['S1', 'S2', 'S3', 'S4'], 2)]
COMPARE = [('orig_sem', 'campo_sem', 'efeito do campo no planejador (MPPI sem critico)'),
           ('orig_critico', 'campo_critico', 'efeito do campo no planejador (MPPI com critico)'),
           ('orig_sem', 'orig_critico', 'efeito do critico (Smac original)'),
           ('campo_sem', 'campo_critico', 'efeito do critico (Smac com campo)')]
OK_KEYS = [('tempo_s', 'Tempo (s)', 1), ('distancia_m', 'Distancia (m)', 2), ('afastamento_max_m', 'Afastamento max. (m)', 3),
           ('contramao_trajeto_m', 'Contramao do trajeto (m)', 2), ('contramao_1o_plano_m', 'Contramao do 1o plano (m)', 2),
           ('erro_final_m', 'Erro final (m)', 3)]


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def recalc():
    py = [sys.executable, '-B']
    for c in CONFIGS:
        d = os.path.join(BASE, c)
        if not os.path.exists(os.path.join(d, 'runs.csv')):
            continue
        subprocess.run(py + [os.path.join(HERE, 'gazebo_ref_metrics_i70.py'), '--dir', d, '--evid', 'E8',
                             '--md', f'metricas_{c}.md', '--titulo', f'E8, {NOMES[c]}'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(py + [os.path.join(HERE, 'gazebo_ref_falhas_i70.py'), '--dir', d, '--evid', 'E8',
                             '--pares', 'todos', '--csv', 'falhas.csv', '--md', f'falhas_{c}.md',
                             '--titulo', f'Falhas do E8, {NOMES[c]}'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def fmt(v, nd):
    return '-' if v is None or (isinstance(v, float) and np.isnan(v)) else f'{v:.{nd}f}'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--recalcular', action='store_true', help='roda antes as metricas e as falhas')
    args = ap.parse_args()
    if args.recalcular:
        recalc()
    data = {}
    for c in CONFIGS:
        d = os.path.join(BASE, c)
        mp = os.path.join(d, 'metricas.csv')
        rs = rows(mp) if os.path.exists(mp) else []
        for r in rs:
            log = open(os.path.join(d, 'logs', f'sim_{r["run"]}.log'), errors='replace').read()
            r['missed'] = log.count('Control loop missed its desired rate')
            r['pair'] = r['run'].split('_')[0]
        data[c] = rs
    summ = {}   # (config, pair) -> dict
    for c in CONFIGS:
        for p in PAIRS:
            g = [r for r in data[c] if r['pair'] == p]
            ok = [r for r in g if r['resultado'] == 'sucesso']
            s = dict(config=c, par=p, execucoes=len(g), sucessos=len(ok))
            for k, _, _ in OK_KEYS:
                s[k] = float(np.mean([float(r[k]) for r in ok])) if ok else float('nan')
            s['erro_amcl_max_m'] = float(np.mean([float(r['erro_amcl_max_m']) for r in g])) if g else float('nan')
            s['cmd_vel_hz'] = float(np.mean([float(r['cmd_vel_hz']) for r in g])) if g else float('nan')
            s['avisos_missed'] = sum(r['missed'] for r in g)
            summ[(c, p)] = s
    with open(os.path.join(BASE, 'resumo_por_par.csv'), 'w') as f:
        f.write('# GERADO por experiments/scripts/e8_resumo.py: E8, por configuracao e par; medias das execucoes '
                'com sucesso (erro AMCL, /cmd_vel e avisos: todas)\n')
        w = csv.DictWriter(f, fieldnames=list(next(iter(summ.values()))), lineterminator='\n')
        w.writeheader()
        for s in summ.values():
            w.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in s.items()})

    md = ['# E8: navegacao completa 2 x 2 no Gazebo', '',
          'Gerado por `experiments/scripts/e8_resumo.py`. 4 configuracoes x 12 pares ordenados x 4 repeticoes,',
          'uma navegacao por lancamento, em ordem intercalada (`experiments/config/E8_ordem.csv`). Pose verdadeira',
          '(`/gazebo/model_states`). Critico direcional: peso 2,5, potencia 1. Campo do planejador: field_warehouse',
          '(lambda = 2). Medias sobre as execucoes com sucesso; erro do AMCL, /cmd_vel e avisos sobre todas.', '',
          '## Por configuracao', '',
          '| Configuracao | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | '
          'Contramao do 1o plano (m) | Erro final (m) | Erro AMCL max. (m) | /cmd_vel (Hz) | Avisos "loop missed" '
          '(execucoes com aviso) |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for c in CONFIGS:
        g = data[c]
        ok = [r for r in g if r['resultado'] == 'sucesso']
        vals = [fmt(float(np.mean([float(r[k]) for r in ok])) if ok else float('nan'), nd) for k, _, nd in OK_KEYS]
        md.append(f'| {NOMES[c]} | {len(ok)} de {len(g)} | ' + ' | '.join(vals) +
                  f' | {np.mean([float(r["erro_amcl_max_m"]) for r in g]):.3f} | {np.mean([float(r["cmd_vel_hz"]) for r in g]):.1f} | '
                  f'{sum(r["missed"] for r in g)} ({sum(r["missed"] > 0 for r in g)}) |')
    md += ['', '## Por configuracao e par', '',
           '| Par | Configuracao | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | '
           'Contramao do 1o plano (m) | Erro final (m) | Erro AMCL max. (m) | /cmd_vel (Hz) | Avisos |',
           '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for p in PAIRS:
        for c in CONFIGS:
            s = summ[(c, p)]
            md.append(f'| {p[:2]}->{p[2:]} | {c} | {s["sucessos"]} de {s["execucoes"]} | ' +
                      ' | '.join(fmt(s[k], nd) for k, _, nd in OK_KEYS) +
                      f' | {fmt(s["erro_amcl_max_m"], 3)} | {fmt(s["cmd_vel_hz"], 1)} | {s["avisos_missed"]} |')
    md += ['', '## Comparacao pareada', '',
           'Para cada par com ao menos um sucesso nas duas configuracoes, a diferenca das medias (B - A). Resumo: media e',
           'mediana das diferencas sobre os pares em comum e quantos pares tem B abaixo / acima de A (diferenca acima de',
           '0,05 em modulo; o resto conta como igual).']
    for a, b, title in COMPARE:
        common = [p for p in PAIRS if summ[(a, p)]['sucessos'] and summ[(b, p)]['sucessos']]
        md += ['', f'### {title}: A = {a}, B = {b}', '',
               f'Sucessos: A {sum(summ[(a, p)]["sucessos"] for p in PAIRS)} de 48, B {sum(summ[(b, p)]["sucessos"] for p in PAIRS)} de 48. '
               f'Pares em comum: {len(common)} de 12.', '',
               '| Par | Sucessos A / B | ' + ' | '.join(f'd {lab}' for _, lab, _ in OK_KEYS) + ' |',
               '|---|---|' + '---|' * len(OK_KEYS)]
        diffs = {k: [] for k, _, _ in OK_KEYS}
        for p in PAIRS:
            sa, sb = summ[(a, p)], summ[(b, p)]
            cells = []
            for k, _, nd in OK_KEYS:
                if p in common:
                    d = sb[k] - sa[k]
                    diffs[k].append(d)
                    cells.append(f'{d:+.{nd}f}')
                else:
                    cells.append('-')
            md.append(f'| {p[:2]}->{p[2:]} | {sa["sucessos"]} / {sb["sucessos"]} | ' + ' | '.join(cells) + ' |')
        line = []
        for k, _, nd in OK_KEYS:
            v = np.array(diffs[k])
            if len(v):
                line.append(f'{v.mean():+.{nd}f} / {np.median(v):+.{nd}f} ({int((v < -0.05).sum())} abaixo, '
                            f'{int((v > 0.05).sum())} acima)')
            else:
                line.append('-')
        md.append('| **media / mediana** | | ' + ' | '.join(line) + ' |')
    md += ['', '## Falhas', '',
           'Uma linha por execucao que falhou (detalhes em `docs/evidencias/E8/falhas_<config>.md`). Instante: primeira',
           'falha de progresso do controlador; sem ela, a primeira recusa do planejador. Parte: lombada do corredor C',
           '(rampa oeste de 10 graus, topo, rampa leste de 5 graus), `ramp_east` (rampa da area leste) ou fora delas.',
           'Fantasmas: celulas letais no costmap onde o mapa estatico tem custo 0. AMCL divergiu: erro acima de 0,5 m.', '',
           '| Configuracao | Execucao | Evento | t (s) | x, y (m) | Inclinacao (graus) | Parte | Andou nos 10 s antes (m) | '
           'Fantasmas local / global na falha | Recusas "partida letal" (estatico letal / livre) | Erro AMCL na falha / max. (m) | '
           'AMCL > 0,5 m desde (s) |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
    nf = {}
    for c in CONFIGS:
        fp = os.path.join(BASE, c, 'falhas.csv')
        fl = rows(fp) if os.path.exists(fp) else []
        nf[c] = fl
        for o in fl:
            fan = f'{o["fantasmas_local"]} / {o["fantasmas_global"]}'
            if o['fantasma_global_faixa']:
                fan += f' ({o["fantasma_global_faixa"]})'
            div = o['amcl_divergiu_em_s']
            md.append(f'| {c} | {o["run"]} | {o["evento_falha"]} | {float(o["t_falha_s"]):.1f} | '
                      f'{float(o["x"]):.2f}, {float(o["y"]):.2f} | {float(o["inclinacao_graus"]):.1f} | {o["parte_lombada"]} | '
                      f'{float(o["andou_10s_m"]):.2f} | {fan} | {o["n_lethal"]} ({o["lethal_partida_estatico_letal"]} / '
                      f'{o["lethal_partida_estatico_livre"]}) | {float(o["erro_amcl_na_falha_m"]):.2f} / '
                      f'{float(o["erro_amcl_max_m"]):.2f} | {"-" if div == "nan" else f"{float(div):.1f}"} |')
    md += ['', '### Contagem das falhas', '',
           'Quedas do Nav2: tentativas em que o container morreu no meio da navegacao (diario P38); foram relancadas e',
           'nao entram nas 48 execucoes da configuracao (`<config>/quedas.csv`, logs e bags `_queda<n>`).', '',
           '| Configuracao | Falhas | Por par | Por parte | Com fantasma no costmap global na falha | '
           'AMCL divergiu | Quedas do Nav2 (relancadas) |', '|---|---|---|---|---|---|---|']
    for c in CONFIGS:
        fl = nf[c]
        by_pair = ', '.join(f'{p[:2]}->{p[2:]} {n}' for p, n in sorted(
            {o['par'].replace('->', ''): sum(1 for q in fl if q['par'] == o['par']) for o in fl}.items()))
        by_part = ', '.join(f'{k} {v}' for k, v in sorted(
            {o['parte_lombada']: sum(1 for q in fl if q['parte_lombada'] == o['parte_lombada']) for o in fl}.items()))
        ghost = sum(1 for o in fl if o['fantasmas_global'] not in ('nan', '0'))
        div = sum(1 for o in fl if o['amcl_divergiu_em_s'] != 'nan')
        qp = os.path.join(BASE, c, 'quedas.csv')
        qs = rows(qp) if os.path.exists(qp) else []
        qtxt = f'{len(qs)} (' + ', '.join(q['run'] for q in qs) + ')' if qs else '0'
        md.append(f'| {c} | {len(fl)} | {by_pair or "-"} | {by_part or "-"} | {ghost} | {div} | {qtxt} |')
    md.append('')
    os.makedirs(os.path.join(REPO, 'docs', 'evidencias', 'E8'), exist_ok=True)
    with open(os.path.join(REPO, 'docs', 'evidencias', 'E8', 'resumo.md'), 'w') as f:
        f.write('\n'.join(md))
    print('\n'.join(md))


if __name__ == '__main__':
    main()
