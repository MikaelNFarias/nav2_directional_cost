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


def ramp_profile(r, segments):
    """Perfil da rampa ao longo do eixo como polilinha [(u, z), ...].

    Subida reta com slope_start_deg, plano na altura height e descida reta com
    slope_end_deg. Cada uma das quatro quinas e trocada por uma concordancia
    parabolica (curva vertical) de comprimento transition_length, centrada na quina:
    a inclinacao varia linearmente de um trecho para o outro, discretizada em
    "segments" segmentos retos. As concordancias das pontas comecam/terminam
    exatamente em along[0] e along[1].
    """
    name = r['name']
    if r['axis'] not in ('x', 'y'):
        raise SpecError(f'{name}: axis deve ser "x" ou "y"')
    a, b = interval(r['along'], name + '.along')
    interval(r['across'], name + '.across')
    h = float(r['height'])
    th0 = math.radians(float(r['slope_start_deg']))
    th1 = math.radians(float(r['slope_end_deg']))
    lt = float(r.get('transition_length', 0.0))
    if h <= 0 or not (0 < th0 < math.pi / 2) or not (0 < th1 < math.pi / 2):
        raise SpecError(f'{name}: altura e angulos devem ser positivos (angulos < 90)')
    if lt < 0:
        raise SpecError(f'{name}: transition_length nao pode ser negativo')
    l0, l1 = h / math.tan(th0), h / math.tan(th1)
    plateau = (b - a) - lt - l0 - l1      # plano entre as quinas de cima
    if plateau < -1e-9:
        raise SpecError(
            f'{name}: as rampas ({l0:.3f} m + {l1:.3f} m) e a concordancia ({lt:.3f} m) '
            f'nao cabem em {b - a:.3f} m; aumente "along" ou os angulos, ou reduza a '
            'altura ou transition_length')
    for what, length in (('subida', l0), ('descida', l1), ('plano', plateau)):
        if length + 1e-9 < lt:
            raise SpecError(
                f'{name}: transition_length ({lt:.3f} m) maior que o trecho de {what} '
                f'({length:.3f} m); as concordancias se sobreporiam')
    m0, m1 = math.tan(th0), -math.tan(th1)
    c0 = a + lt / 2
    c1, c3 = c0 + l0, b - lt / 2
    c2 = c3 - l1
    corners = [(c0, 0.0, 0.0, m0), (c1, h, m0, 0.0), (c2, h, 0.0, m1), (c3, 0.0, m1, 0.0)]
    pts = []
    for c, zc, mi, mo in corners:
        if lt <= 1e-9:
            pts.append((c, zc))
            continue
        for k in range(segments + 1):
            u = c - lt / 2 + k * lt / segments
            z = zc + mi * (u - c) + (mo - mi) * (u - (c - lt / 2)) ** 2 / (2 * lt)
            pts.append((u, max(0.0, min(h, z))))
    clean = [pts[0]]
    for q in pts[1:]:
        if abs(q[0] - clean[-1][0]) > 1e-9:
            clean.append(q)
    slopes = [math.degrees(math.atan2(abs(z1 - z0), u1 - u0))
              for (u0, z0), (u1, z1) in zip(clean, clean[1:])]
    return {'a': a, 'b': b, 'h': h, 'l0': l0, 'l1': l1, 'lt': lt,
            'plateau': max(plateau - lt, 0.0), 'points': clean,
            'max_slope_deg': max(slopes), 'n_segments': len(clean) - 1}


def guardrail_rects(spec, omitted=None):
    """Guarda-corpos dos dois lados de cada rampa, por fora da largura, em todo o comprimento.

    Um guarda-corpo que fica inteiro dentro de uma parede ou estante pelo menos tao
    alta e omitido: nao muda o mapa nem o mundo, e no Gazebo suas faces coplanares
    com o obstaculo aparecem como listras (z-fighting). Se "omitted" for uma lista,
    os nomes omitidos sao acrescentados a ela.
    """
    g = spec.get('guardrails', {})
    t, h, out = float(g.get('thickness', 0.05)), float(g.get('height', 0.3)), []
    hosts = [(rc, float(spec['walls']['height'])) for _, rc in wall_rects(spec)]
    hosts += [(rc, hh) for _, rc, hh in shelf_rects(spec)]
    for r in spec['ramps']:
        if not r.get('guardrails', False):
            continue
        a, b = interval(r['along'], r['name'])
        w0, w1 = interval(r['across'], r['name'])
        for side, (c0, c1) in (('a', (w0 - t, w0)), ('b', (w1, w1 + t))):
            rc = (a, b, c0, c1) if r['axis'] == 'x' else (c0, c1, a, b)
            name = f'{r["name"]}_guardrail_{side}'
            inside = any(o[0] - 1e-9 <= rc[0] and rc[1] <= o[1] + 1e-9 and
                         o[2] - 1e-9 <= rc[2] and rc[3] <= o[3] + 1e-9 and h <= oh
                         for o, oh in hosts)
            if inside:
                if omitted is not None:
                    omitted.append(name)
                continue
            out.append((name, rc, h))
    return out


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


