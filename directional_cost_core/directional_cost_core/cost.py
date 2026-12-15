"""Custo direcional de Randers (Secao 4.2 do TCC).

O custo por unidade de comprimento ao andar na direcao unitaria u e

    C(u) = sqrt(u^T M u) + <omega, u>                         (Secao 4.2)

em que M e uma matriz 2x2 simetrica definida positiva e omega um vetor 2D.

- A parte par, sqrt(u^T M u), e a mesma em u e em -u: custa igual ir e voltar.
- A parte impar, <omega, u>, troca de sinal com u: torna um sentido mais caro e o
  oposto mais barato, na mesma medida.

Para que o custo seja positivo em toda direcao, a metrica de Randers exige
omega^T M^{-1} omega < 1. Este modulo nao impoe a condicao; ela fica para quem
monta M e omega.

As funcoes aceitam uma direcao (vetor de forma (2,)) ou N direcoes de uma vez
(array de forma (N, 2)) e devolvem, respectivamente, um escalar ou um array de
forma (N,). O calculo e vetorizado com numpy, sem lacos em Python. As direcoes
nao sao normalizadas aqui: as formulas acima supoem u unitario.
"""
import numpy as np

__all__ = ['randers_cost', 'even_part', 'odd_part']


def _directions(u):
    """Converte u para um array (N, 2) e diz se a entrada era uma direcao so."""
    u = np.asarray(u, dtype=float)
    if u.ndim == 1 and u.shape == (2,):
        return u[np.newaxis, :], True
    if u.ndim == 2 and u.shape[1] == 2:
        return u, False
    raise ValueError(f'u deve ter forma (2,) ou (N, 2); recebido {u.shape}')


def _metric(M):
    M = np.asarray(M, dtype=float)
    if M.shape != (2, 2):
        raise ValueError(f'M deve ser 2x2; recebido {M.shape}')
    return M


def _vector(omega):
    omega = np.asarray(omega, dtype=float)
    if omega.shape != (2,):
        raise ValueError(f'omega deve ter forma (2,); recebido {omega.shape}')
    return omega


def _result(values, single):
    return values[0] if single else values


def even_part(M, u):
    """Parte par do custo de Randers: sqrt(u^T M u) (Secao 4.2).

    Parametros
    ----------
    M : array (2, 2)
        Matriz simetrica definida positiva.
    u : array (2,) ou (N, 2)
        Direcao unitaria, ou N direcoes unitarias (uma por linha).

    Retorna
    -------
    float ou array (N,)
        sqrt(u^T M u) para cada direcao. Vale o mesmo para u e -u.
    """
    U, single = _directions(u)
    quad = np.einsum('ni,ij,nj->n', U, _metric(M), U)
    return _result(np.sqrt(quad), single)


def odd_part(omega, u):
    """Parte impar do custo de Randers: <omega, u> (Secao 4.2).

    Parametros
    ----------
    omega : array (2,)
        Vetor que da o sentido preferido (o custo cai ao andar contra omega).
    u : array (2,) ou (N, 2)
        Direcao unitaria, ou N direcoes unitarias (uma por linha).

    Retorna
    -------
    float ou array (N,)
        <omega, u> para cada direcao. Troca de sinal entre u e -u.
    """
    U, single = _directions(u)
    return _result(U @ _vector(omega), single)


def randers_cost(M, omega, u):
    """Custo de Randers por unidade de comprimento: C(u) = sqrt(u^T M u) + <omega, u>.

    Equacao da Secao 4.2 do TCC: soma da parte par (even_part) com a parte
    impar (odd_part).

    Parametros
    ----------
    M : array (2, 2)
        Matriz simetrica definida positiva.
    omega : array (2,)
        Vetor da parte impar.
    u : array (2,) ou (N, 2)
        Direcao unitaria, ou N direcoes unitarias (uma por linha).

    Retorna
    -------
    float ou array (N,)
        C(u) para cada direcao.

    Exemplo
    -------
    >>> import numpy as np
    >>> randers_cost(4.0 * np.eye(2), [0.5, 0.0], [1.0, 0.0])
    2.5
    >>> randers_cost(4.0 * np.eye(2), [0.5, 0.0], [[1.0, 0.0], [-1.0, 0.0]])
    array([2.5, 1.5])
    """
    return even_part(M, u) + odd_part(omega, u)
