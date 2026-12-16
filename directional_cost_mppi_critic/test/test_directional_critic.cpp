// Testes do critico direcional do MPPI com trajetorias sinteticas (I7.1).
#include <gtest/gtest.h>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <memory>
#include <random>
#include <string>
#include <vector>

#include "directional_cost_cpp/field.hpp"
#include "directional_cost_mppi_critic/directional_critic.hpp"
#include "directional_cost_mppi_critic/directional_score.hpp"
#include "nav2_costmap_2d/costmap_2d.hpp"
#include "nav2_core/exceptions.hpp"
#include "nav2_costmap_2d/costmap_2d_ros.hpp"
#include "nav2_util/lifecycle_node.hpp"
#include "rclcpp/rclcpp.hpp"
#include "xtensor/xmath.hpp"

using directional_cost_cpp::DirectionalField;
using directional_cost_mppi_critic::GlobalGrid;
using directional_cost_mppi_critic::ScoreParams;
using directional_cost_mppi_critic::Transform2D;
using directional_cost_mppi_critic::trajectory_directional_cost;

namespace
{

constexpr double kLam = 2.0;
constexpr double kKappa = 0.8;

// Campo sintetico uniforme: kappa*e = (kappa, 0) em todas as celulas, sem rampa, sem linha
// central. 100 x 40 celulas de 0,05 m (5 m x 2 m), origem (0, 0).
std::string write_uniform_field(double kappa)
{
  const auto dir = std::filesystem::temp_directory_path() / "directional_critic_test";
  std::filesystem::create_directories(dir);
  const int W = 100, H = 40, C = 6;
  const std::string name = "uniform_" + std::to_string(static_cast<int>(kappa * 1000));
  std::vector<float> data(static_cast<std::size_t>(W) * H * C, 0.0f);
  for (int k = 0; k < W * H; ++k) {
    data[static_cast<std::size_t>(k) * C] = static_cast<float>(kappa);
  }
  std::ofstream(dir / (name + ".bin"), std::ios::binary).write(
    reinterpret_cast<const char *>(data.data()), static_cast<std::streamsize>(data.size() * sizeof(float)));
  std::ofstream y(dir / (name + ".yaml"));
  y << "format_version: 2\ndata_file: " << name << ".bin\ndtype: float32\nbyte_order: little\n"
    "resolution: 0.05\norigin: [0.0, 0.0]\nwidth: 100\nheight: 40\n"
    "channels: [kappa_e_x, kappa_e_y, dh_dx, dh_dy, steep, b_centerline]\n"
    "weights: {w: 2.0, lam: " << kLam << "}\n"
    "centerline_penalty: {gamma: 0.5, w: 0.3}\n"
    "ramp_params: {phi_lim_deg: 15.0, eps: 4.0, delta_max: 8.0, rho_f: 10.0, rho_l: 20.0}\n"
    "validation: {q_max: " << kappa << ", C_min: " << 1.0 - kappa << "}\n";
  return (dir / (name + ".yaml")).string();
}

// Reta de (x0, y0) a (x1, y1) com T pontos.
void line(double x0, double y0, double x1, double y1, std::size_t T, std::vector<float> & x, std::vector<float> & y)
{
  x.resize(T);
  y.resize(T);
  for (std::size_t k = 0; k < T; ++k) {
    const double s = static_cast<double>(k) / static_cast<double>(T - 1);
    x[k] = static_cast<float>(x0 + s * (x1 - x0));
    y[k] = static_cast<float>(y0 + s * (y1 - y0));
  }
}

double D(
  const DirectionalField & f, const std::vector<float> & x, const std::vector<float> & y,
  const nav2_costmap_2d::Costmap2D * cm = nullptr, const Transform2D & tf = Transform2D())
{
  return trajectory_directional_cost(f, GlobalGrid::of_field(f), cm, tf, x.data(), y.data(), x.size(), ScoreParams());
}

}  // namespace

TEST(DirectionalScore, StraightWithArrowIsZero)
{
  const DirectionalField f(write_uniform_field(kKappa));
  std::vector<float> x, y;
  line(0.5, 1.0, 4.5, 1.0, 56, x, y);
  EXPECT_NEAR(D(f, x, y), 0.0, 1e-9);
}

TEST(DirectionalScore, StraightAgainstArrowIsLambdaKappaC0L)
{
  const DirectionalField f(write_uniform_field(kKappa));
  std::vector<float> x, y;
  line(4.5, 1.0, 0.5, 1.0, 56, x, y);   // L = 4 m contra a seta
  EXPECT_NEAR(D(f, x, y), kLam * kKappa * 1.0 * 4.0, 1e-5);

  // c0 = 1 + w m / 252 com o m do costmap local (w = 2, m = 100 em todo o costmap)
  nav2_costmap_2d::Costmap2D cm(100, 40, 0.05, 0.0, 0.0, 100);
  const double c0 = 1.0 + 2.0 * 100.0 / 252.0;
  EXPECT_NEAR(D(f, x, y, &cm), kLam * kKappa * c0 * 4.0, 1e-5);
}

