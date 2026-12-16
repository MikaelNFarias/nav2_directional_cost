#!/usr/bin/env python3
"""I7.0: onde e por que falharam as navegacoes S2<->S4 da referencia no Gazebo.

Para cada execucao S2->S4 / S4->S2 com resultado falha (runs.csv), a partir do log da
simulacao (logs/sim_<run>.log) e do rosbag:
- eventos do log, convertidos de relogio para tempo de simulacao com os pares (recepcao,
  carimbo) do /odom: falhas de progresso do controlador ("Failed to make progress": o robo
  nao se afastou 0,5 m em 10 s), recusas do planejador ("Starting point in lethal space",
  "no valid path found") e recuperacoes (spin, backup, wait);
- na primeira falha de progresso: pose verdadeira (x, y, altura z, inclinacao), se o robo
  estava sobre a lombada do corredor C (retangulo da lombada em warehouse_spec.yaml e altura
  acima de 1 cm), em que parte dela, quanto andou nos 10 s anteriores e a faixa de
  inclinacao nesses 10 s;
- obstaculo fantasma: (a) em cada recusa "Starting point in lethal space", o custo do mapa
  estatico (costmap global do modo planejamento: estatico + inflacao, sem camada de
  obstaculos) na pose do AMCL, que e o ponto de partida do planejador; se esse custo nao e
  letal, a celula letal veio da camada de obstaculos (o sensor), isto e, um obstaculo que nao
  existe no mundo; (b) quando o bag tem os costmaps (a partir de S2S4_2): celulas letais (254)
  no costmap local e no global, no instante da primeira falha, onde o mapa estatico tem
  custo 0 (fantasmas), e a distancia da mais proxima ao robo;
- AMCL: erro (distancia ao verdadeiro) na primeira falha, maior erro ate o fim e o instante
  em que passou de 0,5 m (criterio de divergencia usado aqui).

Grava <dir>/<csv> (padrao falhas_s2s4.csv) e docs/evidencias/<evid>/<md> (padrao I7.0/falhas_s2s4.md).
Opcoes do E8: --pares todos (falhas de qualquer par), --csv, --evid e --titulo. Workspace carregado.
"""
import argparse
import csv
import math
import os
import re
import sys

import numpy as np
import rosbag2_py
import yaml
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, 'directional_cost_experiments'))
from directional_cost_experiments import metrics as M  # noqa: E402
import gazebo_ref_metrics_i70 as G  # noqa: E402

DIVERGE = 0.5      # m: erro do AMCL acima disto conta como divergencia
ON_BUMP_Z = 0.01   # m: altura acima do chao (base_footprint nasce em ~0,009) para "sobre a lombada"
LINE = re.compile(r'\[(?:INFO|WARN|ERROR)\] \[(\d+\.\d+)\] \[([\w.]+)\]: (.*)')
EVENTS = {'progresso': 'Failed to make progress', 'lethal': 'Starting point in lethal space',
          'sem_caminho': 'no valid path found', 'spin': 'Running spin', 'backup': 'Running backup',
          'wait': 'Running wait'}


def bump_geometry():
    spec = yaml.safe_load(open(os.path.join(REPO, 'directional_cost_bringup', 'config', 'warehouse_spec.yaml')))
    r = next(r for r in spec['ramps'] if r['name'] == 'bump_C')
    x0, x1 = r['along']
    y0, y1 = r['across']
    h = r['height']
    west = x0 + h / math.tan(math.radians(r['slope_start_deg']))   # fim da descida de 10 graus
    east = x1 - h / math.tan(math.radians(r['slope_end_deg']))     # inicio da rampa de 5 graus
    re = next(r for r in spec['ramps'] if r['name'] == 'ramp_east')   # eixo y: along em y
    return dict(x=(x0, x1), y=(y0, y1), west=west, east=east,
                ramp_east=(tuple(re['across']), tuple(re['along'])))


def bump_part(bump, x, y, z):
    (x0, x1), (y0, y1) = bump['x'], bump['y']
    if not (x0 - 0.2 <= x <= x1 + 0.2 and y0 <= y <= y1) or z < ON_BUMP_Z:
        (ex0, ex1), (ey0, ey1) = bump['ramp_east']   # E8: tambem a rampa da area leste
        if ex0 <= x <= ex1 and ey0 - 0.2 <= y <= ey1 + 0.2 and z >= ON_BUMP_Z:
            return 'ramp_east'
        return 'fora'
    if x < bump['west']:
        return 'rampa oeste (10 graus)'
    if x > bump['east']:
        return 'rampa leste (5 graus)'
    return 'topo'


