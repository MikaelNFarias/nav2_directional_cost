"""Campo direcional completo, validacao da metrica e arquivo do campo (Secao 4.6).

Monta, para cada celula da grade do mapa, o campo dos corredores (kappa, e) e a
inclinacao das rampas (grad_h, steep); valida a metrica combinada em todas as celulas
livres no pior caso c0 = 1; e grava/le o arquivo do campo que o Smac e o MPPI leem.

Arquivo do campo (versao 2, desde o I6.5): um .yaml de metadados e um .bin com os dados.
- .bin: float32 little-endian, H x W x 6, canal mais rapido, isto e, o valor do canal c
  da celula (j, i) esta no indice (j * W + i) * 6 + c. Canais, nesta ordem:
  [kappa*e_x, kappa*e_y, dh/dx, dh/dy, steep, b] (steep: 1.0 ou 0.0; b: peso da
  penalidade da linha central, em [0, 1], ver centerline.py).
  Linha 0 = menor y, como nos dados do costmap do Nav2.
- .yaml: grade, canais, ordem das linhas, pesos, penalidade da linha central (gamma, w),
  parametros da rampa, resultado da validacao e os arquivos de origem (ver save_field).

A versao 1 (5 canais, sem b) continua sendo lida, com b = 0 e gamma = 0: o custo e o
de antes do I6.5.

Custo de base com a penalidade: c0' = c0 * (1 + gamma * b) na celula, no lugar de c0
em todas as formulas (validate_field e edge_cost).
"""
import math
import os
from dataclasses import asdict, dataclass, field
from typing import Optional

import numpy as np
import yaml

from directional_cost_core.centerline import (DEFAULT_W, centerline_penalty_field,
                                              penalized_base_cost)
from directional_cost_core.combined import combined_metric
from directional_cost_core.cost import randers_cost
from directional_cost_core.field import Grid, corridor_field
from directional_cost_core.metric import asymmetry_ratio, cost_lower_bound
from directional_cost_core.ramp import RampParams
from directional_cost_core.ramp_profile import load_ramp_profiles, ramp_slope_field

__all__ = ['DirectionalField', 'ValidationReport', 'build_field', 'validate_field',
           'free_mask_from_map', 'read_pgm', 'save_field', 'load_field', 'edge_cost',
           'CHANNELS', 'FIELD_FORMAT_VERSION']

CHANNELS = ('kappa_e_x', 'kappa_e_y', 'dh_dx', 'dh_dy', 'steep', 'b_centerline')
CHANNELS_V1 = CHANNELS[:5]
FIELD_FORMAT_VERSION = 2
ROW_ORDER = 'linha 0 = menor y (como os dados do costmap)'


@dataclass
class DirectionalField:
    grid: Grid
    kappa: np.ndarray          # (H, W)
    e: np.ndarray              # (H, W, 2), unitario onde kappa > 0
    grad_h: np.ndarray         # (H, W, 2)
    steep: np.ndarray          # (H, W) bool
    w: float
    lam: float
    ramp_params: RampParams
    beta: float = 0.3
    beta_c: float = 0.3
    sources: dict = field(default_factory=dict)       # arquivos de regras, especificacao e mapa
    validation: Optional[dict] = None                 # ValidationReport.as_dict(), se houver
    b: Optional[np.ndarray] = None    # (H, W), peso da penalidade da linha central (None: zeros)
    gamma: float = 0.0                # penalidade da linha central: c0' = c0 (1 + gamma b)
    centerline_w: float = DEFAULT_W   # meia-largura da faixa de b > 0, em metros

    def __post_init__(self):
        if self.b is None:
            self.b = np.zeros(self.kappa.shape)

    def base_cost(self, c0, idx=None):
        """c0' = c0 (1 + gamma b) nas celulas idx (padrao: todas)."""
        b = self.b if idx is None else self.b[idx]
        return penalized_base_cost(c0, self.gamma, b)

    def channels(self):
        """Array (H, W, 6) float32 na ordem de CHANNELS."""
        v = self.kappa[..., None] * self.e
        return np.concatenate((v, self.grad_h, self.steep[..., None].astype(float), self.b[..., None]),
                              axis=-1).astype(np.float32)


