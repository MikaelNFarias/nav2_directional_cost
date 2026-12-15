"""Campo dos corredores: intensidade kappa e sentido e por celula (Secao 4.6, passos 1 a 3).

Para cada corredor reto (linha central de p0 a p1, tangente t, largura W), em cada
celula dentro do retangulo do corredor:

- d_b: distancia ate a borda mais proxima do retangulo (laterais e pontas);
- d_c: distancia com sinal ate a linha central (positiva a esquerda de t);
- s(x) = 3x^2 - 2x^3 em [0, 1] e 1 acima (transicao suave).

Mao unica: kappa = kappa0 * s(d_b / beta),                    e = t.
Mao dupla: kappa = kappa0 * s(d_b / beta) * s(|d_c| / beta_c), e = +t a direita da
           linha central (d_c < 0) e -t a esquerda, para quem anda de p0 para p1.

Sobreposicao: soma-se kappa * e de todas as regras e limita-se o modulo a 1. O
resultado da kappa = |soma| e e = soma / |soma|. Fora das regras (ou onde as regras
se anulam): kappa = 0 e e = (0, 0).

Convencao da grade: a celula (j, i) (linha j, coluna i) tem centro em
x = origin_x + (i + 0.5) res, y = origin_y + (j + 0.5) res. A linha 0 e a de menor
y, como nos dados do OccupancyGrid e do costmap do Nav2 (o inverso da imagem PGM).
"""
import os
from dataclasses import dataclass

import numpy as np
import yaml

__all__ = ['Grid', 'smoothstep', 'corridor_field', 'read_pgm_size']


@dataclass(frozen=True)
class Grid:
    origin_x: float
    origin_y: float
    resolution: float
    width: int           # numero de colunas (x)
    height: int          # numero de linhas (y)

    def __post_init__(self):
        if not self.resolution > 0.0:
            raise ValueError(f'resolution deve ser > 0; recebido {self.resolution}')
        if self.width <= 0 or self.height <= 0:
            raise ValueError(f'width e height devem ser > 0; recebidos {self.width} e {self.height}')

    def cell_centers(self):
        """Arrays (H, W) com x e y do centro de cada celula."""
        xs = self.origin_x + (np.arange(self.width) + 0.5) * self.resolution
        ys = self.origin_y + (np.arange(self.height) + 0.5) * self.resolution
        return np.meshgrid(xs, ys)

    @classmethod
    def from_map_yaml(cls, path):
        """Le origem e resolucao do .yaml do map_server e largura e altura da imagem PGM."""
        with open(path) as f:
            meta = yaml.safe_load(f)
        image = meta['image']
        if not os.path.isabs(image):
            image = os.path.join(os.path.dirname(os.path.abspath(path)), image)
        width, height = read_pgm_size(image)
        ox, oy = float(meta['origin'][0]), float(meta['origin'][1])
        if len(meta['origin']) > 2 and float(meta['origin'][2]) != 0.0:
            raise ValueError('mapas com origem girada (yaw != 0) nao sao suportados')
        return cls(ox, oy, float(meta['resolution']), width, height)


def read_pgm_size(path):
    """Largura e altura de uma imagem PGM (P2 ou P5), lendo so o cabecalho."""
    tokens = []
    with open(path, 'rb') as f:
        while len(tokens) < 3:
            line = f.readline()
            if not line:
                raise ValueError(f'{path}: cabecalho PGM incompleto')
            line = line.split(b'#', 1)[0]
            tokens += line.split()
    if tokens[0] not in (b'P2', b'P5'):
        raise ValueError(f'{path}: nao e PGM (P2/P5)')
    return int(tokens[1]), int(tokens[2])


def smoothstep(x):
    """s(x) = 3x^2 - 2x^3 em [0, 1], 0 abaixo de 0 e 1 acima de 1."""
    x = np.clip(np.asarray(x, dtype=float), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _single_corridor(X, Y, rule, beta, beta_c):
    """Vetor kappa * e (H, W, 2) de um corredor."""
    tx, ty = rule.tangent
    nx, ny = -ty, tx                                   # normal a esquerda de t
    dx, dy = X - rule.p0[0], Y - rule.p0[1]
    along = dx * tx + dy * ty
    d_c = dx * nx + dy * ny
    half = 0.5 * rule.width
    inside = (along >= 0.0) & (along <= rule.length) & (np.abs(d_c) <= half)
    d_b = np.minimum(np.minimum(half - np.abs(d_c), along), rule.length - along)
    kappa = rule.kappa0 * smoothstep(d_b / beta)
    if rule.type == 'mao_unica':
        sign = np.ones_like(X)
    else:                                              # mao_dupla
        kappa = kappa * smoothstep(np.abs(d_c) / beta_c)
        sign = np.where(d_c < 0.0, 1.0, -1.0)          # direita: +t; esquerda: -t
    kappa = np.where(inside, kappa, 0.0)
    v = np.empty(X.shape + (2,))
    v[..., 0] = kappa * sign * tx
    v[..., 1] = kappa * sign * ty
    return v


def corridor_field(grid, corridors, beta, beta_c):
    """Campo dos corredores numa grade: kappa (H, W) e e (H, W, 2).

    Parametros
    ----------
    grid : Grid
        Origem, resolucao, largura e altura (ver Grid.from_map_yaml).
    corridors : sequencia de CorridorRule
    beta : float > 0
        Largura da transicao nas bordas, em metros.
    beta_c : float > 0
        Largura da transicao na linha central (mao dupla), em metros.

    Retorna
    -------
    kappa : array (H, W), em [0, 1]
    e : array (H, W, 2), unitario onde kappa > 0 e (0, 0) onde kappa = 0
    """
    if not (beta > 0.0 and beta_c > 0.0):
        raise ValueError(f'beta e beta_c devem ser > 0; recebidos {beta} e {beta_c}')
    X, Y = grid.cell_centers()
    v = np.zeros(X.shape + (2,))
    for rule in corridors:
        v += _single_corridor(X, Y, rule, beta, beta_c)
    norm = np.linalg.norm(v, axis=-1)
    kappa = np.minimum(norm, 1.0)
    e = np.zeros_like(v)
    nz = norm > 1e-12
    e[nz] = v[nz] / norm[nz, None]
    kappa[~nz] = 0.0
    return kappa, e
