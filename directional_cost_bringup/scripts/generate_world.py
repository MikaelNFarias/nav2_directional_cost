#!/usr/bin/env python3
"""Gera o mundo do Gazebo, o mapa do Nav2 e as estacoes a partir de warehouse_spec.yaml.

Uso (a partir de qualquer pasta):
    python3 generate_world.py [--spec SPEC] [--out-dir PASTA_DO_PACOTE]

Por padrao le config/warehouse_spec.yaml e escreve, dentro do pacote
directional_cost_bringup:
    worlds/warehouse.world   mundo do Gazebo Classic (SDF 1.6)
    maps/warehouse.pgm       mapa de ocupacao (paredes, estantes e paletes; por padrao
                             so o contorno e ocupado e o interior fica desconhecido)
    maps/warehouse.yaml      metadados do mapa para o map_server
    config/stations.yaml     estacoes (nome, x, y, yaw)

As rampas sao espaco livre no mapa: so existem no Gazebo.
"""

import argparse
import math
import os
import sys

import yaml

PKG_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))

FREE = 254
OCCUPIED = 0
UNKNOWN = 205


# ---------------------------------------------------------------------------
# Leitura e validacao da especificacao
# ---------------------------------------------------------------------------

class SpecError(ValueError):
    pass


def load_spec(path):
    with open(path) as f:
        spec = yaml.safe_load(f)
    for key in ('hall', 'walls', 'shelves', 'pallets', 'ramps', 'stations', 'map'):
        if key not in spec:
            raise SpecError(f'chave obrigatoria ausente na especificacao: {key}')
    return spec


def interval(v, what):
    lo, hi = float(v[0]), float(v[1])
    if not hi > lo:
        raise SpecError(f'{what}: intervalo invalido {v}')
    return lo, hi


def rect(x, y, what):
    return (*interval(x, what + '.x'), *interval(y, what + '.y'))


def wall_rects(spec):
    sx, sy = float(spec['hall']['size_x']), float(spec['hall']['size_y'])
    t = float(spec['walls']['thickness'])
    return [
        ('wall_south', (0.0, sx, 0.0, t)),
        ('wall_north', (0.0, sx, sy - t, sy)),
        ('wall_west', (0.0, t, t, sy - t)),
        ('wall_east', (sx - t, sx, t, sy - t)),
    ]


def shelf_rects(spec):
    return [(s['name'], rect(s['x'], s['y'], s['name']), float(s['height']))
            for s in spec['shelves']]


def pallet_rects(spec):
    px, py, pz = (float(v) for v in spec['pallets']['size'])
    out = []
    for i, (cx, cy) in enumerate(spec['pallets']['centers'], start=1):
        out.append((f'pallet_{i}', (cx - px / 2, cx + px / 2, cy - py / 2, cy + py / 2), pz))
    return out


def ramp_profile(r):
    """Retorna as tres partes do perfil (subida, plano, descida) ao longo do eixo."""
    name = r['name']
    if r['axis'] not in ('x', 'y'):
        raise SpecError(f'{name}: axis deve ser "x" ou "y"')
    a, b = interval(r['along'], name + '.along')
    interval(r['across'], name + '.across')
    h = float(r['height'])
    th0 = math.radians(float(r['slope_start_deg']))
    th1 = math.radians(float(r['slope_end_deg']))
    if h <= 0 or not (0 < th0 < math.pi / 2) or not (0 < th1 < math.pi / 2):
        raise SpecError(f'{name}: altura e angulos devem ser positivos (angulos < 90)')
    l0, l1 = h / math.tan(th0), h / math.tan(th1)
    plateau = (b - a) - l0 - l1
    if plateau < -1e-9:
        raise SpecError(
            f'{name}: as rampas ({l0:.3f} m + {l1:.3f} m) nao cabem em {b - a:.3f} m; '
            'aumente "along" ou os angulos, ou reduza a altura')
    return {'a': a, 'b': b, 'h': h, 'l0': l0, 'l1': l1,
            'p0': a + l0, 'p1': b - l1, 'plateau': max(plateau, 0.0)}


