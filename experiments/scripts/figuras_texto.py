#!/usr/bin/env python3
"""Figuras para o texto a partir dos resultados gravados do E8 (sem rodar nada novo).

- e8_S3S1_trajetos.png: par S3->S1, quatro paineis (um por configuracao), com o trajeto
  executado (pose verdadeira do Gazebo, /gazebo/model_states, entre o envio do objetivo e o
  fim da tarefa) e o primeiro plano (/plan), sobre o mapa e as setas do field_warehouse.
  Usa a 1a repeticao com sucesso de cada configuracao.
- e8_falha_<config>_<run>.png: costmap global no instante da primeira falha de progresso
  (ultimo /global_costmap/costmap gravado antes dela), recortado no corredor C, com as
  celulas letais em que o mapa estatico tem custo 0 (obstaculo fantasma) em vermelho, a
  pose verdadeira e a do AMCL nesse instante, o trajeto ate ali e o plano vigente.
  O instante da falha e o de falhas.csv (gazebo_ref_falhas_i70.py).

A captura do RViz com as setas do field_ring (anel_setas_campo.png) nao sai deste
script; o README (Capturas para o texto) diz como foi feita.

Uso (da raiz do repositorio, workspace carregado):
    python3 experiments/scripts/figuras_texto.py [--falha orig_sem/S4S2_2]
Grava em docs/evidencias/figuras_texto/.
"""
import argparse
import csv
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, 'directional_cost_core'))
sys.path.insert(0, os.path.join(REPO, 'directional_cost_experiments'))
from directional_cost_core.directional_field import load_field, read_pgm  # noqa: E402
from directional_cost_experiments import metrics as M  # noqa: E402
import gazebo_ref_metrics_i70 as G  # noqa: E402
import gazebo_ref_falhas_i70 as F  # noqa: E402

E8 = os.path.join(REPO, 'experiments', 'results', 'E8')
OUT = os.path.join(REPO, 'docs', 'evidencias', 'figuras_texto')
BRINGUP = os.path.join(REPO, 'directional_cost_bringup')
CONFIGS = [('orig_sem', 'Smac original, sem crítico'), ('orig_critico', 'Smac original, com crítico'),
           ('campo_sem', 'Smac com campo, sem crítico'), ('campo_critico', 'Smac com campo, com crítico')]
DPI = 300


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def load_map():
    meta = yaml.safe_load(open(os.path.join(BRINGUP, 'maps', 'warehouse.yaml')))
    img = read_pgm(os.path.join(BRINGUP, 'maps', meta['image']))
    res, (ox, oy, _) = meta['resolution'], meta['origin']
    return img, (ox, ox + img.shape[1] * res, oy, oy + img.shape[0] * res)


def stations():
    return {s['name']: (s['x'], s['y']) for s in
            yaml.safe_load(open(os.path.join(BRINGUP, 'config', 'stations.yaml')))['stations']}


