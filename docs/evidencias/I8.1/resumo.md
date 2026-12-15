# I8.1: campo congelado no anel, S1 → S4 e S4 → S1

Gerado por `experiments/scripts/plot_frozen_i81.py`. Custo no campo completo (field_ring): soma de
`edge_cost` (celula de destino) com c0 = 1 + w*m/252 do costmap original, o que o Smac com campo
minimiza. psi = direcao do primeiro passo do caminho bruto do plano do I6.6.

| Par | psi | Metodo | Comprimento suavizado (m) | Custo no campo, bruto | Custo no campo, suavizado | Nos expandidos |
|---|---|---|---|---|---|---|
| S1 → S4 | 0° | original (Smac sem campo) | 15.80 | 22.844 | 22.168 | 13889 |
| S1 → S4 | 0° | campo completo (I6.6) | 17.51 | 18.637 | 18.395 | 25689 |
| S1 → S4 | 0° | congelado em psi = 0 graus | 15.92 | 19.539 | 19.040 | 22809 |
| S4 → S1 | 180° | original (Smac sem campo) | 15.77 | 17.246 | 16.783 | 14341 |
| S4 → S1 | 180° | campo completo (I6.6) | 15.89 | 17.086 | 16.595 | 21716 |
| S4 → S1 | 180° | congelado em psi = 180 graus | 15.76 | 17.092 | 16.620 | 17773 |
