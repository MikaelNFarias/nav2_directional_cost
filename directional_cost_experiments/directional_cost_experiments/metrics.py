"""Metricas de um plano no campo completo (I10.1).

Um plano e uma polilinha [(x, y), ...] em metros: o caminho bruto da busca (centros das
celulas) ou o plano suavizado. Todas as metricas por passo usam a CELULA DE DESTINO do
passo (a que contem o ponto final), como o custo direcional (edge_cost) e o Smac
(Node2D::getTraversalCost):

- comprimento: soma dos comprimentos dos passos;
- custo direcional no campo completo: soma de edge_cost(campo, c0, passo), com
  c0 = 1 + w * m / 252 e m o custo do costmap ORIGINAL na celula de destino (o que o Smac
  com campo minimiza); calculado como directional_cost da smac2d_offline, com as mesmas
  conversoes para float, para que os numeros batam com os do C++;
- comprimento na contramao: soma dos passos cuja celula de destino tem kappa > 0,5 e
  <e, u> < 0 (u = direcao do passo);
- integral de b: soma de comprimento * b (peso da linha central) da celula de destino.

E, entre dois planos, a distancia de Hausdorff (simetrica), com as polilinhas
amostradas a cada HAUSDORFF_STEP metros.
"""
import math
from dataclasses import dataclass

import numpy as np

from directional_cost_core.directional_field import edge_cost

CONTRA_KAPPA = 0.5          # kappa minimo para contar a contramao
HAUSDORFF_STEP = 0.005      # m, passo de amostragem das polilinhas no Hausdorff


@dataclass(frozen=True)
class Costmap:
    """Costmap uint8 (size_y x size_x, linha 0 = menor y), como experiments/data."""
    data: np.ndarray
    resolution: float
    origin_x: float
    origin_y: float

    def cell(self, x, y):
        """(i, j) da celula que contem (x, y), como Costmap2D::worldToMap; None se fora."""
        if x < self.origin_x or y < self.origin_y:
            return None
        i = int((x - self.origin_x) / self.resolution)
        j = int((y - self.origin_y) / self.resolution)
        if i >= self.data.shape[1] or j >= self.data.shape[0]:
            return None
        return i, j


def load_costmap(yaml_path):
    import os
    import yaml
    meta = yaml.safe_load(open(yaml_path))
    if meta['format_version'] != 1 or meta['dtype'] != 'uint8':
        raise ValueError(f'costmap: formato nao suportado em {yaml_path}')
    data = np.fromfile(os.path.join(os.path.dirname(yaml_path), meta['data_file']), dtype=np.uint8)
    data = data.reshape(meta['size_y'], meta['size_x'])
    return Costmap(data, float(meta['resolution']), float(meta['origin'][0]), float(meta['origin'][1]))


def _steps(pts):
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L > 0.0:
            yield x0, y0, x1, y1, L


def _field_cell(fld, x, y):
    g = fld.grid
    i = math.floor((x - g.origin_x) / g.resolution)
    j = math.floor((y - g.origin_y) / g.resolution)
    if 0 <= i < g.width and 0 <= j < g.height:
        return i, j
    return None


def length(pts):
    return sum(L for *_, L in _steps(pts))


def base_cost_c0(costmap, w, x, y):
    """c0 = 1 + w * m / 252 na celula de (x, y), com as conversoes da smac2d_offline
    (directional_cost: float normalizado = m / 252.0, depois 1.0 + float(w) * normalizado)."""
    ij = costmap.cell(x, y)
    if ij is None:
        raise ValueError(f'ponto fora do costmap: ({x}, {y})')
    m = int(costmap.data[ij[1], ij[0]])
    return 1.0 + float(np.float32(w) * np.float32(m / 252.0))


def directional_cost(fld, pts, costmap=None, w=None):
    """Soma de edge_cost ao longo do plano (celula de destino). Com costmap, c0 vem do
    costmap (w padrao: fld.w); sem, c0 = 1 (so o campo)."""
    w = fld.w if w is None else w
    total = 0.0
    for k in range(1, len(pts)):
        (x0, y0), (x1, y1) = pts[k - 1], pts[k]
        c0 = 1.0 if costmap is None else base_cost_c0(costmap, w, x1, y1)
        total += edge_cost(fld, c0, x0, y0, x1, y1)
    return total


def contra_length(fld, pts, kappa_min=CONTRA_KAPPA):
    """Comprimento dos passos cuja celula de destino tem kappa > kappa_min e <e, u> < 0."""
    total = 0.0
    for x0, y0, x1, y1, L in _steps(pts):
        ij = _field_cell(fld, x1, y1)
        if ij is None:
            continue
        i, j = ij
        if fld.kappa[j, i] > kappa_min:
            e = fld.e[j, i]
            if e[0] * (x1 - x0) + e[1] * (y1 - y0) < 0.0:
                total += L
    return total


def b_integral(fld, pts):
    """Soma de comprimento * b da celula de destino (metros)."""
    total = 0.0
    for x0, y0, x1, y1, L in _steps(pts):
        ij = _field_cell(fld, x1, y1)
        if ij is not None:
            total += L * float(fld.b[ij[1], ij[0]])
    return total


def plan_metrics(fld, costmap, pts):
    """Dicionario com as metricas de um plano (polilinha em metros)."""
    return dict(length_m=length(pts),
                dcost=directional_cost(fld, pts, costmap),
                contra_m=contra_length(fld, pts),
                b_int_m=b_integral(fld, pts))


# --- Hausdorff -------------------------------------------------------------------------------

def densify(pts, step=HAUSDORFF_STEP):
    """Pontos da polilinha com espacamento <= step (inclui todos os vertices)."""
    p = np.asarray(pts, dtype=float)
    if len(p) < 2:
        return p
    out = [p[:1]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, math.ceil(np.hypot(*(b - a)) / step))
        t = np.arange(1, n + 1)[:, None] / n
        out.append(a + t * (b - a))
    return np.concatenate(out)


def _point_to_polyline(q, p):
    """Distancia de cada ponto de q (N, 2) a polilinha p (M, 2)."""
    if len(p) == 1:
        return np.hypot(*(q - p[0]).T)
    a, b = p[:-1], p[1:]
    d = b - a
    dd = np.einsum('ij,ij->i', d, d)
    dd = np.where(dd > 0.0, dd, 1.0)
    best = np.full(len(q), np.inf)
    for k0 in range(0, len(q), 2048):
        qq = q[k0:k0 + 2048, None, :]
        t = np.clip(np.einsum('nmj,mj->nm', qq - a[None], d) / dd[None], 0.0, 1.0)
        c = a[None] + t[..., None] * d[None]
        best[k0:k0 + 2048] = np.sqrt(((qq - c) ** 2).sum(-1)).min(axis=1)
    return best


def hausdorff(p1, p2, step=HAUSDORFF_STEP):
    """Distancia de Hausdorff simetrica entre duas polilinhas: o maior, entre as duas,
    da distancia de um ponto de uma (amostrada a cada step metros) a outra polilinha.
    Erro maximo step / 2 para baixo."""
    a, b = np.asarray(p1, dtype=float), np.asarray(p2, dtype=float)
    if len(a) == 0 or len(b) == 0:
        return math.nan
    return float(max(_point_to_polyline(densify(a, step), b).max(),
                     _point_to_polyline(densify(b, step), a).max()))