# ---------------------------------------------------------------------------
# Mundo do Gazebo (SDF)
# ---------------------------------------------------------------------------

def f(v):
    """Numero curto para o SDF (ate 6 casas, sem zeros sobrando)."""
    s = f'{float(v):.6f}'.rstrip('0').rstrip('.')
    return '0' if s in ('', '-0') else s


def box_xml(name, pose, size, color, surface=''):
    x, y, z, roll, pitch, yaw = pose
    p = ' '.join(f(v) for v in (x, y, z, roll, pitch, yaw))
    s = ' '.join(f(v) for v in size)
    r, g, bl = color
    c = f'{r} {g} {bl} 1'
    return f"""
        <collision name="{name}_collision">
          <pose>{p}</pose>
          <geometry><box><size>{s}</size></box></geometry>{surface}
        </collision>
        <visual name="{name}_visual">
          <pose>{p}</pose>
          <geometry><box><size>{s}</size></box></geometry>
          <material><ambient>{c}</ambient><diffuse>{c}</diffuse></material>
        </visual>"""


def static_model(name, body):
    return f"""
    <model name="{name}">
      <static>true</static>
      <link name="link">{body}
      </link>
    </model>"""


def block(name, rc, z0, height, color):
    x0, x1, y0, y1 = rc
    return box_xml(name, ((x0 + x1) / 2, (y0 + y1) / 2, z0 + height / 2, 0, 0, 0),
                   (x1 - x0, y1 - y0, height), color)


def slab(name, axis, u_low, u_high, rising, h, across, t, e, color, surface):
    """Placa inclinada cuja face de cima vai de (u_low, 0) a (u_high, h) ou o inverso.

    A placa e prolongada e metros para baixo do chao na ponta baixa, para nao
    deixar degrau; a ponta alta termina exatamente na borda do plano.
    """
    run = u_high - u_low
    th = math.atan2(h, run)
    c, s = math.cos(th), math.sin(th)
    if rising:   # sobe no sentido +u: baixo em u_low
        p_low = (u_low - e * c, -e * s)
        p_high = (u_high, h)
        n = (-s, c)
        ang = th
    else:        # desce no sentido +u: baixo em u_high
        p_low = (u_high + e * c, -e * s)
        p_high = (u_low, h)
        n = (s, c)
        ang = -th
    mid = ((p_low[0] + p_high[0]) / 2, (p_low[1] + p_high[1]) / 2)
    cu, cz = mid[0] - t / 2 * n[0], mid[1] - t / 2 * n[1]
    length = math.hypot(run, h) + e
    w0, w1 = across
    cw, width = (w0 + w1) / 2, w1 - w0
    if axis == 'x':
        # rotacao em torno de +y: pitch negativo faz +x subir
        return box_xml(name, (cu, cw, cz, 0, -ang, 0), (length, width, t), color, surface)
    # rotacao em torno de +x: roll positivo faz +y subir
    return box_xml(name, (cw, cu, cz, ang, 0, 0), (width, length, t), color, surface)


def ramp_xml(r, prof, rs):
    t = float(rs['slab_thickness'])
    surface = f"""
          <surface>
            <friction><ode><mu>{f(float(rs['mu']))}</mu><mu2>{f(float(rs['mu2']))}</mu2></ode></friction>
          </surface>"""
    color = (0.95, 0.55, 0.1)
    across = interval(r['across'], r['name'])
    h, e = prof['h'], 0.05
    body = slab(r['name'] + '_start', r['axis'], prof['a'], prof['p0'], True,
                h, across, t, e, color, surface)
    if prof['plateau'] > 1e-6:
        u0, u1 = prof['p0'], prof['p1']
        w0, w1 = across
        if r['axis'] == 'x':
            pose, size = ((u0 + u1) / 2, (w0 + w1) / 2, h / 2, 0, 0, 0), (u1 - u0, w1 - w0, h)
        else:
            pose, size = ((w0 + w1) / 2, (u0 + u1) / 2, h / 2, 0, 0, 0), (w1 - w0, u1 - u0, h)
        body += box_xml(r['name'] + '_plateau', pose, size, color, surface)
    body += slab(r['name'] + '_end', r['axis'], prof['p1'], prof['b'], False,
                 h, across, t, e, color, surface)
    return static_model(r['name'], body)


