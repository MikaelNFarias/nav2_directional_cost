#!/usr/bin/env python3
"""Imagem de conferencia do campo do anel de circulacao (I3.4).

Le o arquivo do campo gravado (field_ring.yaml/.bin) e o mapa, e desenha as setas
kappa * e sobre o mapa: o salao inteiro em cima e os quatro cantos do anel ampliados
embaixo (uma seta a cada 0,10 m). Imprime kappa e a direcao da seta no centro de cada
canto e confere, ao longo da linha central do anel, que kappa = 1 e que a seta nunca
desvia mais de 45 graus do sentido da volta (anti-horario).

Uso (da raiz do pacote directional_cost_bringup):
    python3 scripts/plot_ring_field.py --out ../docs/evidencias/I3/campo_anel.png
"""
import argparse
import math
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402

PKG_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
try:
    import directional_cost_core  # noqa: F401
except ImportError:          # workspace nao carregado: usa o pacote irmao no codigo-fonte
    sys.path.insert(0, os.path.join(os.path.dirname(PKG_DIR), 'directional_cost_core'))

from directional_cost_core.directional_field import load_field, read_pgm  # noqa: E402
from directional_cost_core.rules import load_rules  # noqa: E402

# Cantos do anel: nome -> (centro do quadrado de cruzamento, janela ampliada (x0, x1, y0, y1)).
# Centros = cruzamento das linhas centrais de rules_ring.yaml.
CORNERS = {
    'noroeste (norte -x -> oeste -y)': ((2.25, 7.2), (0.0, 4.0, 5.6, 8.0)),
    'nordeste (leste +y -> norte -x)': ((14.25, 7.2), (11.0, 15.0, 5.6, 8.0)),
    'sudoeste (oeste -y -> sul +x)': ((2.25, 0.8), (0.0, 4.0, 0.0, 2.4)),
    'sudeste (sul +x -> leste +y)': ((14.25, 0.8), (11.0, 15.0, 0.0, 2.4)),
}


def cell(fld, x, y):
    g = fld.grid
    return (math.floor((y - g.origin_y) / g.resolution), math.floor((x - g.origin_x) / g.resolution))


def centerline_check(fld, rules):
    """kappa minimo e maior desvio da seta para o sentido da volta ao longo da linha central."""
    c = {r.name: r for r in rules.corridors}
    xw, xe = c['oeste'].p0[0], c['leste'].p0[0]
    ys, yn = c['sul'].p0[1], c['norte'].p0[1]
    step = 0.01
    legs = [(np.arange(xw, xe, step), None, ys, 0.0), (None, np.arange(ys, yn, step), xe, 90.0),
            (np.arange(xe, xw, -step), None, yn, 180.0), (None, np.arange(yn, ys, -step), xw, -90.0)]
    kmin, dmax, n = np.inf, 0.0, 0
    for xs, ysq, fixed, heading in legs:
        pts = [(x, fixed) for x in xs] if xs is not None else [(fixed, y) for y in ysq]
        for x, y in pts:
            j, i = cell(fld, x + 1e-4, y + 1e-4)
            e = fld.e[j, i]
            ang = math.degrees(math.atan2(e[1], e[0]))
            kmin = min(kmin, fld.kappa[j, i])
            dmax = max(dmax, abs((ang - heading + 180.0) % 360.0 - 180.0))
            n += 1
    return n, kmin, dmax


