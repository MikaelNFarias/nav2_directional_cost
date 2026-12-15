#!/usr/bin/env python3
"""Congela o costmap global da simulacao num arquivo do repositorio (I6.1).

Com a simulacao no modo planejamento ja rodando
(ros2 launch directional_cost_bringup simulation.launch.py planning_mode:=true),
le uma mensagem de /global_costmap/costmap_raw (nav2_msgs/Costmap: valores 0-255,
os mesmos que o planejador ve) e grava:

- <out>.bin: uint8, size_y x size_x, indice i + j * size_x (linha 0 = menor y), como
  Costmap2D::getCharMap();
- <out>.yaml: grade (resolucao como o costmap a usa, origem, tamanho), quadro, camada,
  contagens por valor e de onde veio.

Confere que a grade e a do mapa (maps/warehouse.yaml) e imprime a faixa de custo zero
dos corredores A, B e C nos cortes x = 4, 7 e 10 m (para comparar com o I9c).

Uso (com o workspace carregado):
    python3 experiments/scripts/capture_costmap.py \
        --out experiments/data/costmap_global_planning
"""
import argparse
import os
import sys

import numpy as np
import rclpy
import yaml
from nav2_msgs.msg import Costmap
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))

FREE, INSCRIBED, LETHAL, UNKNOWN = 0, 253, 254, 255


def zero_bands(grid, res, ox, oy, x):
    """Intervalos de y (bordas das celulas) com custo 0 na coluna que contem x."""
    i = int((x - ox) / res)
    col = grid[:, i]
    bands, start = [], None
    for j, v in enumerate(col):
        if v == FREE and start is None:
            start = j
        if v != FREE and start is not None:
            bands.append((oy + start * res, oy + j * res))
            start = None
    if start is not None:
        bands.append((oy + start * res, oy + len(col) * res))
    return bands


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--topic', default='/global_costmap/costmap_raw')
    ap.add_argument('--out', default=os.path.join(REPO, 'experiments', 'data', 'costmap_global_planning'))
    ap.add_argument('--map', default=os.path.join(REPO, 'directional_cost_bringup', 'maps', 'warehouse.yaml'))
    ap.add_argument('--timeout', type=float, default=30.0)
    args = ap.parse_args()

    rclpy.init()
    node = rclpy.create_node('capture_costmap')
    qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                     durability=DurabilityPolicy.TRANSIENT_LOCAL)
    got = []
    node.create_subscription(Costmap, args.topic, lambda m: got.append(m), qos)
    t0 = node.get_clock().now()
    while not got and (node.get_clock().now() - t0).nanoseconds < args.timeout * 1e9:
        rclpy.spin_once(node, timeout_sec=0.5)
    if not got:
        print(f'nenhuma mensagem em {args.topic} em {args.timeout} s', file=sys.stderr)
        return 1
    msg = got[0]
    node.destroy_node()
    rclpy.shutdown()

    md = msg.metadata
    W, H = md.size_x, md.size_y
    res = float(md.resolution)                   # float32 -> double, como o Costmap2D a usa
    ox, oy = md.origin.position.x, md.origin.position.y
    grid = np.frombuffer(bytes(msg.data), dtype=np.uint8).reshape(H, W)

    with open(args.map) as f:
        mp = yaml.safe_load(f)
    from directional_cost_core.field import read_pgm_size  # noqa: E402
    image = mp['image'] if os.path.isabs(mp['image']) else os.path.join(os.path.dirname(args.map), mp['image'])
    mw, mh = read_pgm_size(image)
    same = (W, H) == (mw, mh) and abs(res - mp['resolution']) < 1e-6 and \
        abs(ox - mp['origin'][0]) < 1e-9 and abs(oy - mp['origin'][1]) < 1e-9
    print(f'costmap {W} x {H}, resolucao {res!r}, origem ({ox}, {oy}), quadro {msg.header.frame_id}, '
          f'camada "{md.layer}"; mapa {mw} x {mh}, resolucao {mp["resolution"]}: '
          f'{"mesma grade" if same else "GRADE DIFERENTE"}')
    if not same:
        return 1

    values, counts = np.unique(grid, return_counts=True)
    hist = {int(v): int(c) for v, c in zip(values, counts)}
    print(f'celulas: livre (0) {hist.get(FREE, 0)}, inscrito (253) {hist.get(INSCRIBED, 0)}, '
          f'letal (254) {hist.get(LETHAL, 0)}, desconhecido (255) {hist.get(UNKNOWN, 0)}, '
          f'1-252 {sum(c for v, c in hist.items() if 0 < v < INSCRIBED)}')
    for x in (4.0, 7.0, 10.0):
        bands = ', '.join(f'{a:.2f}-{b:.2f} ({b - a:.2f} m)' for a, b in zero_bands(grid, res, ox, oy, x))
        print(f'  custo zero em x = {x}: y {bands}')

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    grid.tofile(args.out + '.bin')
    meta = {
        'format_version': 1,
        'description': 'costmap global congelado (modo planejamento), valores 0-255 de Costmap2D',
        'data_file': os.path.basename(args.out) + '.bin',
        'dtype': 'uint8',
        'layout': 'size_y x size_x, indice i + j * size_x, linha 0 = menor y',
        'resolution': res,
        'origin': [ox, oy],
        'size_x': W,
        'size_y': H,
        'frame_id': msg.header.frame_id,
        'layer': md.layer,
        'source': {'topic': args.topic, 'map': os.path.basename(args.map),
                   'params': 'directional_cost_bringup/config/nav2_params_burger_planning.yaml',
                   'stamp': [msg.header.stamp.sec, msg.header.stamp.nanosec]},
        'counts': {'free_0': hist.get(FREE, 0), 'inscribed_253': hist.get(INSCRIBED, 0),
                   'lethal_254': hist.get(LETHAL, 0), 'unknown_255': hist.get(UNKNOWN, 0),
                   'cost_1_252': sum(c for v, c in hist.items() if 0 < v < INSCRIBED)},
    }
    with open(args.out + '.yaml', 'w') as f:
        f.write('# GERADO por experiments/scripts/capture_costmap.py (I6.1).\n')
        yaml.safe_dump(meta, f, sort_keys=False)
    print(f'gravado em {args.out}.yaml e {args.out}.bin')
    return 0


if __name__ == '__main__':
    sys.exit(main())
