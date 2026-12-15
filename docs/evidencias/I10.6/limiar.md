# Limiar da contramao no corredor C (I10.6)

Gerado por `experiments/scripts/e7_limiar_i106.py`. Metodo completo, armazem, 50 pares contra a seta
(+x) do corredor C (E7 ampliado). L = deslocamento ao longo do corredor (gx - sx). D = comprimento do
plano de desvio (suavizado) - L: o plano escolhido, se desviou; se foi pela contramao, o mesmo par com
o corredor C fechado por uma parede letal na coluna do meio (so para medir D). Previsao: contramao se
L < D / lambda (kappa = 1).

| lambda | Pares | Contramao (obs.) | Desvio (obs.) | Acertos | Erros | Sem medida de D | Menor L com desvio (m) | Maior L com contramao (m) | D medio (m) | Limiar previsto D medio / lambda (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 50 | 44 | 6 | 48 | 2 | 0 | 6.15 | 5.85 | 15.52 | 7.76 |
| 4 | 50 | 29 | 21 | 50 | 0 | 0 | 4.05 | 3.75 | 16.14 | 4.03 |
| 8 | 50 | 18 | 32 | 49 | 1 | 0 | 2.50 | 2.40 | 16.15 | 2.02 |

## Erros de previsao

| lambda | Par | L (m) | D (m) | D / lambda (m) | Observada | Prevista | Fonte de D | Contramao (m) | Comprimento do plano (m) | Obs. |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | C001 | 5.85 | 10.80 | 5.40 | contramao | desvio | corredor fechado (i = 150) | 5.85 | 5.85 |   |
| 2 | C009i | 5.80 | 11.00 | 5.50 | contramao | desvio | corredor fechado (i = 140) | 5.89 | 5.89 |   |
| 8 | C043 | 2.40 | 18.61 | 2.33 | contramao | desvio | corredor fechado (i = 136) | 2.36 | 2.36 | aproximacao (P26)  |

Planos contra a seta que pararam pela regra de aproximacao (P26): C034 (lambda 4), C000 (lambda 8), C010 (lambda 8), C029 (lambda 8), C036 (lambda 8), C037 (lambda 8), C042 (lambda 8), C043 (lambda 8), C011i (lambda 8), C022i (lambda 8), C024i (lambda 8), C026i (lambda 8), C041i (lambda 8), C049i (lambda 8).
