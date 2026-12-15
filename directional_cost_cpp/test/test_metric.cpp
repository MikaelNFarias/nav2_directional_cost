// Testes da metrica e do custo (casos basicos do Python: test_cost, test_metric,
// test_corridor, test_ramp e test_combined).
#include <gtest/gtest.h>

#include <cmath>
#include <random>
#include <stdexcept>

#include "directional_cost_cpp/metric.hpp"

using directional_cost_cpp::RampParams;
using directional_cost_cpp::RandersMetric;
using directional_cost_cpp::Sym2;
using directional_cost_cpp::Vec2;
using directional_cost_cpp::asymmetry_ratio;
using directional_cost_cpp::combined_metric;
using directional_cost_cpp::cost_lower_bound;
using directional_cost_cpp::randers_cost;

namespace
{
constexpr double kPi = 3.14159265358979323846;
const double kCb1 = 1.0 + 4.0 * 0.02;     // c_b com c0 = 1 e valores padrao

Vec2 dir(double th) {return {std::cos(th), std::sin(th)};}
Vec2 grad_for(double deg, double heading)
{
  const double t = std::tan(deg * kPi / 180.0);
  return {t * std::cos(heading), t * std::sin(heading)};
}
}  // namespace

TEST(Metric, IsotropicoCustoConstanteC0)
{
  for (double c0 : {0.5, 1.0, 2.0, 7.3}) {
    const Sym2 M{c0 * c0, 0.0, c0 * c0};
    for (int k = 0; k < 360; ++k) {
      EXPECT_NEAR(randers_cost(M, Vec2{}, dir(k * kPi / 180.0)), c0, 1e-12);
    }
    EXPECT_NEAR(asymmetry_ratio(M, Vec2{}), 0.0, 1e-15);
    EXPECT_NEAR(cost_lower_bound(M, Vec2{}), c0, 1e-12);
  }
}

TEST(Metric, DiferencaEntreSentidosEDuasVezesOmega)
{
  std::mt19937 rng(20261221);
  std::uniform_real_distribution<double> U(-1.0, 1.0), L(0.2, 5.0);
  for (int k = 0; k < 2000; ++k) {
    const double l1 = L(rng), l2 = L(rng), th = U(rng) * kPi;
    const double c = std::cos(th), s = std::sin(th);
    const Sym2 M{l1 * c * c + l2 * s * s, (l1 - l2) * c * s, l1 * s * s + l2 * c * c};
    const Vec2 w{U(rng), U(rng)}, u{U(rng) * 3, U(rng) * 3};
    const Vec2 mu{-u.x, -u.y};
    EXPECT_NEAR(randers_cost(M, w, u) - randers_cost(M, w, mu), 2.0 * (w.x * u.x + w.y * u.y), 1e-12);
  }
}

TEST(Metric, LimiteInferiorAbaixoDoMenorCustoEQMaiorQue1)
{
  std::mt19937 rng(20261222);
  std::uniform_real_distribution<double> U(-1.0, 1.0), L(0.2, 5.0);
  for (int k = 0; k < 300; ++k) {
    const double l1 = L(rng), l2 = L(rng), th = U(rng) * kPi;
    const double c = std::cos(th), s = std::sin(th);
    const Sym2 M{l1 * c * c + l2 * s * s, (l1 - l2) * c * s, l1 * s * s + l2 * c * c};
    const Vec2 w{0.4 * U(rng), 0.4 * U(rng)};
    if (asymmetry_ratio(M, w) >= 1.0) {
      EXPECT_THROW(cost_lower_bound(M, w), std::domain_error);
      continue;
    }
    const double lb = cost_lower_bound(M, w);
    double cmin = 1e300;
    for (int a = 0; a < 3600; ++a) {
      cmin = std::min(cmin, randers_cost(M, w, dir(a * kPi / 1800.0)));
    }
    EXPECT_LE(lb, cmin + 1e-12);
  }
  EXPECT_THROW(asymmetry_ratio(Sym2{1.0, 2.0, 1.0}, Vec2{}), std::invalid_argument);
}

