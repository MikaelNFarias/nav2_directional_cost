"""Perfil das rampas da especificacao do mundo e inclinacao na grade (Secoes 4.5 e 4.6).

Descricao unica do perfil: o gerador do mundo (directional_cost_bringup/scripts/
generate_world.py) desenha a rampa no Gazebo com RampProfile.polyline, e o custo usa
RampProfile.slope na grade do mapa, por meio de ramp_slope_field.

Perfil ao longo do eixo da rampa (coordenada u, de along[0] = a ate along[1] = b):
subida reta com slope_start_deg, plano na altura height e descida reta com
slope_end_deg. Cada uma das quatro quinas e trocada por uma concordancia parabolica
de comprimento transition_length (lt), centrada na quina: nela a inclinacao varia
linearmente de um trecho para o outro. As concordancias das pontas comecam e terminam
exatamente em a e b, onde a inclinacao e zero.
"""
import math
from dataclasses import dataclass

import numpy as np
import yaml

__all__ = ['RampProfile', 'RampProfileError', 'load_ramp_profiles', 'ramp_slope_field']

_EPS = 1e-9


class RampProfileError(ValueError):
    """Rampa da especificacao invalida ou que nao cabe em 'along'."""


def _interval(v, what):
    lo, hi = float(v[0]), float(v[1])
    if not hi > lo:
        raise RampProfileError(f'{what}: intervalo invalido {v}')
    return lo, hi


@dataclass(frozen=True)
class RampProfile:
    name: str
    axis: str                 # 'x' ou 'y': eixo ao longo do qual o perfil varia
    a: float                  # inicio do perfil (along[0])
    b: float                  # fim do perfil (along[1])
    w0: float                 # largura: across[0] ...
    w1: float                 # ... ate across[1]
    h: float                  # altura do plano
    th0: float                # angulo da subida na ponta de menor coordenada (rad)
    th1: float                # angulo na ponta de maior coordenada (rad)
    lt: float                 # comprimento de cada concordancia

    @classmethod
    def from_spec(cls, r):
        """Cria e valida o perfil a partir de um item de 'ramps' da especificacao."""
        name = r['name']
        if r['axis'] not in ('x', 'y'):
            raise RampProfileError(f'{name}: axis deve ser "x" ou "y"')
        a, b = _interval(r['along'], name + '.along')
        w0, w1 = _interval(r['across'], name + '.across')
        h = float(r['height'])
        th0 = math.radians(float(r['slope_start_deg']))
        th1 = math.radians(float(r['slope_end_deg']))
        lt = float(r.get('transition_length', 0.0))
        if h <= 0 or not (0 < th0 < math.pi / 2) or not (0 < th1 < math.pi / 2):
            raise RampProfileError(f'{name}: altura e angulos devem ser positivos (angulos < 90)')
        if lt < 0:
            raise RampProfileError(f'{name}: transition_length nao pode ser negativo')
        p = cls(name, r['axis'], a, b, w0, w1, h, th0, th1, lt)
        if p.plateau_between_corners < -_EPS:
            raise RampProfileError(
                f'{name}: as rampas ({p.l0:.3f} m + {p.l1:.3f} m) e a concordancia ({lt:.3f} m) '
                f'nao cabem em {b - a:.3f} m; aumente "along" ou os angulos, ou reduza a '
                'altura ou transition_length')
        for what, length in (('subida', p.l0), ('descida', p.l1), ('plano', p.plateau_between_corners)):
            if length + _EPS < lt:
                raise RampProfileError(
                    f'{name}: transition_length ({lt:.3f} m) maior que o trecho de {what} '
                    f'({length:.3f} m); as concordancias se sobreporiam')
        return p

    # --- geometria -------------------------------------------------------------------

    @property
    def l0(self):
        """Comprimento horizontal da subida reta (entre quinas)."""
        return self.h / math.tan(self.th0)

    @property
    def l1(self):
        return self.h / math.tan(self.th1)

    @property
    def plateau_between_corners(self):
        return (self.b - self.a) - self.lt - self.l0 - self.l1

    @property
    def plateau(self):
        """Comprimento do plano reto (sem as concordancias)."""
        return max(self.plateau_between_corners - self.lt, 0.0)

    def corners(self):
        """Quinas (u, z, inclinacao antes, inclinacao depois)."""
        m0, m1 = math.tan(self.th0), -math.tan(self.th1)
        c0 = self.a + self.lt / 2
        c1, c3 = c0 + self.l0, self.b - self.lt / 2
        c2 = c3 - self.l1
        return [(c0, 0.0, 0.0, m0), (c1, self.h, m0, 0.0), (c2, self.h, 0.0, m1), (c3, 0.0, m1, 0.0)]

    def slope(self, u):
        """dz/du ao longo do eixo (positivo = sobe no sentido +u); zero fora de [a, b]."""
        u = np.asarray(u, dtype=float)
        (c0, _, _, m0), (c1, _, _, _), (c2, _, _, m1), (c3, _, _, _) = self.corners()
        half = self.lt / 2
        s = np.zeros_like(u)
        s = np.where((u >= c0 + half) & (u <= c1 - half), m0, s)
        s = np.where((u >= c2 + half) & (u <= c3 - half), m1, s)
        if self.lt > _EPS:
            for c, _, mi, mo in self.corners():
                inside = (u > c - half) & (u < c + half)
                s = np.where(inside, mi + (mo - mi) * (u - (c - half)) / self.lt, s)
        return s

    def height(self, u):
        """Altura z(u) do perfil; zero fora de [a, b]."""
        u = np.asarray(u, dtype=float)
        (c0, _, _, m0), (c1, _, _, _), (c2, _, _, m1), (c3, _, _, _) = self.corners()
        z = np.zeros_like(u)
        z = np.where((u > c0) & (u < c1), m0 * (u - c0), z)
        z = np.where((u >= c1) & (u <= c2), self.h, z)
        z = np.where((u > c2) & (u < c3), m1 * (u - c3), z)
        if self.lt > _EPS:
            half = self.lt / 2
            for c, zc, mi, mo in self.corners():
                inside = (u > c - half) & (u < c + half)
                zt = zc + mi * (u - c) + (mo - mi) * (u - (c - half)) ** 2 / (2 * self.lt)
                z = np.where(inside, zt, z)
        return np.clip(z, 0.0, self.h)

    def polyline(self, segments):
        """Perfil como polilinha [(u, z), ...] para o Gazebo, com 'segments' segmentos
        retos por concordancia (os vertices ficam sobre o perfil exato)."""
        pts = []
        half = self.lt / 2
        for c, zc, mi, mo in self.corners():
            if self.lt <= _EPS:
                pts.append((c, zc))
                continue
            for k in range(segments + 1):
                u = c - half + k * self.lt / segments
                z = zc + mi * (u - c) + (mo - mi) * (u - (c - half)) ** 2 / (2 * self.lt)
                pts.append((u, max(0.0, min(self.h, z))))
        clean = [pts[0]]
        for q in pts[1:]:
            if abs(q[0] - clean[-1][0]) > _EPS:
                clean.append(q)
        return clean

    @property
    def max_slope_deg(self):
        return math.degrees(max(self.th0, self.th1))

    def contains(self, x, y):
        """Mascara das posicoes (x, y) sobre a rampa (along x across)."""
        u, w = (x, y) if self.axis == 'x' else (y, x)
        return (u >= self.a) & (u <= self.b) & (w >= self.w0) & (w <= self.w1)


