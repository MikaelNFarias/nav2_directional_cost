# E3: corredor B do armazem (mao dupla), I10.2

Gerado por `experiments/scripts/e3_i102.py` a partir das execucoes do E2 (campo do armazem,
congelado no rumo principal). So os planos que passam pelo B (algum trecho com ponto medio no
retangulo x 3-11, y 3-5). Mao certa: lado da linha central (y = 4) do sentido do plano no B
(+x: sul, -x: norte). Integral de b e contramao so dentro do B. Fracao agregada = soma do
comprimento na mao certa / soma do comprimento no B; por plano: mediana [P25, P75].

| Pares | Metodo | Caminho | Planos no B | Comprimento no B (m) | Mao certa, agregada | Mao certa por plano | Integral de b no B (m) | Contramao no B (m) |
|---|---|---|---|---|---|---|---|---|
| stations | original | bruto | 4 | 34.11 | 0.496 | 0.502 [0.465, 0.533] | 3.15 | 14.67 |
| stations | original | suavizado | 4 | 33.06 | 0.500 | 0.506 [0.465, 0.541] | 2.91 | 14.33 |
| stations | congelado | bruto | 6 | 50.50 | 0.934 | 0.949 [0.913, 0.949] | 3.39 | 0.00 |
| stations | congelado | suavizado | 6 | 50.17 | 0.932 | 0.946 [0.910, 0.948] | 3.40 | 0.00 |
| stations | completo | bruto | 6 | 50.23 | 0.950 | 0.952 [0.913, 0.988] | 2.75 | 0.00 |
| stations | completo | suavizado | 6 | 49.66 | 0.954 | 0.956 [0.921, 0.990] | 2.81 | 0.00 |
| random_400 | original | bruto | 188 | 944.25 | 0.503 | 0.478 [0.000, 1.000] | 114.59 | 380.38 |
| random_400 | original | suavizado | 188 | 921.75 | 0.506 | 0.484 [0.006, 1.000] | 109.95 | 373.57 |
| random_400 | congelado | bruto | 204 | 1097.96 | 0.803 | 0.946 [0.628, 0.982] | 245.56 | 26.47 |
| random_400 | congelado | suavizado | 204 | 1085.33 | 0.805 | 0.944 [0.621, 0.983] | 240.77 | 29.82 |
| random_400 | completo | bruto | 217 | 1213.51 | 0.943 | 0.952 [0.901, 1.000] | 79.94 | 0.21 |
| random_400 | completo | suavizado | 217 | 1197.05 | 0.947 | 0.955 [0.906, 1.000] | 80.96 | 9.80 |

Figuras: S3S1, S2S4, R131i, R115. Os dois aleatorios sao os de maior Hausdorff entre o plano suavizado congelado e o completo, entre os 220 que passam pelo B em algum metodo: R131i (5.74 m), R115 (5.38 m).
