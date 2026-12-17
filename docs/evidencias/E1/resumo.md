# E1: verificação da Seção 4.3 no Smac

Gerado por `experiments/scripts/e1_resumo.py` a partir de `experiments/results/E1` (`experiments/scripts/e1_campos.py` e `run_experiment experiments/config/E1.yaml`). Modo planejamento, costmap global congelado, Smac 2D (smac2d_offline), λ = 2, w = 2. Caminho bruto = sequência de células da busca.

## Referência: Smac original

| Conjunto | Comparado com | Pares | Idênticos |
|---|---|---|---|
| stations | I6.1 (`reference/smac2d_original/stations`) | 12 | 12 |
| random_400 | I6.1 (`reference/smac2d_original/random_200`, 200 pares) | 200 | 200 |
| stations | E2 (`results/E2/runs/stations/original`) | 12 | 12 |
| random_400 | E2 (`results/E2/runs/random_400/original`) | 400 | 400 |

O original do E1 é idêntico às duas referências em todos os pares; daqui em diante "original" é ele.

## Resumo por campo

Pares idênticos = caminho bruto com campo igual, célula a célula, ao original. Hausdorff entre o caminho bruto com campo e o original, sobre os pares com plano nos dois.

| Campo | q máximo | C_min | Estações: idênticos | Estações: Hausdorff médio / máximo (m) | Aleatórios: idênticos | Aleatórios: Hausdorff médio / máximo (m) | Sem plano (campo / original) |
|---|---|---|---|---|---|---|---|
| rampa só energia (campo gradiente) | 0,705 | 0,295 | 4 de 12 | 0,407 / 1,050 | 36 de 400 | 0,270 / 1,050 | estações 0 / 0; aleatórios 0 / 0 |
| rampa só parte par | 0,000 | 1,000 | 11 de 12 | 0,003 / 0,035 | 301 de 400 | 0,046 / 3,712 | estações 0 / 0; aleatórios 0 / 0 |
| sentido uniforme (+x, κ = 1) | 0,500 | 1,000 | 4 de 12 | 0,431 / 1,050 | 8 de 400 | 0,325 / 3,723 | estações 0 / 0; aleatórios 0 / 0 |
| mão dupla (corredor B, com penalidade da linha central) | 0,500 | 1,000 | 7 de 12 | 0,286 / 0,850 | 166 de 400 | 0,301 / 4,537 | estações 0 / 0; aleatórios 0 / 0 |
| mão única (corredores A e C) | 0,500 | 1,000 | 7 de 12 | 0,455 / 2,700 | 170 de 400 | 0,430 / 7,058 | estações 0 / 0; aleatórios 0 / 0 |

## Pares não idênticos: empate ou caminho mudou?

Para cada par com caminho diferente do original: dC0 = C_0(P_campo) − C_0(P_0), o custo do Smac original (Σ comprimento × c0), e dCf = C_f(P_campo) − C_f(P_0), o custo no próprio campo (Σ edge_cost). "Empate" = |dC0| < 1e-06 e |dCf| < 1e-06: outro caminho de mesmo custo nas duas métricas. Hausdorff médio e máximo dos empates entre parênteses.

| Campo | Não idênticos | Empate (Hausdorff médio / máximo, m) | dCf < 0 (mais barato no campo) | dCf = 0 e dC0 ≠ 0 | dCf > 0 (mais caro no próprio campo) |
|---|---|---|---|---|---|
| rampa só energia (campo gradiente) | 372 | 372 (0,303 / 1,050) | 0 | 0 | 0 |
| rampa só parte par | 100 | 41 (0,039 / 0,100) | 59 | 0 | 0 |
| sentido uniforme (+x, κ = 1) | 400 | 259 (0,301 / 1,050) | 141 | 0 | 0 |
| mão dupla (corredor B, com penalidade da linha central) | 239 | 47 (0,052 / 0,269) | 192 | 0 | 0 |
| mão única (corredores A e C) | 235 | 86 (0,055 / 0,300) | 149 | 0 | 0 |

## Campo (a): diferença de custo e ε·[h(B) − h(A)]

dC = C_a(P_a) − C_0(P_0), com C_a o custo no campo (a) (soma de edge_cost, o que o Smac com campo minimiza) e C_0 = Σ comprimento × c0 (o do Smac original); ε = 4. "Erro no original" = C_a(P_0) − C_0(P_0) − ε Δh: a soma discreta de ε ∇h · passo (célula de destino) no próprio caminho original, comparada com ε Δh. Igual = |erro| < 1e-06.

| Conjunto | Pares | Passam por rampa | Δh ≠ 0 | dC = ε Δh | Erro máximo | Erro no original: máximo | Erro igual ao do original | Erro ≠ 0 com início ou objetivo na rampa |
|---|---|---|---|---|---|---|---|---|
| stations | 12 | 2 | 0 | 12 | 0,0000 | 0,0000 | 12 | 0 de 0 |
| random_400 | 400 | 82 | 48 | 352 | 0,0228 | 0,0228 | 400 | 48 de 48 |

Pares em que dC ≠ ε Δh (48; os 15 maiores):

| Conjunto | Par | Idêntico | h(A) | h(B) | ε Δh | dC | Erro | Erro no original | C_0(P_a) − C_0(P_0) |
|---|---|---|---|---|---|---|---|---|---|
| random_400 | R094 | não | 0,0552 | 0,0794 | 0,0967 | 0,0739 | -0,0228 | -0,0228 | 0,0000 |
| random_400 | R094i | não | 0,0794 | 0,0552 | -0,0967 | -0,1191 | -0,0223 | -0,0223 | 0,0000 |
| random_400 | R115i | não | 0,0485 | 0,0000 | -0,1940 | -0,1763 | 0,0176 | 0,0176 | 0,0000 |
| random_400 | R034 | não | 0,0000 | 0,0485 | 0,1940 | 0,1763 | -0,0176 | -0,0176 | -0,0000 |
| random_400 | R018i | não | 0,0000 | 0,0485 | 0,1940 | 0,1763 | -0,0176 | -0,0176 | 0,0000 |
| random_400 | R018 | não | 0,0485 | 0,0000 | -0,1940 | -0,2116 | -0,0176 | -0,0176 | 0,0000 |
| random_400 | R034i | não | 0,0485 | 0,0000 | -0,1940 | -0,2116 | -0,0176 | -0,0176 | 0,0000 |
| random_400 | R115 | não | 0,0000 | 0,0485 | 0,1940 | 0,2116 | 0,0176 | 0,0176 | 0,0000 |
| random_400 | R012i | não | 0,0573 | 0,0000 | -0,2292 | -0,2116 | 0,0176 | 0,0176 | 0,0000 |
| random_400 | R012 | não | 0,0000 | 0,0573 | 0,2292 | 0,2463 | 0,0171 | 0,0171 | 0,0000 |
| random_400 | R020i | não | 0,0655 | 0,0000 | -0,2621 | -0,2463 | 0,0158 | 0,0158 | 0,0000 |
| random_400 | R047i | não | 0,0000 | 0,0318 | 0,1274 | 0,1428 | 0,0154 | 0,0154 | -0,0000 |
| random_400 | R020 | não | 0,0000 | 0,0655 | 0,2621 | 0,2775 | 0,0154 | 0,0154 | 0,0000 |
| random_400 | R047 | não | 0,0318 | 0,0000 | -0,1274 | -0,1128 | 0,0145 | 0,0145 | -0,0000 |
| random_400 | R016i | não | 0,0729 | 0,0000 | -0,2915 | -0,2775 | 0,0141 | 0,0141 | 0,0000 |

