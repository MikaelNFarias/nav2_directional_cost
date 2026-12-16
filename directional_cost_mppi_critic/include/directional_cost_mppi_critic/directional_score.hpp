// Conta do critico direcional do MPPI, sem ROS (testavel sozinha).
//
// Para cada trajetoria amostrada (pontos p_0 .. p_{T-1} no frame do costmap local):
//   D = soma_k [C(u_k; c0'_k) - c0'_k] * ds_k,   k = 0 .. T-2,
// com o trecho de p_k a p_{k+1}:
// - ds_k e u_k do deslocamento entre os pontos (nao do yaw), no frame do mapa (os pontos
//   sao levados ao mapa pela transformada odom->map, uma por ciclo; rotacao e translacao
//   preservam ds);
// - C avaliado na celula de destino (a que contem p_{k+1}), como no Smac
//   (Node2D::getTraversalCost): campo indexado pelo indice de celula da grade global
//   (mesma grade do campo, conferida por check_field_grid);
// - c0 = 1 + w * m / 252, m o custo do costmap local em p_{k+1} (w = cost_travel_multiplier,
//   como no Smac); c0' = c0 (1 + gamma b) o custo de base com a penalidade da linha central
//   (o mesmo que a metrica do campo usa);
// - trechos com ds < min_segment nao contam;
// - celulas com campo zero (kappa = 0 e gradiente zero) dao C = c0' e o termo e 0: sao
//   puladas sem ler o costmap.
// D = 0 em trajetoria a favor da seta num corredor (C = c0'), D = lambda kappa c0' L contra
// a seta, D = 0 com o campo vazio.
#ifndef DIRECTIONAL_COST_MPPI_CRITIC__DIRECTIONAL_SCORE_HPP_
#define DIRECTIONAL_COST_MPPI_CRITIC__DIRECTIONAL_SCORE_HPP_

#include <cmath>
#include <cstddef>
#include <cstdio>
#include <string>

#include "directional_cost_cpp/field.hpp"
#include "nav2_costmap_2d/costmap_2d.hpp"

namespace directional_cost_mppi_critic
{

// Transformada rigida 2D do frame do costmap local para o frame do mapa.
struct Transform2D
{
  double c{1.0};    // cos(yaw)
  double s{0.0};    // sin(yaw)
  double tx{0.0};
  double ty{0.0};

  static Transform2D from_yaw(double yaw, double tx, double ty)
  {
    return {std::cos(yaw), std::sin(yaw), tx, ty};
  }
  void apply(double x, double y, double & xm, double & ym) const
  {
    xm = c * x - s * y + tx;
    ym = s * x + c * y + ty;
  }
};

// Grade global que indexa o campo: a do costmap global (o mapa), como no Smac. O indice e o
// de Costmap2D::worldToMap: (int)((x - origem) / resolucao), fora da grade -> sem campo.
struct GlobalGrid
{
  double origin_x{0.0};
  double origin_y{0.0};
  double resolution{1.0};
  int width{0};
  int height{0};

  static GlobalGrid of_field(const directional_cost_cpp::DirectionalField & f)
  {
    return {f.origin_x(), f.origin_y(), f.resolution(), f.width(), f.height()};
  }
  bool cell(double x, double y, int & i, int & j) const
  {
    if (x < origin_x || y < origin_y) {
      return false;
    }
    i = static_cast<int>((x - origin_x) / resolution);
    j = static_cast<int>((y - origin_y) / resolution);
    return i < width && j < height;
  }
};

// Mesma conferencia de grade do Smac (nav2_smac_planner::checkDirectionalGrid): tamanho,
// resolucao comparada em float32 (o Costmap2D guarda a do mapa em float, ver P13) e origem
// com tolerancia de 1e-6 * resolucao. Devolve "" se a grade e a mesma, senao a mensagem.
inline std::string check_field_grid(
  const directional_cost_cpp::DirectionalField & field, const GlobalGrid & g)
{
  const bool same_size = field.width() == g.width && field.height() == g.height;
  const bool same_res = static_cast<float>(field.resolution()) == static_cast<float>(g.resolution);
  const double tol = 1e-6 * g.resolution;
  const bool same_origin = std::abs(field.origin_x() - g.origin_x) <= tol &&
    std::abs(field.origin_y() - g.origin_y) <= tol;
  if (same_size && same_res && same_origin) {
    return "";
  }
  char msg[640];
  std::snprintf(
    msg, sizeof(msg),
    "DirectionalCritic: a grade do campo %s nao e a do costmap global: campo %d x %d celulas, "
    "resolucao %.17g, origem (%.9g, %.9g); costmap %d x %d celulas, resolucao %.17g, "
    "origem (%.9g, %.9g). Gere o campo sobre o mesmo mapa.",
    field.path().c_str(), field.width(), field.height(), field.resolution(),
    field.origin_x(), field.origin_y(), g.width, g.height, g.resolution, g.origin_x, g.origin_y);
  return msg;
}

struct ScoreParams
{
  double cost_travel_multiplier{2.0};   // w de c0 = 1 + w m / 252 (o mesmo do Smac)
  double min_segment{1e-4};             // m: trechos mais curtos nao contam
};

// Custo direcional D de uma trajetoria com T pontos x[0..T-1], y[0..T-1] (frame do costmap
// local). costmap: o costmap local (nullptr = m = 0 em todo ponto); fora dele, m = 0.
template<typename Real>
double trajectory_directional_cost(
  const directional_cost_cpp::DirectionalField & field, const GlobalGrid & grid,
  const nav2_costmap_2d::Costmap2D * costmap, const Transform2D & odom_to_map,
  const Real * x, const Real * y, std::size_t T, const ScoreParams & p)
{
  double sum = 0.0;
  if (T < 2) {
    return sum;
  }
  double xm0, ym0;
  odom_to_map.apply(static_cast<double>(x[0]), static_cast<double>(y[0]), xm0, ym0);
  for (std::size_t k = 1; k < T; ++k) {
    const double xo = static_cast<double>(x[k]), yo = static_cast<double>(y[k]);
    double xm1, ym1;
    odom_to_map.apply(xo, yo, xm1, ym1);
    const double dx = xm1 - xm0, dy = ym1 - ym0;
    xm0 = xm1;
    ym0 = ym1;
    const double ds = std::hypot(dx, dy);
    if (ds < p.min_segment) {
      continue;
    }
    int i, j;
    if (!grid.cell(xm1, ym1, i, j)) {
      continue;   // fora da grade: campo zero, C = c0'
    }
    const directional_cost_cpp::FieldCell fc = field.at(i, j);
    if (fc.kappa_e_x == 0.0 && fc.kappa_e_y == 0.0 && fc.dh_dx == 0.0 && fc.dh_dy == 0.0) {
      continue;   // campo zero: C = c0'
    }
    unsigned char m = 0;
    unsigned int mx, my;
    if (costmap != nullptr && costmap->worldToMap(xo, yo, mx, my)) {
      m = costmap->getCost(mx, my);
    }
    const double c0 = 1.0 + p.cost_travel_multiplier * static_cast<double>(m) / 252.0;
    const double c0p = directional_cost_cpp::penalized_base_cost(c0, field.gamma(), fc.b);
    const directional_cost_cpp::Vec2 u{dx / ds, dy / ds};
    const double C = directional_cost_cpp::cost_at_cell(field, c0, i, j, u);
    sum += (C - c0p) * ds;
  }
  return sum;
}

}  // namespace directional_cost_mppi_critic

#endif  // DIRECTIONAL_COST_MPPI_CRITIC__DIRECTIONAL_SCORE_HPP_