@dataclass(frozen=True)
class ValidationReport:
    c0: float
    cells_validated: int
    q_max: float
    q_max_cell: tuple           # (j, i)
    q_max_xy: tuple             # (x, y) do centro da celula
    cells_q_ge_0_9: int
    cells_q_ge_1: int
    C_min: float                # menor limite inferior do custo (celulas com q < 1)
    C_min_cell: tuple
    C_min_xy: tuple

    def as_dict(self):
        d = asdict(self)
        return {k: (list(v) if isinstance(v, tuple) else v) for k, v in d.items()}

    def text(self):
        return '\n'.join([
            f'validacao da metrica combinada com c0 = {self.c0:g} em {self.cells_validated} celulas livres',
            f'  q maximo: {self.q_max:.4f} na celula (j, i) = {self.q_max_cell}, '
            f'(x, y) = ({self.q_max_xy[0]:.3f}, {self.q_max_xy[1]:.3f}) m',
            f'  celulas com q >= 0,9: {self.cells_q_ge_0_9}',
            f'  celulas com q >= 1:   {self.cells_q_ge_1}',
            f'  C_min (menor limite inferior do custo): {self.C_min:.4f} na celula (j, i) = '
            f'{self.C_min_cell}, (x, y) = ({self.C_min_xy[0]:.3f}, {self.C_min_xy[1]:.3f}) m',
        ])


# --- mapa ----------------------------------------------------------------------------------

def read_pgm(path):
    """Imagem PGM binaria (P5, 8 bits) como array (linhas, colunas); linha 0 = topo da imagem."""
    with open(path, 'rb') as f:
        data = f.read()
    tokens, pos = [], 0
    while len(tokens) < 4:
        end = data.index(b'\n', pos)
        tokens += data[pos:end].split(b'#', 1)[0].split()
        pos = end + 1
    if tokens[0] != b'P5' or int(tokens[3]) > 255:
        raise ValueError(f'{path}: so PGM binario (P5) de 8 bits e suportado')
    w, h = int(tokens[1]), int(tokens[2])
    return np.frombuffer(data[pos:pos + w * h], dtype=np.uint8).reshape(h, w)


def free_mask_from_map(map_yaml):
    """Celulas livres do mapa (H, W), linha 0 = menor y, com a regra do map_server:
    p = (255 - v) / 255 (ou v / 255 com negate), livre se p < free_thresh."""
    with open(map_yaml) as f:
        meta = yaml.safe_load(f)
    image = meta['image']
    if not os.path.isabs(image):
        image = os.path.join(os.path.dirname(os.path.abspath(map_yaml)), image)
    v = read_pgm(image).astype(float)
    p = v / 255.0 if int(meta.get('negate', 0)) else (255.0 - v) / 255.0
    return np.flipud(p < float(meta['free_thresh']))


# --- campo ----------------------------------------------------------------------------------

def build_field(grid, rules, spec_path=None, sources=None):
    """Campo completo: corredores das regras e rampas da especificacao.

    spec_path: especificacao do mundo (padrao: rules.spec_path).
    """
    spec_path = spec_path or rules.spec_path
    kappa, e = corridor_field(grid, rules.corridors, rules.beta, rules.beta_c)
    if rules.ramps:
        if spec_path is None:
            raise ValueError('as regras citam rampas, mas nao ha especificacao do mundo')
        ramps = load_ramp_profiles(spec_path, [r.name for r in rules.ramps])
    else:
        ramps = []
    grad_h, steep = ramp_slope_field(grid, ramps, rules.ramp_params.phi_lim_deg)
    b = centerline_penalty_field(grid, rules.corridors, rules.centerline_w)
    return DirectionalField(grid=grid, kappa=kappa, e=e, grad_h=grad_h, steep=steep,
                            w=rules.w, lam=rules.lam, ramp_params=rules.ramp_params,
                            beta=rules.beta, beta_c=rules.beta_c, sources=dict(sources or {}),
                            b=b, gamma=rules.centerline_gamma, centerline_w=rules.centerline_w)


