// Campo congelado (estilo Jeong et al.): costmap isotropico para uma direcao fixa (I8.1).
//
// Em cada celula livre (m <= 252), m' = 252 (C(u_psi) - 1) / w, com C a metrica combinada
// da celula avaliada com o c0' da propria celula (c0 = 1 + w m / 252, m original),
// arredondado (floor(x + 0.5)) e saturado em [0, 252]. Celulas inscritas (253), letais
// (254) e desconhecidas (255) ficam como estao. Assim o Smac original, que usa
// c0 = 1 + w m' / 252 em qualquer direcao, ve em cada celula o custo do campo na direcao
// psi. Mesma conta de directional_cost_core.frozen.frozen_costmap.
#ifndef DIRECTIONAL_COST_CPP__FROZEN_HPP_
#define DIRECTIONAL_COST_CPP__FROZEN_HPP_

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <string>

#include "directional_cost_cpp/field.hpp"

namespace directional_cost_cpp
{

constexpr int kFreeMax = 252;
constexpr double kSatTol = 1e-9;    // folga da contagem de saturadas, em m' (ver frozen.py)

struct FrozenReport
{
  double psi{0.0};                  // rad
  double w{0.0};
  std::size_t cells_free{0};        // m <= 252 (convertidas)
  std::size_t cells_changed{0};     // m' != m
  std::size_t below_1{0};           // C < 1: m' < 0, saturadas em 0
  std::size_t above_252{0};         // m' > 252, saturadas em 252
};

// m' de uma celula a partir de C: 252 (C - 1) / w arredondado e saturado em [0, 252].
inline std::uint8_t frozen_value(double C, double w)
{
  const double x = kFreeMax * (C - 1.0) / w;
  const double r = std::floor(x + 0.5);
  return static_cast<std::uint8_t>(r < 0.0 ? 0.0 : (r > kFreeMax ? kFreeMax : r));
}

// Converte, no lugar, o costmap costs (width x height, indice i + j * width, linha 0 = menor
// y, como o Costmap2D) para a direcao psi (rad). O campo tem de ter a mesma grade (tamanho);
// w e o peso do costmap (o cost_travel_multiplier do Smac), > 0.
inline FrozenReport freeze_costmap(
  const DirectionalField & field, unsigned char * costs, int width, int height, double psi,
  double w)
{
  if (width != field.width() || height != field.height()) {
    throw std::runtime_error(
            "freeze_costmap: costmap " + std::to_string(width) + " x " + std::to_string(height) +
            " e campo " + std::to_string(field.width()) + " x " + std::to_string(field.height()) +
            " com grades diferentes");
  }
  if (!(w > 0.0)) {
    throw std::invalid_argument("freeze_costmap: w deve ser > 0");
  }
  FrozenReport rep;
  rep.psi = psi;
  rep.w = w;
  const Vec2 u{std::cos(psi), std::sin(psi)};
  for (int j = 0; j < height; ++j) {
    for (int i = 0; i < width; ++i) {
      unsigned char & m = costs[static_cast<std::size_t>(j) * width + i];
      if (m > kFreeMax) {
        continue;
      }
      ++rep.cells_free;
      const double c0 = 1.0 + w * static_cast<double>(m) / 252.0;
      const double C = cost_at_cell(field, c0, i, j, u);     // usa o c0' da celula
      const double x = kFreeMax * (C - 1.0) / w;
      rep.below_1 += x < -kSatTol ? 1 : 0;
      rep.above_252 += x > kFreeMax + kSatTol ? 1 : 0;
      const std::uint8_t mp = frozen_value(C, w);
      rep.cells_changed += mp != m ? 1 : 0;
      m = mp;
    }
  }
  return rep;
}

}  // namespace directional_cost_cpp

#endif  // DIRECTIONAL_COST_CPP__FROZEN_HPP_