TEST(Ramp, CustosDeReferencia5e10Graus)
{
  // {graus, sobe, desce, lateral}: valores do pedido (tolerancia 0.01) e do Python (1e-12).
  struct Ref {double deg, up, down, side, up_py, down_py, side_py;};
  const Ref refs[] = {
    {5.0, 1.39, 0.84, 1.15, 1.3902105837255729, 0.83953618436763255, 1.1486885238875886},
    {10.0, 1.31, 1.12, 1.34, 1.3098955942168007, 1.1209989253028216, 1.3372449598017813},
  };
  for (const Ref & r : refs) {
    for (double heading : {0.0, 1.0, kPi, -2.3}) {
      const Vec2 g = grad_for(r.deg, heading);
      const RandersMetric m = combined_metric(1.0, g, Vec2{}, 2.0);
      const Vec2 up = dir(heading), down{-up.x, -up.y}, side{-up.y, up.x}, side2{up.y, -up.x};
      EXPECT_NEAR(randers_cost(m, up), r.up, 0.01);
      EXPECT_NEAR(randers_cost(m, down), r.down, 0.01);
      EXPECT_NEAR(randers_cost(m, side), r.side, 0.01);
      EXPECT_NEAR(randers_cost(m, up), r.up_py, 1e-12);
      EXPECT_NEAR(randers_cost(m, down), r.down_py, 1e-12);
      EXPECT_NEAR(randers_cost(m, side), r.side_py, 1e-12);
      EXPECT_NEAR(randers_cost(m, side2), r.side_py, 1e-12);
    }
  }
}

TEST(Ramp, QBateComAFormulaECruzamento)
{
  const RampParams p;
  for (double deg = 0.5; deg < 15.0; deg += 0.5) {
    const double t = std::tan(deg * kPi / 180.0);
    const double delta = p.delta_max * std::pow(t / p.tan_phi_lim(), 2);
    const RandersMetric m = combined_metric(1.0, Vec2{t, 0.0}, Vec2{}, 2.0, p);
    EXPECT_NEAR(asymmetry_ratio(m), std::abs(p.eps - delta) * t / std::sqrt(kCb1 * kCb1 + p.rho_f * t * t),
      1e-12);
    const double diff = randers_cost(m, Vec2{1, 0}) - randers_cost(m, Vec2{-1, 0});
    const double deg_cross = std::atan(p.tan_phi_lim() * std::sqrt(p.eps / p.delta_max)) * 180.0 / kPi;
    EXPECT_EQ(diff > 0, deg < deg_cross) << deg;      // subir custa mais abaixo de ~10.7 graus
  }
}

TEST(Corridor, AFavorTransversalContra)
{
  // Sem rampa: forma normalizada com c_b: a favor = c_b, transversal = c_b (1 + a),
  // contra = c_b (1 + 2a), a = lam kappa / 2.
  for (double lam : {0.1, 1.0, 2.0, 10.0}) {
    for (double kappa : {0.25, 1.0}) {
      for (double th : {0.0, 0.7, -2.0}) {
        const Vec2 e = dir(th);
        const RandersMetric m = combined_metric(1.0, Vec2{}, Vec2{kappa * e.x, kappa * e.y}, lam);
        const double a = lam * kappa / 2;
        EXPECT_NEAR(randers_cost(m, e), kCb1, 1e-12);
        EXPECT_NEAR(randers_cost(m, Vec2{-e.y, e.x}), kCb1 * (1 + a), 1e-12);
        EXPECT_NEAR(randers_cost(m, Vec2{-e.x, -e.y}), kCb1 * (1 + 2 * a), 1e-12);
        EXPECT_NEAR(asymmetry_ratio(m), a / (1 + a), 1e-12);
        EXPECT_NEAR(cost_lower_bound(m), kCb1, 1e-12);
      }
    }
  }
}

TEST(Combined, IgualAoPython)
{
  // combined_metric(1.7, [0.05, -0.08], kappa = 0.5, e = [0.6, 0.8], lam = 2.5) no Python.
  const RandersMetric m = combined_metric(1.7, Vec2{0.05, -0.08}, Vec2{0.3, 0.4}, 2.5);
  EXPECT_NEAR(m.M.xx, 8.51955625, 1e-12);
  EXPECT_NEAR(m.M.xy, 0.04, 1e-12);
  EXPECT_NEAR(m.M.yy, 8.480556250000001, 1e-12);
  EXPECT_NEAR(m.omega.x, -0.5170844034997808, 1e-12);
  EXPECT_NEAR(m.omega.y, -1.1306649544003509, 1e-12);
  EXPECT_NEAR(randers_cost(m, Vec2{0.6, -0.8}), 3.5022352842609523, 1e-12);
  EXPECT_NEAR(asymmetry_ratio(m), 0.42601138433440228, 1e-12);
  EXPECT_NEAR(cost_lower_bound(m), 1.6690693049213787, 1e-12);
}

TEST(Combined, SemCampoIsotropicoComCb)
{
  const RandersMetric m = combined_metric(2.0, Vec2{}, Vec2{}, 2.0);
  EXPECT_DOUBLE_EQ(m.M.xx, 2.08 * 2.08);
  EXPECT_DOUBLE_EQ(m.M.xy, 0.0);
  EXPECT_DOUBLE_EQ(m.M.yy, 2.08 * 2.08);
  EXPECT_DOUBLE_EQ(m.omega.x, 0.0);
  EXPECT_DOUBLE_EQ(m.omega.y, 0.0);
}
