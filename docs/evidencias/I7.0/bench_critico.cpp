// Estimativa do tempo de um critico direcional por ciclo do MPPI (I7.0): 2000 x 56 pontos,
// consulta da celula num campo 300 x 160 (kappa, e_x, e_y, |grad h|) e custo pela direcao (cos yaw, sin yaw).
#include <chrono>
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>
int main() {
  const int W = 300, H = 160, B = 2000, T = 56; const float res = 0.05f, lam = 2.f;
  std::vector<float> k(W * H), ex(W * H), ey(W * H), gx(W * H), gy(W * H), c0(W * H);
  std::mt19937 g(1); std::uniform_real_distribution<float> u(0, 1);
  for (int i = 0; i < W * H; i++) { k[i] = u(g); float a = 6.283f * u(g); ex[i] = std::cos(a); ey[i] = std::sin(a); gx[i] = 0.01f * u(g); gy[i] = 0.01f * u(g); c0[i] = 1 + u(g); }
  std::vector<float> x(B * T), y(B * T), yaw(B * T), cost(B);
  for (int i = 0; i < B * T; i++) { x[i] = 1 + 13 * u(g); y[i] = 0.5f + 7 * u(g); yaw[i] = 6.283f * u(g); }
  double best = 1e9; volatile float sink = 0;
  for (int rep = 0; rep < 200; rep++) {
    auto t0 = std::chrono::steady_clock::now();
    for (int b = 0; b < B; b++) {
      float acc = 0;
      for (int t = 0; t < T; t++) {
        int q = b * T + t; int i = int(x[q] / res), j = int(y[q] / res);
        if (i < 0 || j < 0 || i >= W || j >= H) continue;
        int c = i + j * W; float cx = std::cos(yaw[q]), sy = std::sin(yaw[q]);
        float d = cx * ex[c] + sy * ey[c];
        float lat = std::sqrt(std::max(0.f, 1 - d * d));
        float dir = 1 + lam * k[c] * (std::max(0.f, -d) + 0.5f * lat);   // forma do custo direcional (simplificada)
        float sl = cx * gx[c] + sy * gy[c]; dir += 4 * std::max(0.f, sl);  // termo de rampa (simplificado)
        acc += c0[c] * dir;
      }
      cost[b] += acc;
    }
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    best = std::min(best, ms); sink += cost[0];
  }
  std::printf("pontos por ciclo: %d; melhor tempo: %.3f ms\n", B * T, best);
}