def build_world(spec):
    wall_h = float(spec['walls']['height'])
    walls = ''.join(block(n, rc, 0.0, wall_h, (0.6, 0.6, 0.6)) for n, rc in wall_rects(spec))
    shelves = ''.join(block(n, rc, 0.0, h, (0.2, 0.35, 0.7)) for n, rc, h in shelf_rects(spec))
    pallets = ''.join(block(n, rc, 0.0, h, (0.55, 0.4, 0.2)) for n, rc, h in pallet_rects(spec))
    ramps = ''.join(ramp_xml(r, ramp_profile(r), spec['ramp_surface']) for r in spec['ramps'])
    sx, sy = float(spec['hall']['size_x']), float(spec['hall']['size_y'])

    return f"""<?xml version="1.0"?>
<!-- GERADO por directional_cost_bringup/scripts/generate_world.py a partir de
     config/warehouse_spec.yaml. Nao edite a mao: mude a especificacao e gere de novo. -->
<sdf version="1.6">
  <world name="warehouse">
    <include><uri>model://ground_plane</uri></include>
    <include><uri>model://sun</uri></include>

    <physics type="ode">
      <real_time_update_rate>1000.0</real_time_update_rate>
      <max_step_size>0.001</max_step_size>
      <real_time_factor>1</real_time_factor>
    </physics>

    <!-- Servicos /gazebo/get_entity_state e /gazebo/set_entity_state (pose real nos testes) -->
    <plugin name="gazebo_ros_state" filename="libgazebo_ros_state.so">
      <ros><namespace>/gazebo</namespace></ros>
      <update_rate>20.0</update_rate>
    </plugin>

    <gui fullscreen="0">
      <camera name="user_camera">
        <pose>{f(sx / 2)} {f(-sy * 0.6)} {f(sy * 1.3)} 0 0.9 1.5708</pose>
      </camera>
    </gui>
{static_model('walls', walls)}
{static_model('shelves', shelves)}
{static_model('pallets', pallets)}
{ramps}
  </world>
</sdf>
"""


# ---------------------------------------------------------------------------
# Mapa do Nav2
# ---------------------------------------------------------------------------

def build_map(spec):
    m = spec['map']
    res = float(m['resolution'])
    ox, oy = float(m['origin'][0]), float(m['origin'][1])
    sx, sy = float(spec['hall']['size_x']), float(spec['hall']['size_y'])
    width = int(round((sx - ox) / res))
    height = int(round((sy - oy) / res))
    obstacles = [rc for _, rc in wall_rects(spec)]
    obstacles += [rc for _, rc, _ in shelf_rects(spec)]
    obstacles += [rc for _, rc, _ in pallet_rects(spec)]

    # "outline": so a borda do obstaculo e ocupada e o interior fica desconhecido,
    # como num mapa feito por SLAM. Com o interior cheio, o modelo likelihood_field
    # do AMCL aceita particulas dentro das estantes (os feixes terminam "em obstaculo")
    # e a localizacao escorrega para dentro delas nos corredores longos.
    style = m.get('obstacle_style', 'outline')
    if style not in ('outline', 'filled'):
        raise SpecError('map.obstacle_style deve ser "outline" ou "filled"')
    border = float(m.get('outline_thickness', 0.1))

    pixels = bytearray(width * height)
    for row in range(height):
        y = oy + (height - row - 0.5) * res      # linha 0 do PGM = topo do mapa
        for col in range(width):
            x = ox + (col + 0.5) * res
            value = FREE
            for x0, x1, y0, y1 in obstacles:
                if not (x0 <= x < x1 and y0 <= y < y1):
                    continue
                depth = min(x - x0, x1 - x, y - y0, y1 - y)
                if style == 'filled' or depth < border:
                    value = OCCUPIED
                    break
                value = UNKNOWN
            pixels[row * width + col] = value
    pgm = f'P5\n{width} {height}\n255\n'.encode() + bytes(pixels)

    meta = {
        'image': 'warehouse.pgm',
        'mode': 'trinary',
        'resolution': res,
        'origin': [ox, oy, float(m['origin'][2])],
        'negate': 0,
        'occupied_thresh': float(m['occupied_thresh']),
        'free_thresh': float(m['free_thresh']),
    }
    return pgm, meta, (width, height)