def draw(ax, fld, img, extent, window, step, width):
    g = fld.grid
    ax.imshow(img, cmap='gray', vmin=0, vmax=255, extent=extent, origin='upper', interpolation='nearest')
    km = np.ma.masked_where(fld.kappa <= 0, fld.kappa)
    im = ax.imshow(km, cmap='viridis', vmin=0, vmax=1, alpha=0.55, extent=extent, origin='lower',
                   interpolation='nearest')
    X, Y = g.cell_centers()
    sel = (slice(step // 2, None, step), slice(step // 2, None, step))
    U, V = (fld.kappa * fld.e[..., 0])[sel], (fld.kappa * fld.e[..., 1])[sel]
    Xs, Ys = X[sel], Y[sel]
    on = (np.hypot(U, V) > 0.02) & (Xs >= window[0]) & (Xs <= window[1]) & (Ys >= window[2]) & (Ys <= window[3])
    ax.quiver(Xs[on], Ys[on], U[on], V[on], angles='xy', scale_units='xy',
              scale=1.0 / (0.85 * step * g.resolution), width=width, color='black')
    ax.set_xlim(window[0], window[1])
    ax.set_ylim(window[2], window[3])
    ax.set_aspect('equal')
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--field', default=os.path.join(PKG_DIR, 'config', 'field_ring.yaml'))
    ap.add_argument('--rules', default=os.path.join(PKG_DIR, 'config', 'rules_ring.yaml'))
    ap.add_argument('--map', default=os.path.join(PKG_DIR, 'maps', 'warehouse.yaml'))
    ap.add_argument('--out', default=os.path.join(os.path.dirname(PKG_DIR), 'docs', 'evidencias', 'I3',
                                                  'campo_anel.png'))
    args = ap.parse_args()

    fld = load_field(args.field)
    rules = load_rules(args.rules)
    with open(args.map) as f:
        image = yaml.safe_load(f)['image']
    img = read_pgm(image if os.path.isabs(image) else os.path.join(os.path.dirname(args.map), image))
    g = fld.grid
    extent = (g.origin_x, g.origin_x + g.width * g.resolution, g.origin_y, g.origin_y + g.height * g.resolution)

    for name, ((x, y), _) in CORNERS.items():
        j, i = cell(fld, x + 1e-4, y + 1e-4)
        e = fld.e[j, i]
        print(f'canto {name}: centro ({x}, {y}), kappa {fld.kappa[j, i]:.3f}, '
              f'seta ({e[0]:+.3f}, {e[1]:+.3f}) = {math.degrees(math.atan2(e[1], e[0])):+.1f} graus')
    n, kmin, dmax = centerline_check(fld, rules)
    print(f'linha central do anel: {n} pontos, kappa minimo {kmin:.3f}, maior desvio da seta para o '
          f'sentido da volta {dmax:.1f} graus (45 so nos cantos)')

    fig = plt.figure(figsize=(14, 13.5))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.55, 1.0, 1.0], hspace=0.28, wspace=0.08)
    ax = fig.add_subplot(gs[0, :])
    im = draw(ax, fld, img, extent, extent, 4, 0.0018)
    for c in rules.corridors:
        ax.plot(*zip(c.p0, c.p1), ls=':', lw=0.8, color='white')
        mx, my = (c.p0[0] + c.p1[0]) / 2, (c.p0[1] + c.p1[1]) / 2
        ax.text(mx, my, c.name, ha='center', va='center', fontsize=12, weight='bold', color='tab:red',
                bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.8))
    ax.text(7.0, 4.0, 'corredor B: sem regra', ha='center', va='center', fontsize=11, color='tab:red',
            bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='none', alpha=0.8))
    for name, (_, w) in CORNERS.items():
        ax.add_patch(plt.Rectangle((w[0], w[2]), w[1] - w[0], w[3] - w[2], fill=False, ls='--', lw=1.0,
                                   color='tab:orange'))
    ax.set_xlabel('x [m]')
    ax.set_ylabel('y [m]')
    ax.set_title(f'Campo do anel de circulacao (anti-horario): setas kappa*e a cada {4 * g.resolution:.2f} m, '
                 f'cor = kappa; beta = {fld.beta} m\n{os.path.basename(args.field)} '
                 f'(regras {os.path.basename(args.rules)}); tracejado laranja = cantos ampliados abaixo')
    fig.colorbar(im, ax=ax, fraction=0.02, pad=0.01, label='kappa')

    for k, (name, ((x, y), w)) in enumerate(CORNERS.items()):
        a = fig.add_subplot(gs[1 + k // 2, k % 2])
        draw(a, fld, img, extent, w, 2, 0.003)
        a.plot(x, y, marker='o', ms=6, mfc='none', mec='tab:red', mew=1.5)
        j, i = cell(fld, x + 1e-4, y + 1e-4)
        e = fld.e[j, i]
        a.set_title(f'canto {name}\nno centro ({x}, {y}): kappa {fld.kappa[j, i]:.2f}, seta '
                    f'{math.degrees(math.atan2(e[1], e[0])):+.0f} graus; setas a cada {2 * g.resolution:.2f} m',
                    fontsize=10)
        a.set_xlabel('x [m]')
        a.set_ylabel('y [m]')

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    fig.savefig(args.out, dpi=120, bbox_inches='tight')
    print(f'imagem salva em {args.out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