def validate_field(fld, free=None, c0=1.0):
    """Valida a metrica combinada em todas as celulas livres, com custo de base c0.

    free: mascara (H, W) das celulas livres do mapa (padrao: todas). Celulas steep sao
    excluidas (viram obstaculo). Calcula q e o limite inferior do custo por celula; o
    limite so existe onde q < 1. So reporta: nao rejeita nada.

    Retorna (report, q, lower): q e lower sao (H, W), com NaN fora das celulas validadas
    (e lower NaN tambem onde q >= 1).
    """
    H, W = fld.kappa.shape
    mask = np.ones((H, W), dtype=bool) if free is None else np.asarray(free, dtype=bool).copy()
    if mask.shape != (H, W):
        raise ValueError(f'mascara de celulas livres com forma {mask.shape}; esperado {(H, W)}')
    mask &= ~fld.steep
    if not mask.any():
        raise ValueError('nenhuma celula livre para validar')
    idx = np.nonzero(mask)
    M, omega = combined_metric(fld.base_cost(np.full(len(idx[0]), float(c0)), idx), fld.grad_h[idx],
                               fld.kappa[idx], fld.e[idx], fld.lam, fld.ramp_params)
    qk = asymmetry_ratio(M, omega)
    q = np.full((H, W), np.nan)
    q[idx] = qk
    lower = np.full((H, W), np.nan)
    ok = qk < 1.0
    if ok.any():
        lower_k = np.full(qk.shape, np.nan)
        lower_k[ok] = cost_lower_bound(M[ok], omega[ok])
        lower[idx] = lower_k
    X, Y = fld.grid.cell_centers()
    jq, iq = np.unravel_index(np.nanargmax(q), q.shape)
    if ok.any():
        jc, ic = np.unravel_index(np.nanargmin(lower), lower.shape)
        C_min, c_cell, c_xy = float(lower[jc, ic]), (int(jc), int(ic)), (float(X[jc, ic]), float(Y[jc, ic]))
    else:
        C_min, c_cell, c_xy = float('nan'), (-1, -1), (float('nan'), float('nan'))
    report = ValidationReport(
        c0=float(c0), cells_validated=int(mask.sum()),
        q_max=float(q[jq, iq]), q_max_cell=(int(jq), int(iq)),
        q_max_xy=(float(X[jq, iq]), float(Y[jq, iq])),
        cells_q_ge_0_9=int((qk >= 0.9).sum()), cells_q_ge_1=int((qk >= 1.0).sum()),
        C_min=C_min, C_min_cell=c_cell, C_min_xy=c_xy)
    fld.validation = report.as_dict()
    return report, q, lower


# --- arquivo do campo -----------------------------------------------------------------------

def save_field(yaml_path, fld, bin_name=None):
    """Grava o campo: yaml_path (metadados) e o .bin ao lado (padrao: mesmo nome, .bin)."""
    if bin_name is None:
        bin_name = os.path.splitext(os.path.basename(yaml_path))[0] + '.bin'
    bin_path = os.path.join(os.path.dirname(os.path.abspath(yaml_path)), bin_name)
    data = fld.channels()
    H, W = fld.kappa.shape
    assert data.shape == (H, W, len(CHANNELS))
    with open(bin_path, 'wb') as f:
        f.write(data.astype('<f4').tobytes(order='C'))
    g = fld.grid
    meta = {
        'format_version': FIELD_FORMAT_VERSION,
        'data_file': bin_name,
        'dtype': 'float32',
        'byte_order': 'little',
        'resolution': g.resolution,
        'origin': [g.origin_x, g.origin_y],
        'width': g.width,
        'height': g.height,
        'channels': list(CHANNELS),
        'layout': 'H x W x C, canal mais rapido: indice = (j * width + i) * C + c',
        'row_order': ROW_ORDER,
        'weights': {'w': fld.w, 'lam': fld.lam},
        'transitions': {'beta': fld.beta, 'beta_c': fld.beta_c},
        'centerline_penalty': {'gamma': fld.gamma, 'w': fld.centerline_w},
        'ramp_params': asdict(fld.ramp_params),
        'validation': fld.validation,
        'sources': dict(fld.sources),
    }
    header = ('# Campo direcional (Secao 4.6 do TCC). GERADO; os dados estao em '
              f'{bin_name}.\n# kappa = |(kappa_e_x, kappa_e_y)|, e = (kappa_e_x, kappa_e_y) / kappa;\n'
              "# custo de base c0' = c0 (1 + gamma b_centerline).\n")
    with open(yaml_path, 'w') as f:
        f.write(header + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True))
    return bin_path


# Folga para kappa > 1 na leitura do arquivo (arredondamento do float32, P16).
KAPPA_READ_TOL = 1e-6


