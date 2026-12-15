"""Leitura e validacao do arquivo de regras de custo direcional (Secao 4.6 do TCC).

O formato (versao 1) esta descrito no cabecalho de
directional_cost_bringup/config/rules_warehouse.yaml. Este modulo so le e valida;
o campo dos corredores e calculado em field.py.
"""
import math
import os
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import yaml

from directional_cost_core.centerline import DEFAULT_GAMMA, DEFAULT_W
from directional_cost_core.ramp import RampParams

__all__ = ['CorridorRule', 'RampRule', 'Rules', 'load_rules', 'parse_rules', 'CORRIDOR_TYPES']

CORRIDOR_TYPES = ('mao_unica', 'mao_dupla')
_SUPPORTED_VERSIONS = (1,)


@dataclass(frozen=True)
class CorridorRule:
    """Corredor reto: linha central de p0 a p1, largura total width.

    mao_unica: sentido permitido de p0 para p1.
    mao_dupla: quem anda de p0 para p1 mantem a direita.
    """

    name: str
    type: str
    p0: Tuple[float, float]
    p1: Tuple[float, float]
    width: float
    kappa0: float = 1.0

    def __post_init__(self):
        if self.type not in CORRIDOR_TYPES:
            raise ValueError(f'corredor {self.name}: type deve ser um de {CORRIDOR_TYPES}; '
                             f'recebido {self.type!r}')
        if math.dist(self.p0, self.p1) <= 0.0:
            raise ValueError(f'corredor {self.name}: os dois pontos da linha central sao iguais')
        if not self.width > 0.0:
            raise ValueError(f'corredor {self.name}: width deve ser > 0; recebido {self.width}')
        if not 0.0 < self.kappa0 <= 1.0:
            raise ValueError(f'corredor {self.name}: kappa0 deve estar em (0, 1]; recebido {self.kappa0}')

    @property
    def length(self):
        return math.dist(self.p0, self.p1)

    @property
    def tangent(self):
        """Vetor unitario de p0 para p1."""
        L = self.length
        return ((self.p1[0] - self.p0[0]) / L, (self.p1[1] - self.p0[1]) / L)


@dataclass(frozen=True)
class RampRule:
    """Referencia a uma rampa da especificacao do mundo, pelo nome."""

    name: str


@dataclass(frozen=True)
class Rules:
    w: float
    lam: float
    ramp_params: RampParams
    beta: float
    beta_c: float
    corridors: List[CorridorRule] = field(default_factory=list)
    ramps: List[RampRule] = field(default_factory=list)
    spec_path: Optional[str] = None      # caminho absoluto da especificacao, se houver
    centerline_gamma: float = DEFAULT_GAMMA   # penalidade da linha central (mao dupla, I6.5)
    centerline_w: float = DEFAULT_W           # meia-largura da faixa penalizada, em metros


def _point(v, what):
    try:
        x, y = (float(c) for c in v)
    except (TypeError, ValueError):
        raise ValueError(f'{what}: ponto deve ser [x, y]; recebido {v!r}') from None
    return (x, y)


def parse_rules(data, base_dir=None):
    """Valida um dicionario de regras (ja lido do YAML) e devolve Rules."""
    if not isinstance(data, dict):
        raise ValueError('o arquivo de regras deve ser um mapeamento YAML')
    version = data.get('version')
    if version not in _SUPPORTED_VERSIONS:
        raise ValueError(f'versao de regras nao suportada: {version!r} (suportadas: {_SUPPORTED_VERSIONS})')
    weights = data.get('weights') or {}
    w = float(weights.get('w', 0.0))
    lam = float(weights.get('lam', 1.0))
    if w < 0.0:
        raise ValueError(f'weights.w deve ser >= 0; recebido {w}')
    if not lam > 0.0:
        raise ValueError(f'weights.lam deve ser > 0; recebido {lam}')
    rp = dict(data.get('ramp_params') or {})
    if 'C_rr' in rp:
        raise ValueError('ramp_params.C_rr saiu do modelo (c_b = c0: a resistencia ao '
                         'rolamento ja esta no c0); remova a chave')
    ramp_params = RampParams(**rp)
    tr = data.get('transitions') or {}
    beta = float(tr.get('beta', 0.3))
    beta_c = float(tr.get('beta_c', 0.3))
    if not (beta > 0.0 and beta_c > 0.0):
        raise ValueError(f'transitions.beta e beta_c devem ser > 0; recebidos {beta} e {beta_c}')

    cl = data.get('centerline_penalty') or {}
    gamma = float(cl.get('gamma', DEFAULT_GAMMA))
    cw = float(cl.get('w', DEFAULT_W))
    if gamma < 0.0:
        raise ValueError(f'centerline_penalty.gamma deve ser >= 0; recebido {gamma}')
    if not cw > 0.0:
        raise ValueError(f'centerline_penalty.w deve ser > 0; recebido {cw}')

    corridors = []
    for i, c in enumerate(data.get('corridors') or []):
        name = str(c.get('name', f'corredor_{i}'))
        pts = c.get('points')
        if not isinstance(pts, (list, tuple)) or len(pts) != 2:
            raise ValueError(f'corredor {name}: points deve ter exatamente 2 pontos (corredor reto)')
        corridors.append(CorridorRule(
            name=name, type=c.get('type'),
            p0=_point(pts[0], name), p1=_point(pts[1], name),
            width=float(c.get('width', 0.0)), kappa0=float(c.get('kappa0', 1.0))))
    names = [c.name for c in corridors]
    if len(set(names)) != len(names):
        raise ValueError(f'nomes de corredor repetidos: {names}')

    ramps = [RampRule(name=str(r['name'])) for r in (data.get('ramps') or [])]
    spec_path = data.get('spec')
    if spec_path is not None and base_dir is not None:
        spec_path = os.path.normpath(os.path.join(base_dir, spec_path))
    return Rules(w=w, lam=lam, ramp_params=ramp_params, beta=beta, beta_c=beta_c,
                 corridors=corridors, ramps=ramps, spec_path=spec_path,
                 centerline_gamma=gamma, centerline_w=cw)


def load_rules(path):
    """Le e valida o arquivo de regras (YAML). O campo 'spec' e resolvido em relacao ao arquivo."""
    with open(path) as f:
        data = yaml.safe_load(f)
    return parse_rules(data, base_dir=os.path.dirname(os.path.abspath(path)))