TEST(DirectionalScore, PerpendicularIsHalf)
{
  // C - c0 = a c0 (1 - cos theta), a = lambda kappa / 2: perpendicular -> lambda kappa c0 L / 2
  const DirectionalField f(write_uniform_field(kKappa));
  std::vector<float> x, y;
  line(2.0, 0.2, 2.0, 1.8, 56, x, y);
  EXPECT_NEAR(D(f, x, y), 0.5 * kLam * kKappa * 1.6, 1e-5);
}

TEST(DirectionalScore, PointsGoToMapFrame)
{
  // Mesma reta contra a seta no mapa, dada no frame odom; a transformada odom->map a leva de
  // volta. Sem a transformada a direcao (e a celula) seriam outras.
  const DirectionalField f(write_uniform_field(kKappa));
  const Transform2D tf = Transform2D::from_yaw(0.7, 0.3, -0.2);
  std::vector<float> xm, ym, xo(56), yo(56);
  line(4.5, 1.0, 0.5, 1.0, 56, xm, ym);
  for (std::size_t k = 0; k < 56; ++k) {   // inversa: p_odom = R^T (p_map - t)
    const double dx = xm[k] - tf.tx, dy = ym[k] - tf.ty;
    xo[k] = static_cast<float>(tf.c * dx + tf.s * dy);
    yo[k] = static_cast<float>(-tf.s * dx + tf.c * dy);
  }
  EXPECT_NEAR(D(f, xo, yo, nullptr, tf), kLam * kKappa * 4.0, 1e-4);
  EXPECT_GT(std::abs(D(f, xo, yo) - kLam * kKappa * 4.0), 0.1);
}

TEST(DirectionalScore, ZeroLengthSegmentsDoNotCount)
{
  const DirectionalField f(write_uniform_field(kKappa));
  std::vector<float> x, y;
  line(4.5, 1.0, 0.5, 1.0, 20, x, y);
  std::vector<float> x2, y2;   // cada ponto repetido: trechos de comprimento zero no meio
  for (std::size_t k = 0; k < x.size(); ++k) {
    x2.insert(x2.end(), {x[k], x[k]});
    y2.insert(y2.end(), {y[k], y[k]});
  }
  EXPECT_NEAR(D(f, x2, y2), D(f, x, y), 1e-9);
  std::vector<float> xs(56, 2.0f), ys(56, 1.0f);   // parado: nenhum trecho conta
  EXPECT_EQ(D(f, xs, ys), 0.0);
}

TEST(DirectionalScore, EmptyFieldIsZero)
{
  const DirectionalField f(FIELD_EMPTY_YAML);
  nav2_costmap_2d::Costmap2D cm(300, 160, 0.05, 0.0, 0.0, 120);
  std::mt19937 rng(7);
  std::uniform_real_distribution<double> ux(0.0, 15.0), uy(0.0, 8.0), ua(-3.2, 3.2);
  for (int t = 0; t < 200; ++t) {
    std::vector<float> x(56), y(56);
    double px = ux(rng), py = uy(rng), a = ua(rng);
    for (std::size_t k = 0; k < 56; ++k) {
      a += 0.05 * ua(rng);
      px += 0.013 * std::cos(a);
      py += 0.013 * std::sin(a);
      x[k] = static_cast<float>(px);
      y[k] = static_cast<float>(py);
    }
    EXPECT_EQ(D(f, x, y, &cm, Transform2D::from_yaw(0.2, 0.1, 0.1)), 0.0);
  }
}

TEST(DirectionalScore, GridCheckLikeSmac)
{
  const DirectionalField f(FIELD_WAREHOUSE_YAML);
  GlobalGrid g{0.0, 0.0, static_cast<double>(0.05f), 300, 160};   // resolucao do mapa em float32 (P13)
  EXPECT_EQ(directional_cost_mppi_critic::check_field_grid(f, g), "");
  GlobalGrid g2 = g;
  g2.width = 299;
  EXPECT_NE(directional_cost_mppi_critic::check_field_grid(f, g2), "");
  GlobalGrid g3 = g;
  g3.origin_x = 0.05;
  EXPECT_NE(directional_cost_mppi_critic::check_field_grid(f, g3), "");
  GlobalGrid g4 = g;
  g4.resolution = 0.1;
  EXPECT_NE(directional_cost_mppi_critic::check_field_grid(f, g4), "");
}