def load_ramp_profiles(spec_path, names):
    """Perfis das rampas 'names' (na ordem dada) lidos da especificacao do mundo."""
    with open(spec_path) as f:
        spec = yaml.safe_load(f)
    by_name = {r['name']: r for r in spec.get('ramps') or []}
    missing = [n for n in names if n not in by_name]
    if missing:
        raise RampProfileError(f'rampas nao encontradas em {spec_path}: {missing}')
    return [RampProfile.from_spec(by_name[n]) for n in names]


def ramp_slope_field(grid, ramps, phi_lim_deg=15.0):
    """Gradiente da altura do piso e celulas ingremes na grade do mapa.

    Parametros
    ----------
    grid : field.Grid
    ramps : sequencia de RampProfile
    phi_lim_deg : float
        Inclinacao limite, em graus.

    Retorna
    -------
    grad_h : array (H, W, 2)
        (dh/dx, dh/dy) no centro de cada celula, apontando no sentido da subida;
        zero fora das rampas.
    steep : array (H, W) de bool
        Celulas com tan(phi) = |grad_h| > tan(phi_lim).
    """
    if not 0.0 < phi_lim_deg < 90.0:
        raise ValueError(f'phi_lim_deg deve estar em (0, 90); recebido {phi_lim_deg}')
    X, Y = grid.cell_centers()
    grad_h = np.zeros(X.shape + (2,))
    covered = np.zeros(X.shape, dtype=bool)
    for r in ramps:
        on = r.contains(X, Y)
        overlap = on & covered
        if overlap.any():
            raise RampProfileError(f'rampa {r.name}: sobrepoe outra rampa em {overlap.sum()} celulas')
        covered |= on
        k = 0 if r.axis == 'x' else 1
        u = X if r.axis == 'x' else Y
        grad_h[..., k] = np.where(on, r.slope(u), grad_h[..., k])
    t = np.linalg.norm(grad_h, axis=-1)
    steep = t > math.tan(math.radians(phi_lim_deg))
    return grad_h, steep