def slab(name, axis, p0, p1, across, t, e, color, surface):
    """Placa inclinada cuja face de cima vai de p0 = (u0, z0) a p1 = (u1, z1).

    Pontas no chao (z = 0) sao prolongadas e metros para baixo do chao, para nao
    deixar degrau; as outras terminam exatamente no ponto dado.
    """
    (u0, z0), (u1, z1) = p0, p1
    du, dz = u1 - u0, z1 - z0
    length = math.hypot(du, dz)
    d = (du / length, dz / length)
    n = (-d[1], d[0])                      # normal da face de cima (aponta para cima)
    if z0 <= 1e-9:
        u0, z0 = u0 - e * d[0], z0 - e * d[1]
    if z1 <= 1e-9:
        u1, z1 = u1 + e * d[0], z1 + e * d[1]
    length = math.hypot(u1 - u0, z1 - z0)
    cu = (u0 + u1) / 2 - t / 2 * n[0]
    cz = (z0 + z1) / 2 - t / 2 * n[1]
    ang = math.atan2(dz, du)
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
    h, e, body = prof['h'], 0.05, ''
    for k, (p0, p1) in enumerate(zip(prof['points'], prof['points'][1:])):
        if p0[1] <= 1e-9 and p1[1] <= 1e-9:
            continue                       # trecho no chao
        if abs(p0[1] - h) < 1e-9 and abs(p1[1] - h) < 1e-9:
            u0, u1 = p0[0], p1[0]          # plano: caixa cheia ate o chao
            w0, w1 = across
            if r['axis'] == 'x':
                pose, size = ((u0 + u1) / 2, (w0 + w1) / 2, h / 2, 0, 0, 0), (u1 - u0, w1 - w0, h)
            else:
                pose, size = ((w0 + w1) / 2, (u0 + u1) / 2, h / 2, 0, 0, 0), (w1 - w0, u1 - u0, h)
            body += box_xml(f'{r["name"]}_plateau', pose, size, color, surface)
            continue
        body += slab(f'{r["name"]}_seg{k:02d}', r['axis'], p0, p1, across, t, e, color, surface)
    return static_model(r['name'], body)


def build_world(spec):
    wall_h = float(spec['walls']['height'])
    walls = ''.join(block(n, rc, 0.0, wall_h, (0.6, 0.6, 0.6)) for n, rc in wall_rects(spec))
    shelves = ''.join(block(n, rc, 0.0, h, (0.2, 0.35, 0.7)) for n, rc, h in shelf_rects(spec))
    pallets = ''.join(block(n, rc, 0.0, h, (0.55, 0.4, 0.2)) for n, rc, h in pallet_rects(spec))
    segs = int(spec['ramp_surface'].get('transition_segments', 8))
    ramps = ''.join(ramp_xml(r, ramp_profile(r, segs), spec['ramp_surface'])
                    for r in spec['ramps'])
    rails = ''.join(block(n, rc, 0.0, h, (0.95, 0.85, 0.1)) for n, rc, h in guardrail_rects(spec))
    sx, sy = float(spec['hall']['size_x']), float(spec['hall']['size_y'])

    return f"""<?xml version="1.0"?>
<!-- GERADO por directional_cost_bringup/scripts/generate_world.py a partir de
     config/warehouse_spec.yaml. Nao edite a mao: mude a especificacao e gere de novo. -->
<sdf version="1.6">
  <world name="warehouse">
    <include><uri>model://ground_plane</uri></include>
    <include><uri>model://sun</uri></include>
    <!-- so visual: luz ambiente mais forte e fundo claro, para capturas legiveis -->
    <scene>
      <ambient>0.6 0.6 0.6 1</ambient>
      <background>0.85 0.85 0.85 1</background>
      <shadows>true</shadows>
    </scene>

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
{static_model('guardrails', rails) if rails else ''}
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
    obstacles += [rc for _, rc, _ in guardrail_rects(spec)]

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
    obstacles += [(n, rc) for n, rc, _ in guardrail_rects(spec)]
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
        segs = int(spec['ramp_surface'].get('transition_segments', 8))
        profiles = [(r['name'], ramp_profile(r, segs)) for r in spec['ramps']]
        world = build_world(spec)
        pgm, meta, (w, h) = build_map(spec)
        stations = build_stations(spec)
        check_stations(spec, stations)
    except SpecError as exc:
        sys.exit(f'Erro na especificacao: {exc}')

    print(f'Especificacao: {args.spec}')
    omitted = []
    guardrail_rects(spec, omitted)
    if omitted:
        print('  guarda-corpos omitidos (dentro de parede ou estante): ' + ', '.join(omitted))
    for name, p in profiles:
        print(f'  {name}: altura {p["h"]:.3f} m, rampas retas de {p["l0"]:.3f} m e '
              f'{p["l1"]:.3f} m, concordancias de {p["lt"]:.3f} m, plano reto de '
              f'{p["plateau"]:.3f} m, {p["n_segments"]} segmentos, '
              f'inclinacao maxima {p["max_slope_deg"]:.2f} graus')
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