// ---- o plugin inteiro (CriticFunction), com no, costmap e ParametersHandler do MPPI ----

namespace
{

struct CriticFixture
{
  std::shared_ptr<nav2_util::LifecycleNode> node;
  std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_ros;
  std::unique_ptr<mppi::ParametersHandler> params;
  directional_cost_mppi_critic::DirectionalCritic critic;

  CriticFixture(const std::vector<rclcpp::Parameter> & overrides, const std::string & suffix)
  {
    rclcpp::NodeOptions opts;
    opts.parameter_overrides(overrides);
    node = std::make_shared<nav2_util::LifecycleNode>("critic_test_" + suffix, "", opts);
    costmap_ros = std::make_shared<nav2_costmap_2d::Costmap2DROS>(
      "costmap_" + suffix, "", "costmap_" + suffix);   // frame global "map": sem transformada
    rclcpp_lifecycle::State st;
    costmap_ros->on_configure(st);
    params = std::make_unique<mppi::ParametersHandler>(node);
    critic.on_configure(node, "mppi", "mppi.DirectionalCritic", costmap_ros, params.get());
  }
};

// Lote de B trajetorias: todas contra a seta (de x = 4,5 a 0,5 em y = 1).
struct Batch
{
  mppi::models::State state;
  mppi::models::Trajectories traj;
  mppi::models::Path path;
  xt::xtensor<float, 1> costs;
  float model_dt{0.05f};

  Batch(std::size_t B, std::size_t T)
  {
    state.reset(B, T);
    traj.reset(B, T);
    path.reset(10);
    costs = xt::zeros<float>({B});
    std::vector<float> x, y;
    line(4.5, 1.0, 0.5, 1.0, T, x, y);
    for (std::size_t b = 0; b < B; ++b) {
      for (std::size_t k = 0; k < T; ++k) {
        traj.x(b, k) = x[k];
        traj.y(b, k) = y[k];
      }
    }
  }
  mppi::CriticData data()
  {
    return {state, traj, path, costs, model_dt, false, nullptr, nullptr, std::nullopt, std::nullopt};
  }
};

}  // namespace

TEST(DirectionalCriticPlugin, DisabledByDefaultAddsNothing)
{
  const std::string ff = write_uniform_field(kKappa);
  CriticFixture fx({rclcpp::Parameter("mppi.DirectionalCritic.field_file", ff)}, "default");
  EXPECT_FALSE(fx.critic.enabled());
  Batch batch(10, 56);
  auto data = batch.data();
  fx.critic.score(data);
  EXPECT_EQ(xt::amax(xt::abs(batch.costs))(), 0.0f);
}

TEST(DirectionalCriticPlugin, ExplicitlyDisabledAddsNothing)
{
  const std::string ff = write_uniform_field(kKappa);
  CriticFixture fx({rclcpp::Parameter("mppi.DirectionalCritic.enabled", false),
      rclcpp::Parameter("mppi.DirectionalCritic.field_file", ff)}, "off");
  Batch batch(10, 56);
  auto data = batch.data();
  fx.critic.score(data);
  EXPECT_EQ(xt::amax(xt::abs(batch.costs))(), 0.0f);
}

TEST(DirectionalCriticPlugin, ZeroWeightAddsNothing)
{
  const std::string ff = write_uniform_field(kKappa);
  CriticFixture fx({rclcpp::Parameter("mppi.DirectionalCritic.enabled", true),
      rclcpp::Parameter("mppi.DirectionalCritic.field_file", ff),
      rclcpp::Parameter("mppi.DirectionalCritic.cost_weight", 0.0)}, "w0");
  const DirectionalField f(ff);
  fx.critic.setGlobalGrid(GlobalGrid::of_field(f));
  Batch batch(10, 56);
  auto data = batch.data();
  fx.critic.score(data);
  EXPECT_EQ(xt::amax(xt::abs(batch.costs))(), 0.0f);
}

