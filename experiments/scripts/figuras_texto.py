#!/usr/bin/env python3
"""Figuras finais para o texto, todas no mesmo padrao, a partir de dados ja gravados.

Padrao: sem titulo dentro da imagem; legendas em portugues, com virgula decimal e sem
codigos internos; eixos "x (m)" e "y (m)"; PNG a 300 dpi. As figuras dos planos refazem,
com os mesmos dados, cores, setas e paineis ampliados, as dos scripts originais:

- armazem_S3S1.png, armazem_S2S4.png: plot_plans_i66.py (I6.6): sem campo (referencia do
  I6.1), campo sem penalidade da linha central (I6.3) e com penalidade (I6.6), sobre o
  field_warehouse, com o corredor B ampliado;
- anel_S1S4_S4S1.png: plot_frozen_i81.py (I8.1): sem campo, campo completo (I6.6) e campo
  congelado na direcao inicial, sobre o costmap congelado e as setas do field_ring;
- e7_S4S2.png, e7_S2S4.png: e6_e7_i104.py (I10.4, E7): sem campo (E2) e campo completo
  (lambda = 2, E6), com o q e a lombada, e o corredor C ampliado;
- e8_S3S1.png: E8, S3 -> S1, trajeto executado (pose verdadeira, /gazebo/model_states, do
  envio do objetivo ao fim da tarefa) e primeiro plano, na 1a repeticao com sucesso de cada
  configuracao;
- e8_falha_lombada.png: E8, orig_sem S4S2_2: costmap global gravado logo antes da primeira
  falha de progresso (instante de falhas.csv), no corredor C, com as celulas letais
  separadas pelo custo do mapa estatico (livre = fantasma de falhas.csv; so inflacao;
  letal), a pose verdadeira e a do AMCL, o trajeto ate ali e o plano vigente.

campo_anel.png (captura do RViz) nao sai deste script; o README diz como foi feita.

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
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, 'directional_cost_core'))
sys.path.insert(0, os.path.join(REPO, 'directional_cost_experiments'))
from directional_cost_core.directional_field import (free_mask_from_map, load_field, read_pgm,  # noqa: E402
                                                     validate_field)
from directional_cost_experiments import metrics as M  # noqa: E402
import gazebo_ref_metrics_i70 as G  # noqa: E402
import gazebo_ref_falhas_i70 as F  # noqa: E402
from plot_plans_i63 import draw_field, load_run  # noqa: E402
from e6_e7_i104 import ramps  # noqa: E402

E8 = os.path.join(REPO, 'experiments', 'results', 'E8')
OUT = os.path.join(REPO, 'docs', 'evidencias', 'figuras_texto')
BRINGUP = os.path.join(REPO, 'directional_cost_bringup')
ORIG = os.path.join(REPO, 'experiments', 'reference', 'smac2d_original', 'stations')
CONFIGS = [('orig_sem', 'planejador original, sem crítico'), ('orig_critico', 'planejador original, com crítico'),
           ('campo_sem', 'planejador com campo, sem crítico'), ('campo_critico', 'planejador com campo, com crítico')]
DPI = 300
LEG = dict(fontsize=10, frameon=False)


def br(v, nd=2):
    """Numero com virgula decimal."""
    return f'{v:.{nd}f}'.replace('.', ',')


def eixos(ax, xlabel=True, ylabel=True):
    fmt = FuncFormatter(lambda v, _: f'{v:g}'.replace('.', ',').replace('-', '−'))
    ax.xaxis.set_major_formatter(fmt)
    ax.yaxis.set_major_formatter(fmt)
    if xlabel:
        ax.set_xlabel('x (m)')
    if ylabel:
        ax.set_ylabel('y (m)')


def salvar(fig, nome):
    out = os.path.join(OUT, nome)
    fig.savefig(out, dpi=DPI, bbox_inches='tight')
    plt.close(fig)
    print(out)


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def load_map():
    meta = yaml.safe_load(open(os.path.join(BRINGUP, 'maps', 'warehouse.yaml')))
    img = read_pgm(os.path.join(BRINGUP, 'maps', meta['image']))
    res, (ox, oy, _) = meta['resolution'], meta['origin']
    return img, (ox, ox + img.shape[1] * res, oy, oy + img.shape[0] * res)


def grid_extent(fld):
    g = fld.grid
    return g.resolution, g.origin_x, g.origin_y, (g.origin_x, g.origin_x + g.width * g.resolution,
                                                  g.origin_y, g.origin_y + g.height * g.resolution)


def estacoes(ax, start, goal, names=None):
    ax.plot(*start, 'o', ms=10, mfc='white', mec='black', zorder=7)
    ax.plot(*goal, '*', ms=16, mfc='gold', mec='black', zorder=7)
    if names:
        for (x, y), n in zip((start, goal), names):
            ax.text(x, y + 0.3, n, ha='center', fontsize=12, weight='bold', zorder=8)


def seta(cor, rotulo):
    return Line2D([], [], ls='none', marker=r'$\rightarrow$', ms=14, color=cor, label=rotulo)


def bruto_suave():
    return [Line2D([], [], ls='--', lw=1.0, color='0.3', label='caminho bruto da busca'),
            Line2D([], [], lw=2.2, color='0.3', label='caminho suavizado')]


# ---------------------------------------------------------------- planos (I6.6, I8.1, I10.4)

def armazem_i66(img):
    fld = load_field(os.path.join(BRINGUP, 'config', 'field_warehouse.yaml'))
    res, ox, oy, extent = grid_extent(fld)
    runs = [('sem campo', load_run(ORIG, res, ox, oy), 'tab:blue'),
            ('campo sem penalidade da linha central',
             load_run(os.path.join(REPO, 'experiments/results/I6.3/warehouse/stations'), res, ox, oy), 'tab:red'),
            ('campo com penalidade da linha central',
             load_run(os.path.join(REPO, 'experiments/results/I6.6/warehouse/stations'), res, ox, oy), 'tab:green')]
    for p in ('S3S1', 'S2S4'):
        fig, axes = plt.subplots(2, 1, figsize=(10.5, 9.8), gridspec_kw={'height_ratios': [1.0, 0.75]})
        for k, ax in enumerate(axes):
            draw_field(ax, fld, img, extent, step=6 if k == 0 else 3)
            bm = np.ma.masked_where(fld.b <= 0, fld.b)
            ax.imshow(bm, cmap='Oranges', vmin=0, vmax=1.3, alpha=0.55, extent=extent, origin='lower',
                      interpolation='nearest', zorder=1)
            for label, (summ, raw, sm), color in runs:
                ax.plot(*zip(*raw[p]), ls='--', lw=1.0, color=color, alpha=0.85, zorder=3)
                ax.plot(*zip(*sm[p]), lw=2.2, color=color, zorder=4,
                        label=f'{label} ({br(float(summ[p]["length_smoothed_m"]))} m)')
            st, gl = runs[0][1][2][p][0], runs[0][1][2][p][-1]
            ax.plot([3.0, 11.0], [4.0, 4.0], color='black', lw=0.6, ls=':', zorder=2)
            ax.set_aspect('equal')
            eixos(ax)
            if k == 0:
                estacoes(ax, st, gl, (p[:2], p[2:]))
                ax.set_xlim(extent[0], extent[1])
                ax.set_ylim(extent[2], extent[3])
                h, _ = ax.get_legend_handles_labels()
                h += bruto_suave() + [seta('0.25', 'sentido do corredor (κ·e)'),
                                      seta('tab:purple', 'subida da rampa (∇h)'),
                                      Patch(color='tab:orange', alpha=0.55, label='penalidade da linha central')]
                ax.legend(handles=h, loc='upper center', bbox_to_anchor=(0.5, -0.08), ncol=2, **LEG)
            else:
                estacoes(ax, st, gl)
                ax.set_xlim(2.5, 11.5)
                ax.set_ylim(2.9, 5.1)
        fig.tight_layout()
        salvar(fig, f'armazem_{p}.png')


def anel_i81():
    fld = load_field(os.path.join(BRINGUP, 'config', 'field_ring.yaml'))
    g = fld.grid
    res, ox, oy, extent = grid_extent(fld)
    full_dir = os.path.join(REPO, 'experiments', 'results', 'I6.6', 'ring', 'stations')
    full = load_run(full_dir, res, ox, oy)
    orig = load_run(ORIG, res, ox, oy)
    full_cost = {r['pair']: r for r in rows(os.path.join(full_dir, 'directional.csv'))}
    fig, axes = plt.subplots(2, 1, figsize=(10.5, 13))
    for ax, (pair, deg) in zip(axes, [('S1S4', 0), ('S4S1', 180)]):
        fdir = os.path.join(REPO, 'experiments', 'results', 'I8.1', f'ring_psi{deg:03d}', 'stations')
        froz = load_run(fdir, res, ox, oy)
        fcost = {r['pair']: r for r in rows(os.path.join(fdir, 'frozen_cost.csv'))}
        cm = np.fromfile(os.path.join(fdir, 'frozen_costmap.bin'), dtype=np.uint8).reshape(g.height, g.width)
        shown = np.where(cm > 252, 0, 255 - cm.astype(int))
        ax.imshow(shown, cmap='gray', vmin=0, vmax=255, extent=extent, origin='lower', interpolation='nearest')
        X, Y = g.cell_centers()
        step = 6
        sel = (slice(step // 2, None, step), slice(step // 2, None, step))
        U, V = (fld.kappa * fld.e[..., 0])[sel], (fld.kappa * fld.e[..., 1])[sel]
        on = np.hypot(U, V) > 0.02
        ax.quiver(X[sel][on], Y[sel][on], U[on], V[on], angles='xy', scale_units='xy',
                  scale=1.0 / (0.8 * step * res), width=0.0012, color='tab:olive', zorder=2)
        d = full_cost[pair]
        runs = [('sem campo', orig, 'tab:blue', float(d['orig_dcost_raw']), float(d['orig_dcost_smoothed']),
                 float(d['orig_len_smoothed_m'])),
                ('campo completo', full, 'tab:green', float(d['new_dcost_raw']), float(d['new_dcost_smoothed']),
                 float(d['new_len_smoothed_m'])),
                (f'campo congelado (ψ = {deg}°)', froz, 'tab:red', float(fcost[pair]['dcost_raw']),
                 float(fcost[pair]['dcost_smoothed']), float(fcost[pair]['len_smoothed_m']))]
        for label, (summ, raw, sm), color, cr, cs, ln in runs:
            ax.plot(*zip(*raw[pair]), ls='--', lw=1.0, color=color, alpha=0.85, zorder=3)
            ax.plot(*zip(*sm[pair]), lw=2.3, color=color, zorder=4,
                    label=f'{label}: {br(ln)} m; custo no campo {br(cr)} (bruto), {br(cs)} (suavizado)')
        estacoes(ax, orig[2][pair][0], orig[2][pair][-1], (pair[:2], pair[2:]))
        ax.set_xlim(extent[0], extent[1])
        ax.set_ylim(extent[2], extent[3])
        ax.set_aspect('equal')
        eixos(ax)
        ax.set_title(f'{"(a)" if deg == 0 else "(b)"} {pair[:2]} → {pair[2:]}', fontsize=11)
        h, _ = ax.get_legend_handles_labels()
        h += bruto_suave() + [seta('tab:olive', 'sentido do anel (κ·e)'),
                              Patch(facecolor='0.45', label=f'costmap congelado em ψ = {deg}° (mais escuro: custo maior)')]
        ax.legend(handles=h, loc='upper center', bbox_to_anchor=(0.5, -0.09), ncol=1, **LEG)
    fig.tight_layout(h_pad=3.0)
    salvar(fig, 'anel_S1S4_S4S1.png')


def e7_i104(img):
    fld = load_field(os.path.join(BRINGUP, 'config', 'field_warehouse.yaml'))
    free = free_mask_from_map(os.path.join(BRINGUP, 'maps', 'warehouse.yaml'))
    _, q, _ = validate_field(fld, free, c0=1.0)
    foot, _ = ramps()
    res, ox, oy, extent = grid_extent(fld)
    orig = load_run(os.path.join(REPO, 'experiments', 'results', 'E2', 'runs', 'stations', 'original'), res, ox, oy)
    _, raw, sm = load_run(os.path.join(REPO, 'experiments', 'results', 'E6', 'runs', 'stations', 'warehouse',
                                       'completo'), res, ox, oy)
    for p in ('S4S2', 'S2S4'):
        fig, axes = plt.subplots(2, 1, figsize=(10.5, 9.1), gridspec_kw={'height_ratios': [1.0, 0.55]})
        for k, ax in enumerate(axes):
            draw_field(ax, fld, img, extent, step=6 if k == 0 else 3)
            qm = np.ma.masked_where(q <= 0.05, q)
            ax.imshow(qm, cmap='magma_r', vmin=0, vmax=1, alpha=0.35, extent=extent, origin='lower',
                      interpolation='nearest', zorder=1)
            ax.plot(*zip(*orig[1][p]), ls='--', lw=1.0, color='tab:blue', alpha=0.8, zorder=3)
            ax.plot(*zip(*orig[2][p]), lw=1.8, color='tab:blue', zorder=4, label='sem campo')
            ax.plot(*zip(*raw[p]), ls='--', lw=1.0, color='tab:green', alpha=0.85, zorder=3)
            ax.plot(*zip(*sm[p]), lw=2.4, color='tab:green', zorder=4, label='campo completo')
            (x0, x1), (y0, y1) = foot['bump_C']
            ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec='tab:purple', lw=1.2, ls='--',
                                       zorder=5))
            ax.set_aspect('equal')
            eixos(ax)
            if k == 0:
                estacoes(ax, sm[p][0], sm[p][-1], (p[:2], p[2:]))
                ax.set_xlim(extent[0], extent[1])
                ax.set_ylim(extent[2], extent[3])
                h, _ = ax.get_legend_handles_labels()
                h += bruto_suave() + [seta('0.25', 'sentido do corredor (κ·e)'),
                                      seta('tab:purple', 'subida da rampa (∇h)'),
                                      Patch(color=plt.get_cmap('magma_r')(0.6), alpha=0.5,
                                            label='assimetria q (c0 = 1): mais escuro, maior'),
                                      Patch(fill=False, ec='tab:purple', ls='--', label='lombada')]
                ax.legend(handles=h, loc='upper center', bbox_to_anchor=(0.5, -0.08), ncol=2, **LEG)
            else:
                estacoes(ax, sm[p][0], sm[p][-1])
                ax.set_xlim(2.5, 11.5)
                ax.set_ylim(6.3, 8.0)
        fig.tight_layout()
        salvar(fig, f'e7_{p}.png')


# ---------------------------------------------------------------- E8

def run_data(config, run):
    r = next(r for r in rows(os.path.join(E8, config, 'runs.csv')) if r['run'] == run)
    return r, G.read_bag(os.path.join(E8, config, 'bags', run))


def e8_s3s1(img, extent, fld):
    fig, axs = plt.subplots(2, 2, figsize=(12, 7.6), sharex=True, sharey=True)
    st = {s['name']: (s['x'], s['y']) for s in
          yaml.safe_load(open(os.path.join(BRINGUP, 'config', 'stations.yaml')))['stations']}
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
        ax.imshow(np.where(img < 128, 90, 255), cmap='gray', vmin=0, vmax=255, extent=extent,
                  origin='upper', interpolation='nearest', zorder=0)
        X, Y = fld.grid.cell_centers()
        step = 8
        sel = (slice(step // 2, None, step), slice(step // 2, None, step))
        U, V = (fld.kappa * fld.e[..., 0])[sel], (fld.kappa * fld.e[..., 1])[sel]
        on = np.hypot(U, V) > 0.3
        ax.quiver(X[sel][on], Y[sel][on], U[on], V[on], angles='xy', scale_units='xy',
                  scale=1.0 / (0.6 * step * fld.grid.resolution), width=0.0018, color='#7fae7f', zorder=1)
        ax.plot(plan[:, 0], plan[:, 1], '--', color='tab:orange', lw=1.6, label='primeiro plano', zorder=3)
        ax.plot(traj[:, 0], traj[:, 1], '-', color='tab:blue', lw=1.8, label='trajeto executado', zorder=4)
        estacoes(ax, st['S3'], st['S1'], ('S3', 'S1'))
        ax.set_title(f'{nome}\n{br(float(m["tempo_s"]), 1)} s; {br(float(m["distancia_m"]))} m; '
                     f'contramão {br(float(m["contramao_trajeto_m"]))} m', fontsize=10)
        ax.set_xlim(extent[0], extent[1])
        ax.set_ylim(extent[2], extent[3])
        ax.set_aspect('equal')
        eixos(ax, xlabel=ax in axs[1], ylabel=ax in axs[:, 0])
    h, _ = axs[0, 0].get_legend_handles_labels()
    h.append(seta('#7fae7f', 'sentido dos corredores'))
    fig.legend(handles=h, loc='lower center', ncol=3, **LEG)
    fig.tight_layout(rect=(0, 0.04, 1, 1), h_pad=2.0)
    salvar(fig, 'e8_S3S1.png')


def e8_falha(img, extent, falha):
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
    tp, plan = [(t, pts) for t, pts in b['/plan'] if len(pts) > 1 and t <= tf][-1]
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
    phantom = lethal & (st_cost == 0)                     # o criterio de falhas.csv
    infl_ph = lethal & (st_cost > 0) & (st_cost < 253)    # letal da camada de obstaculos sobre a inflacao
    ext = (ox, ox + info.width * res, oy, oy + info.height * res)

    fig, ax = plt.subplots(figsize=(12, 4.8))
    ax.imshow(np.where(img < 128, 90, 255), cmap='gray', vmin=0, vmax=255, extent=extent,
              origin='upper', interpolation='nearest', zorder=0)
    im = ax.imshow(np.ma.masked_where((a <= 0) | lethal, a), cmap='YlGnBu', vmin=1, vmax=99, alpha=0.75,
                   extent=ext, origin='lower', interpolation='nearest', zorder=1)
    for mask, cor, z in ((infl_ph, '#ff9f1c', 2), (lethal & ~phantom & ~infl_ph, '#222222', 2), (phantom, '#e8000b', 3)):
        ax.imshow(np.ma.masked_where(~mask, mask), cmap=ListedColormap([cor]), extent=ext, origin='lower',
                  interpolation='nearest', zorder=z)
    bump = F.bump_geometry()
    (bx0, bx1), (by0, by1) = bump['x'], bump['y']
    ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=False, ls=':', lw=1.4, ec='tab:purple',
                           zorder=4, label='lombada'))
    ax.plot(traj[:, 0], traj[:, 1], '-', color='0.35', lw=1.2, label='trajeto até a falha', zorder=5)
    pl = np.array(plan)
    ax.plot(pl[:, 0], pl[:, 1], '-', color='tab:green', lw=2.0, label='plano vigente', zorder=6)
    ax.plot(*pv, 'o', ms=10, mfc='tab:blue', mec='k', label='robô (pose verdadeira)', zorder=7)
    ax.plot(*pa, 'o', ms=10, mfc='none', mec='tab:blue', mew=2, label='robô (AMCL)', zorder=7)
    ax.plot([], [], 's', color='#e8000b', label='letal, mapa estático livre (obstáculo fantasma)')
    ax.plot([], [], 's', color='#ff9f1c', label='letal, mapa estático só com inflação')
    ax.plot([], [], 's', color='#222222', label='letal no mapa estático')
    ax.set_xlim(2.0, 13.0)
    ax.set_ylim(5.6, 8.4)
    ax.set_aspect('equal')
    eixos(ax)
    from mpl_toolkits.axes_grid1 import make_axes_locatable
    cax = make_axes_locatable(ax).append_axes('right', size='1.5%', pad=0.1)
    cb = fig.colorbar(im, cax=cax)
    cb.set_label('custo no costmap global')
    cb.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}'))
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=3, **LEG)
    salvar(fig, 'e8_falha_lombada.png')
    print(f'  {cfg} {run}: costmap em t = {tc - t0:.1f} s, falha em t = {tf - t0:.1f} s, plano de t = {tp - t0:.1f} s; '
          f'fantasmas {n} (falhas.csv: {f["fantasmas_global"]}), a {dmin:.2f} m, faixa {box}; '
          f'erro do AMCL {float(f["erro_amcl_na_falha_m"]):.2f} m')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--falha', default='orig_sem/S4S2_2', help='<config>/<run> da figura da falha')
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    img, extent = load_map()
    armazem_i66(img)
    anel_i81()
    e7_i104(img)
    e8_s3s1(img, extent, load_field(os.path.join(BRINGUP, 'config', 'field_warehouse.yaml')))
    e8_falha(img, extent, args.falha)


if __name__ == '__main__':
    main()