def draw_map(ax, img, extent, fld=None, step=8):
    ax.imshow(np.where(img < 128, 90, 255), cmap='gray', vmin=0, vmax=255, extent=extent,
              origin='upper', interpolation='nearest', zorder=0)
    if fld is not None:
        X, Y = fld.grid.cell_centers()
        sel = (slice(step // 2, None, step), slice(step // 2, None, step))
        U, V = (fld.kappa * fld.e[..., 0])[sel], (fld.kappa * fld.e[..., 1])[sel]
        on = np.hypot(U, V) > 0.3
        ax.quiver(X[sel][on], Y[sel][on], U[on], V[on], angles='xy', scale_units='xy',
                  scale=1.0 / (0.6 * step * fld.grid.resolution), width=0.0018, color='#7fae7f', zorder=1)


def run_data(config, run):
    r = next(r for r in rows(os.path.join(E8, config, 'runs.csv')) if r['run'] == run)
    b = G.read_bag(os.path.join(E8, config, 'bags', run))
    return r, b


def figura_s3s1(img, extent, fld, st):
    fig, axs = plt.subplots(2, 2, figsize=(12, 8.2), sharex=True, sharey=True)
    for ax, (cfg, nome) in zip(axs.flat, CONFIGS):
        runs = [r for r in rows(os.path.join(E8, cfg, 'runs.csv'))
                if r['run'].startswith('S3S1_') and r['resultado'] == 'sucesso']
        r = min(runs, key=lambda r: int(r['rep']))
        _, b = run_data(cfg, r['run'])
        t0, t1 = float(r['t_inicio']), float(r['t_fim'])
        fonte, tru = G.truth(b)
        assert fonte == 'model_states', (cfg, r['run'], fonte)
        traj = np.array([p for t, p, *_ in tru if t0 <= t <= t1])
        plan = np.array(next(pts for _, pts in b['/plan'] if len(pts) > 1))
        m = next(m for m in rows(os.path.join(E8, cfg, 'metricas.csv')) if m['run'] == r['run'])
        draw_map(ax, img, extent, fld)
        ax.plot(plan[:, 0], plan[:, 1], '--', color='tab:orange', lw=1.6, label='1º plano', zorder=3)
        ax.plot(traj[:, 0], traj[:, 1], '-', color='tab:blue', lw=1.8, label='trajeto executado', zorder=4)
        for s, c in (('S3', 'tab:green'), ('S1', 'tab:red')):
            ax.plot(*st[s], 'o', color=c, ms=7, mec='k', zorder=5)
            ax.annotate(s, st[s], xytext=(6, 6), textcoords='offset points', fontsize=10, zorder=6)
        ax.set_title(f'{nome} ({r["run"]})\n{float(m["tempo_s"]):.1f} s, {float(m["distancia_m"]):.2f} m, '
                     f'contramão {float(m["contramao_trajeto_m"]):.2f} m', fontsize=10)
        ax.set_xlim(extent[0], extent[1])
        ax.set_ylim(extent[2], extent[3])
        ax.set_aspect('equal')
    for ax in axs[1]:
        ax.set_xlabel('x (m)')
    for ax in axs[:, 0]:
        ax.set_ylabel('y (m)')
    h, lab = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, loc='lower center', ncol=2, frameon=False, fontsize=10)
    fig.suptitle('E8, S3 → S1: trajeto executado (pose verdadeira) e primeiro plano; '
                 'setas verdes: sentido do field_warehouse', fontsize=11)
    fig.tight_layout(rect=(0, 0.04, 1, 0.97), h_pad=2.5)
    out = os.path.join(OUT, 'e8_S3S1_trajetos.png')
    fig.savefig(out, dpi=DPI)
    plt.close(fig)
    print(out)


def figura_falha(img, extent, falha):
    cfg, run = falha.split('/')
    f = next(f for f in rows(os.path.join(E8, cfg, 'falhas.csv')) if f['run'] == run)
    r, b = run_data(cfg, run)
    t0 = float(r['t_inicio'])
    tf = t0 + float(f['t_falha_s'])
    _, tru = G.truth(b)
    cms = [c for c in F.read_costmaps(os.path.join(E8, cfg, 'bags', run), None) if c[1] == 'global' and c[0] <= tf]
    tc, _, grid = cms[-1]
    _, pv, *_ = G.pose_at(tru, tf)
    _, pa = G.pose_at(b['/amcl_pose'], tf)
    plans = [(t, pts) for t, pts in b['/plan'] if len(pts) > 1 and t <= tf]
    tp, plan = plans[-1]
    traj = np.array([p for t, p, *_ in tru if t0 <= t <= tf])
    static = M.load_costmap(os.path.join(REPO, 'experiments', 'data', 'costmap_global_planning.yaml'))
    n, dmin, box = F.phantoms(grid, static, pv)

    info = grid.info
    a = np.asarray(grid.data, dtype=np.int16).reshape(info.height, info.width)
    res, ox, oy = info.resolution, info.origin.position.x, info.origin.position.y
    X = ox + (np.arange(info.width) + 0.5) * res
    Y = oy + (np.arange(info.height) + 0.5) * res
    st_cost = np.full(a.shape, -1, dtype=np.int16)
    for j, y in enumerate(Y):
        for i, x in enumerate(X):
            c = static.cell(x, y)
            if c is not None:
                st_cost[j, i] = static.data[c[1], c[0]]
    lethal = a >= 100
    phantom = lethal & (st_cost == 0)           # o criterio de falhas.csv
    infl_ph = lethal & (st_cost > 0) & (st_cost < 253)   # letal da camada de obstaculos sobre a inflacao
    ext = (ox, ox + info.width * res, oy, oy + info.height * res)

    fig, ax = plt.subplots(figsize=(12, 4.8))
    infl = np.ma.masked_where((a <= 0) | lethal, a)
    ax.imshow(np.where(img < 128, 90, 255), cmap='gray', vmin=0, vmax=255, extent=extent,
              origin='upper', interpolation='nearest', zorder=0)
    im = ax.imshow(infl, cmap='YlGnBu', vmin=1, vmax=99, alpha=0.75, extent=ext, origin='lower',
                   interpolation='nearest', zorder=1)
    ax.imshow(np.ma.masked_where(~infl_ph, infl_ph), cmap=ListedColormap(['#ff9f1c']),
              extent=ext, origin='lower', interpolation='nearest', zorder=2)
    ax.imshow(np.ma.masked_where(~(lethal & ~phantom & ~infl_ph), lethal), cmap=ListedColormap(['#222222']),
              extent=ext, origin='lower', interpolation='nearest', zorder=2)
    ax.imshow(np.ma.masked_where(~phantom, phantom), cmap=ListedColormap(['#e8000b']),
              extent=ext, origin='lower', interpolation='nearest', zorder=3)
    bump = F.bump_geometry()
    (bx0, bx1), (by0, by1) = bump['x'], bump['y']
    ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=False, ls=':', lw=1.4, ec='tab:purple',
                           zorder=4, label='lombada'))
    ax.plot(traj[:, 0], traj[:, 1], '-', color='0.35', lw=1.2, label='trajeto até a falha', zorder=5)
    pl = np.array(plan)
    ax.plot(pl[:, 0], pl[:, 1], '-', color='tab:green', lw=2.0, label=f'plano vigente (t = {tp - t0:.1f} s)',
            zorder=6)
    ax.plot(*pv, 'o', ms=10, mfc='tab:blue', mec='k', label='robô (pose verdadeira)', zorder=7)
    ax.plot(*pa, 'o', ms=10, mfc='none', mec='tab:blue', mew=2, label='robô (AMCL)', zorder=7)
    ax.plot([], [], 's', color='#e8000b', label='letal, estático livre (fantasma)')
    ax.plot([], [], 's', color='#ff9f1c', label='letal, estático só inflação')
    ax.plot([], [], 's', color='#222222', label='letal no mapa estático')
    ax.set_xlim(2.0, 13.0)
    ax.set_ylim(5.6, 8.4)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.set_label('custo (OccupancyGrid, 1–99)')
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=9, frameon=False)
    ax.set_title(f'E8, {cfg} {run} ({f["par"]}): costmap global em t = {tc - t0:.1f} s, primeira falha de '
                 f'\nprogresso em t = {tf - t0:.1f} s ({f["parte_lombada"]}); {n} células fantasmas, '
                 f'a {dmin:.2f} m do robô; erro do AMCL {float(f["erro_amcl_na_falha_m"]):.2f} m', fontsize=10)
    out = os.path.join(OUT, f'e8_falha_{cfg}_{run}.png')
    fig.savefig(out, dpi=DPI, bbox_inches='tight')
    plt.close(fig)
    print(out, f'fantasmas {n} (falhas.csv: {f["fantasmas_global"]}), faixa {box}')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--falha', default='orig_sem/S4S2_2', help='<config>/<run> da figura da falha')
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    img, extent = load_map()
    fld = load_field(os.path.join(BRINGUP, 'config', 'field_warehouse.yaml'))
    figura_s3s1(img, extent, fld, stations())
    figura_falha(img, extent, args.falha)


if __name__ == '__main__':
    main()