def log_events(path):
    ev = []
    for line in open(path, errors='replace'):
        m = LINE.search(line)
        if not m:
            continue
        for k, s in EVENTS.items():
            if s in m.group(3):
                ev.append((float(m.group(1)), k))
    return ev


def read_costmaps(path, t_sim_of):
    """[(t_sim, nome, OccupancyGrid)] dos costmaps do bag (vazio se nao gravados)."""
    r = rosbag2_py.SequentialReader()
    r.open(rosbag2_py.StorageOptions(uri=path, storage_id='sqlite3'), rosbag2_py.ConverterOptions('cdr', 'cdr'))
    types = {t.name: t.type for t in r.get_all_topics_and_types()}
    out = []
    names = {'/local_costmap/costmap': 'local', '/global_costmap/costmap': 'global'}
    while r.has_next():
        topic, data, _ = r.read_next()
        if topic in names:
            msg = deserialize_message(data, get_message(types[topic]))
            out.append((msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9, names[topic], msg))
    return out


def phantoms(grid, static, robot):
    """Celulas letais (100 no OccupancyGrid = 254) com custo estatico 0:
    (n, menor distancia ao robo, faixa 'x0-x1 / y0-y1' ou '')."""
    info = grid.info
    a = np.asarray(grid.data, dtype=np.int16).reshape(info.height, info.width)
    jj, ii = np.nonzero(a >= 100)
    n, dmin, pts = 0, math.inf, []
    for i, j in zip(ii, jj):
        x = info.origin.position.x + (i + 0.5) * info.resolution
        y = info.origin.position.y + (j + 0.5) * info.resolution
        c = static.cell(x, y)
        if c is None or static.data[c[1], c[0]] != 0:
            continue
        n += 1
        dmin = min(dmin, math.dist((x, y), robot))
        pts.append((x, y))
    box = ''
    if pts:
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        box = f'x {min(xs):.2f}-{max(xs):.2f} / y {min(ys):.2f}-{max(ys):.2f}'
    return n, dmin, box


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dir', default=os.path.join(REPO, 'experiments', 'results', 'ref_gazebo_i70', 'isolada'))
    ap.add_argument('--md', default='falhas_s2s4.md', help='nome do resumo em docs/evidencias/<evid>/')
    ap.add_argument('--evid', default='I7.0', help='pasta em docs/evidencias/ (padrao I7.0)')
    ap.add_argument('--csv', default='falhas_s2s4.csv', help='nome do CSV em <dir>/')
    ap.add_argument('--pares', default='S2S4,S4S2', help='pares (ex. S2S4,S4S2) ou "todos"')
    ap.add_argument('--titulo', default='Falhas S2<->S4 da referencia no Gazebo (I7.0)')
    args = ap.parse_args()
    static = M.load_costmap(os.path.join(REPO, 'experiments', 'data', 'costmap_global_planning.yaml'))
    bump = bump_geometry()
    runs = [r for r in csv.DictReader(l for l in open(os.path.join(args.dir, 'runs.csv')) if not l.startswith('#'))]
    out = []
    for r in runs:
        if (args.pares != 'todos' and r['start'] + r['goal'] not in args.pares.split(',')) or \
                r['resultado'] != 'falha' or r['medida'] != '1':
            continue
        bag = os.path.join(args.dir, 'bags', r['run'])
        b = G.read_bag(bag)
        fonte, tru = G.truth(b)
        t0, t1 = float(r['t_inicio']), float(r['t_fim'])
        lp = os.path.join(args.dir, 'logs', f'sim_{r["run"]}.log')
        if not os.path.exists(lp):
            lp = os.path.join(args.dir, 'sim.log')   # execucao encadeada: um log para todas
        w0, w1 = b['odom_tr'][0], b['odom_tr'][-1]   # so eventos dentro do bag (interp prende nas pontas)
        ev = [(float(G.wall_to_sim(b, w)), k) for w, k in log_events(lp) if w0 <= w <= w1]
        ev = [(t, k) for t, k in ev if t0 <= t <= t1 + 1.0]
        cnt = {k: sum(1 for _, e in ev if e == k) for k in EVENTS}
        # instante da falha: primeira falha de progresso; sem ela, o primeiro evento de falha
        # (recusa do planejador); sem nenhum, o envio do objetivo
        tf, evento = next(((t, k) for t, k in ev if k == 'progresso'), (None, None))
        if tf is None:
            tf, evento = next(((t, k) for t, k in ev if k in ('lethal', 'sem_caminho')), (t0, 'inicio'))
        o = dict(run=r['run'], par=f'{r["start"]}->{r["goal"]}', fonte_pose=fonte, evento_falha=evento,
                 t_falha_s=tf - t0, **{f'n_{k}': v for k, v in cnt.items()})
        _, (x, y), z, pitch = G.pose_at(tru, tf)
        win = [s for s in tru if tf - 10.0 <= s[0] <= tf] or [G.pose_at(tru, tf)]
        o.update(x=x, y=y, z=z, inclinacao_graus=pitch, parte_lombada=bump_part(bump, x, y, z),
                 andou_10s_m=max(math.dist(s[1], win[0][1]) for s in win),
                 inclinacao_10s_min=min(s[3] for s in win), inclinacao_10s_max=max(s[3] for s in win))
        # (a) ponto de partida letal: custo estatico na pose do AMCL
        lt = [t for t, k in ev if k == 'lethal']
        stat = []
        for t in lt:
            _, pa = G.pose_at(b['/amcl_pose'], t)
            c = static.cell(*pa)
            stat.append(int(static.data[c[1], c[0]]) if c else -1)
        o['lethal_partida_estatico_letal'] = sum(1 for v in stat if v >= 253)
        o['lethal_partida_estatico_livre'] = sum(1 for v in stat if 0 <= v < 253)
        o['custo_estatico_partida_max'] = max(stat, default=-1)
        # (b) costmaps gravados
        for nome in ('local', 'global'):
            o[f'fantasmas_{nome}'], o[f'fantasma_{nome}_dist_m'], o[f'fantasma_{nome}_faixa'] = math.nan, math.nan, ''
        o['linha_do_tempo'] = []
        if '/local_costmap/costmap' in b['topics']:
            cms = read_costmaps(bag, None)
            last = -math.inf
            for t, nome, g in cms:   # fantasmas no costmap global a cada 3 s (so quando ha)
                if nome != 'global' or not t0 <= t <= t1 or t - last < 3.0:
                    continue
                _, pg, zg, ig = G.pose_at(tru, t)
                n, d, box = phantoms(g, static, pg)
                if n:
                    last = t
                    o['linha_do_tempo'].append((t - t0, pg, zg, ig, bump_part(bump, *pg, zg), n, d, box))
            for nome in ('local', 'global'):
                g = [c for c in cms if c[1] == nome and c[0] <= tf]
                if g:
                    (o[f'fantasmas_{nome}'], o[f'fantasma_{nome}_dist_m'],
                     o[f'fantasma_{nome}_faixa']) = phantoms(g[-1][2], static, (x, y))
        # AMCL
        _, pa = G.pose_at(b['/amcl_pose'], tf)
        errs = [(t, math.dist(p, G.pose_at(tru, t)[1])) for t, p in b['/amcl_pose'] if t0 <= t <= t1]
        o['erro_amcl_na_falha_m'] = math.dist(pa, (x, y))
        o['erro_amcl_max_m'] = max(e for _, e in errs)
        o['amcl_divergiu_em_s'] = next((t - t0 for t, e in errs if e > DIVERGE), math.nan)
        _, pend, zend, _ = tru[min(range(len(tru)), key=lambda k: abs(tru[k][0] - t1))]
        o.update(x_fim=pend[0], y_fim=pend[1], parte_lombada_fim=bump_part(bump, pend[0], pend[1], zend))
        out.append(o)
    if not out:
        print('nenhuma falha')
        return
    with open(os.path.join(args.dir, args.csv), 'w') as f:
        f.write('# GERADO por experiments/scripts/gazebo_ref_falhas_i70.py: falhas S2<->S4 da referencia no Gazebo '
                '(I7.0); tempos em s de simulacao desde o envio do objetivo\n')
        w = csv.DictWriter(f, fieldnames=[k for k in out[0] if k != 'linha_do_tempo'], lineterminator='\n')
        w.writeheader()
        for o in out:
            w.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in o.items() if k != 'linha_do_tempo'})

    def v(x, f='{:.2f}'):
        return '-' if isinstance(x, float) and math.isnan(x) else f.format(x)
    md = [f'# {args.titulo}', '',
          'Gerado por `experiments/scripts/gazebo_ref_falhas_i70.py` (criterios no cabecalho do script).',
          f'Execucoes: `{os.path.relpath(args.dir, REPO)}`. Tempos em s de simulacao desde o envio do objetivo.',
          f'Lombada do corredor C: x {bump["x"][0]}-{bump["x"][1]}, y {bump["y"][0]}-{bump["y"][1]}; descida de 10 graus',
          f'ate x = {bump["west"]:.2f}, topo ate x = {bump["east"]:.2f}, rampa de 5 graus ate x = {bump["x"][1]}.', '',
          '## Onde falhou', '',
          'Instante: a primeira falha de progresso do controlador (`progresso`); sem ela, a primeira recusa do',
          'planejador (`lethal`: partida em espaco letal; `sem_caminho`); `inicio`: nenhum evento, o envio do objetivo.', '',
          '| Execucao | Fonte da pose | Evento | t (s) | x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | '
          'Andou nos 10 s antes (m) | Inclinacao nos 10 s antes (graus) | Onde terminou |',
          '|---|---|---|---|---|---|---|---|---|---|---|']
    for o in out:
        md.append(f'| {o["run"]} | {o["fonte_pose"]} | {o["evento_falha"]} | {v(o["t_falha_s"], "{:.1f}")} | {o["x"]:.2f}, {o["y"]:.2f} | '
                  f'{o["z"]:.3f} | {o["inclinacao_graus"]:.1f} | {o["parte_lombada"]} | {o["andou_10s_m"]:.2f} | '
                  f'{o["inclinacao_10s_min"]:.1f} a {o["inclinacao_10s_max"]:.1f} | '
                  f'{o["x_fim"]:.2f}, {o["y_fim"]:.2f} ({o["parte_lombada_fim"]}) |')
    md += ['', '## Obstaculo fantasma e AMCL', '',
           '| Execucao | Falhas de progresso | Recusas "partida letal" (estatico letal / livre) | Recusas "sem caminho" | '
           'Recuperacoes (spin/backup/wait) | Fantasmas no costmap local / global na falha (celulas, dist. min. m) | '
           'Erro AMCL na falha (m) | Erro AMCL max. (m) | AMCL > 0,5 m desde (s) |',
           '|---|---|---|---|---|---|---|---|---|']
    for o in out:
        fl = (f'{v(o["fantasmas_local"], "{:.0f}")} ({v(o["fantasma_local_dist_m"])}) / '
              f'{v(o["fantasmas_global"], "{:.0f}")} ({v(o["fantasma_global_dist_m"])}'
              f'{"; " + o["fantasma_global_faixa"] if o["fantasma_global_faixa"] else ""})')
        if math.isnan(o['fantasmas_local']):
            fl = 'costmap nao gravado'
        md.append(f'| {o["run"]} | {o["n_progresso"]} | {o["n_lethal"]} ({o["lethal_partida_estatico_letal"]} / '
                  f'{o["lethal_partida_estatico_livre"]}) | {o["n_sem_caminho"]} | {o["n_spin"]}/{o["n_backup"]}/{o["n_wait"]} | '
                  f'{fl} | {o["erro_amcl_na_falha_m"]:.2f} | {o["erro_amcl_max_m"]:.2f} | {v(o["amcl_divergiu_em_s"], "{:.1f}")} |')
    tl = [o for o in out if o['linha_do_tempo']]
    if tl:
        md += ['', '## Celulas fantasmas no costmap global ao longo da execucao', '',
               'Execucoes com costmap gravado; amostra a cada 3 s, so quando ha celulas letais onde o mapa estatico',
               'tem custo 0. Faixa: extensao em x e y dessas celulas.', '',
               '| Execucao | t (s) | Robo x, y (m) | z (m) | Inclinacao (graus) | Parte da lombada | Celulas | '
               'Dist. min. ao robo (m) | Faixa |', '|---|---|---|---|---|---|---|---|---|']
        for o in tl:
            for t, pg, zg, ig, parte, n, d, box in o['linha_do_tempo']:
                md.append(f'| {o["run"]} | {t:.1f} | {pg[0]:.2f}, {pg[1]:.2f} | {zg:.3f} | {ig:.1f} | {parte} | {n} | '
                          f'{d:.2f} | {box} |')
    md.append('')
    with open(os.path.join(REPO, 'docs', 'evidencias', args.evid, args.md), 'w') as f:
        f.write('\n'.join(md))
    print('\n'.join(md))


if __name__ == '__main__':
    main()