# ---------------------------------------------------------------------------
# Estacoes
# ---------------------------------------------------------------------------

def build_stations(spec):
    out = []
    for s in spec['stations']:
        yaw_deg = float(s['yaw_deg'])
        out.append({'name': s['name'], 'x': float(s['x']), 'y': float(s['y']),
                    'yaw': round(math.radians(yaw_deg), 6), 'yaw_deg': yaw_deg})
    return {'stations': out}


def check_stations(spec, stations):
    """Avisa se alguma estacao cai dentro de um obstaculo."""
    obstacles = [(n, rc) for n, rc in wall_rects(spec)]
    obstacles += [(n, rc) for n, rc, _ in shelf_rects(spec)]
    obstacles += [(n, rc) for n, rc, _ in pallet_rects(spec)]
    for s in stations['stations']:
        for n, (x0, x1, y0, y1) in obstacles:
            if x0 <= s['x'] <= x1 and y0 <= s['y'] <= y1:
                raise SpecError(f'estacao {s["name"]} esta dentro de {n}')


# ---------------------------------------------------------------------------

def write(path, data, mode='w'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode) as fh:
        fh.write(data)
    print(f'  escrito: {path}')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--spec', default=os.path.join(PKG_DIR, 'config', 'warehouse_spec.yaml'))
    ap.add_argument('--out-dir', default=PKG_DIR,
                    help='pasta onde ficam worlds/, maps/ e config/ (padrao: o pacote)')
    args = ap.parse_args(argv)

    try:
        spec = load_spec(args.spec)
        profiles = [(r['name'], ramp_profile(r)) for r in spec['ramps']]
        world = build_world(spec)
        pgm, meta, (w, h) = build_map(spec)
        stations = build_stations(spec)
        check_stations(spec, stations)
    except SpecError as exc:
        sys.exit(f'Erro na especificacao: {exc}')

    print(f'Especificacao: {args.spec}')
    for name, p in profiles:
        print(f'  {name}: subida {p["l0"]:.3f} m, plano {p["plateau"]:.3f} m, '
              f'descida {p["l1"]:.3f} m, altura {p["h"]:.3f} m')
    print(f'  mapa: {w} x {h} celulas de {meta["resolution"]} m')

    out = args.out_dir
    write(os.path.join(out, 'worlds', 'warehouse.world'), world)
    write(os.path.join(out, 'maps', 'warehouse.pgm'), pgm, 'wb')
    header = ('# GERADO por scripts/generate_world.py a partir de config/warehouse_spec.yaml.\n')
    write(os.path.join(out, 'maps', 'warehouse.yaml'),
          header + yaml.safe_dump(meta, sort_keys=False))
    write(os.path.join(out, 'config', 'stations.yaml'),
          header + '# yaw em radianos (yaw_deg so para leitura).\n'
          + yaml.safe_dump(stations, sort_keys=False))


if __name__ == '__main__':
    main()