def load_field(yaml_path):
    """Le o campo gravado por save_field."""
    with open(yaml_path) as f:
        meta = yaml.safe_load(f)
    version = meta.get('format_version')
    if version not in (1, FIELD_FORMAT_VERSION):
        raise ValueError(f'{yaml_path}: versao do campo nao suportada: {version!r}')
    channels = CHANNELS_V1 if version == 1 else CHANNELS
    if list(meta['channels']) != list(channels) or meta['dtype'] != 'float32' \
            or meta['byte_order'] != 'little':
        raise ValueError(f'{yaml_path}: canais ou tipo de dado inesperados')
    W, H, C = int(meta['width']), int(meta['height']), len(channels)
    bin_path = os.path.join(os.path.dirname(os.path.abspath(yaml_path)), meta['data_file'])
    raw = np.fromfile(bin_path, dtype='<f4')
    if raw.size != H * W * C:
        raise ValueError(f'{bin_path}: {raw.size} valores; esperado {H} x {W} x {C} = {H * W * C}')
    data = raw.reshape(H, W, C).astype(float)
    v = data[..., 0:2]
    kappa = np.linalg.norm(v, axis=-1)
    e = np.zeros_like(v)
    nz = kappa > 0
    e[nz] = v[nz] / kappa[nz, None]
    # kappa*e esta gravado em float32: com seta fora dos eixos, |kappa*e| pode passar de 1
    # por arredondamento (1 + 3e-8 nos cantos do field_ring, P16). Aceita ate 1 + KAPPA_READ_TOL
    # e satura em 1; acima disso, o arquivo esta errado.
    if kappa.size and kappa.max() > 1.0 + KAPPA_READ_TOL:
        j, i = np.unravel_index(np.argmax(kappa), kappa.shape)
        raise ValueError(f'{yaml_path}: kappa = {kappa[j, i]!r} > 1 + {KAPPA_READ_TOL:g} na celula '
                         f'(j, i) = ({j}, {i})')
    kappa = np.minimum(kappa, 1.0)
    grid = Grid(float(meta['origin'][0]), float(meta['origin'][1]), float(meta['resolution']), W, H)
    tr = meta.get('transitions') or {}
    if 'C_rr' in (meta.get('ramp_params') or {}):
        raise ValueError(f'{yaml_path}: ramp_params.C_rr saiu do modelo (c_b = c0); '
                         'gere o campo de novo com generate_field.py')
    if version == 1:            # antes do I6.5: sem penalidade da linha central
        b, gamma, cw = np.zeros((H, W)), 0.0, DEFAULT_W
    else:
        cl = meta['centerline_penalty']
        b, gamma, cw = data[..., 5].copy(), float(cl['gamma']), float(cl['w'])
    return DirectionalField(grid=grid, kappa=kappa, e=e, grad_h=data[..., 2:4].copy(),
                            steep=data[..., 4] > 0.5, w=float(meta['weights']['w']),
                            lam=float(meta['weights']['lam']),
                            ramp_params=RampParams(**meta['ramp_params']),
                            beta=float(tr.get('beta', 0.3)), beta_c=float(tr.get('beta_c', 0.3)),
                            sources=dict(meta.get('sources') or {}), validation=meta.get('validation'),
                            b=b, gamma=gamma, centerline_w=cw)


# --- custo de um trecho ---------------------------------------------------------------------

def edge_cost(fld, c0, x0, y0, x1, y1):
    """Custo de ir de (x0, y0) a (x1, y1): comprimento * C(celula de destino, direcao do
    trecho) (custo discreto, Secao 4.1), com a metrica combinada da celula que contem
    (x1, y1) e custo de base c0. E a mesma celula que o Smac usa para o valor do costmap
    (Node2D::getTraversalCost); nos passos do Smac (x1, y1) e o centro da celula, entao a
    escolha nao depende de arredondamento. Fora da grade o campo e zero. Mesma definicao
    de edge_cost em directional_cost_cpp/field.hpp."""
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length <= 0.0:
        return 0.0
    g = fld.grid
    i = math.floor((x1 - g.origin_x) / g.resolution)
    j = math.floor((y1 - g.origin_y) / g.resolution)
    if 0 <= i < g.width and 0 <= j < g.height:
        grad, kappa, e = fld.grad_h[j, i], fld.kappa[j, i], fld.e[j, i]
        c0 = float(penalized_base_cost(c0, fld.gamma, fld.b[j, i]))      # c0' (I6.5)
    else:
        grad, kappa, e = np.zeros(2), 0.0, np.zeros(2)
    M, omega = combined_metric(c0, grad, kappa, e, fld.lam, fld.ramp_params)
    return length * float(randers_cost(M, omega, np.array([dx, dy]) / length))