TEST(DirectionalCriticPlugin, EnabledAddsWeightedCostAfterGridCheck)
{
  const std::string ff = write_uniform_field(kKappa);
  CriticFixture fx({rclcpp::Parameter("mppi.DirectionalCritic.enabled", true),
      rclcpp::Parameter("mppi.DirectionalCritic.field_file", ff),
      rclcpp::Parameter("mppi.DirectionalCritic.cost_weight", 3.0),
      rclcpp::Parameter("mppi.DirectionalCritic.cost_power", 2)}, "on");
  EXPECT_TRUE(fx.critic.enabled());
  Batch batch(10, 56);
  {
    auto data = batch.data();   // grade global ainda nao recebida: nada somado
    fx.critic.score(data);
    EXPECT_EQ(xt::amax(xt::abs(batch.costs))(), 0.0f);
  }
  const DirectionalField f(ff);
  fx.critic.setGlobalGrid(GlobalGrid::of_field(f));
  auto data = batch.data();
  fx.critic.score(data);
  // o costmap do teste e zerado (m = 0, c0 = 1): (peso * lambda kappa L)^2
  const double expected = std::pow(3.0 * kLam * kKappa * 4.0, 2);
  for (std::size_t b = 0; b < 10; ++b) {
    EXPECT_NEAR(batch.costs(b), expected, 1e-3 * expected);
  }
  // grade diferente: a navegacao e abortada, como no Smac
  GlobalGrid wrong = GlobalGrid::of_field(f);
  wrong.width += 1;
  fx.critic.setGlobalGrid(wrong);
  auto data2 = batch.data();
  EXPECT_THROW(fx.critic.score(data2), nav2_core::PlannerException);
}

// ---- tempo do score: 2000 trajetorias x 56 pontos no field_warehouse ----

TEST(DirectionalCriticTiming, Score2000x56Warehouse)
{
  const DirectionalField f(FIELD_WAREHOUSE_YAML);
  const GlobalGrid grid = GlobalGrid::of_field(f);
  const std::size_t B = 2000, T = 56;
  // Como o MPPI: partindo do robo em (5, 0.8) no corredor A, rumo 0 ou pi, velocidades
  // amostradas (vx em [0, 0.26], wz em [-1, 1] com ruido), dt = 0,05 s.
  std::mt19937 rng(42);
  std::normal_distribution<double> nv(0.0, 0.2), nw(0.0, 0.4);
  std::vector<float> X(B * T), Y(B * T);
  for (std::size_t b = 0; b < B; ++b) {
    double x = 5.0, y = 0.8, a = (b % 2) ? 3.14159 : 0.0, v = 0.2, w = 0.0;
    for (std::size_t k = 0; k < T; ++k) {
      v = std::clamp(v + 0.2 * nv(rng), 0.0, 0.26);
      w = std::clamp(w + 0.2 * nw(rng), -1.0, 1.0);
      a += w * 0.05;
      x += v * std::cos(a) * 0.05;
      y += v * std::sin(a) * 0.05;
      X[b * T + k] = static_cast<float>(x);
      Y[b * T + k] = static_cast<float>(y);
    }
  }
  // costmap local 3 x 3 m em volta do robo, com custos variados (inflacao)
  nav2_costmap_2d::Costmap2D cm(60, 60, 0.05, 3.5, -0.7, 0);
  for (unsigned int j = 0; j < 60; ++j) {
    for (unsigned int i = 0; i < 60; ++i) {
      cm.setCost(i, j, static_cast<unsigned char>((i * 7 + j * 13) % 200));
    }
  }
  const Transform2D tf = Transform2D::from_yaw(0.01, 0.02, -0.03);
  std::vector<double> ms;
  double checksum = 0.0;
  for (int r = 0; r < 200; ++r) {
    const auto t0 = std::chrono::steady_clock::now();
    double s = 0.0;
    for (std::size_t b = 0; b < B; ++b) {
      s += trajectory_directional_cost(f, grid, &cm, tf, &X[b * T], &Y[b * T], T, ScoreParams());
    }
    ms.push_back(std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count());
    checksum = s;
  }
  // celulas com campo nao nulo (as que fazem a conta inteira)
  std::size_t nonzero = 0;
  for (std::size_t n = 0; n < B * T; ++n) {
    const auto c = f.at_point(X[n], Y[n]);
    nonzero += (c.kappa() > 0.0 || c.dh_dx != 0.0 || c.dh_dy != 0.0);
  }
  std::sort(ms.begin(), ms.end());
  std::printf(
    "[tempo] score 2000 x 56 no field_warehouse: min %.3f ms, mediana %.3f ms, p95 %.3f ms, "
    "max %.3f ms (200 repeticoes); pontos com campo nao nulo: %.1f%%; soma D = %.3f\n",
    ms.front(), ms[ms.size() / 2], ms[ms.size() * 95 / 100], ms.back(),
    100.0 * static_cast<double>(nonzero) / static_cast<double>(B * T), checksum);
  EXPECT_GT(checksum, 0.0);
  EXPECT_LT(ms[ms.size() / 2], 50.0);
}

int main(int argc, char ** argv)
{
  ::testing::InitGoogleTest(&argc, argv);
  rclcpp::init(argc, argv);
  const int r = RUN_ALL_TESTS();
  rclcpp::shutdown();
  return r;
}
