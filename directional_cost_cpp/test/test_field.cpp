// Testes da leitura do arquivo do campo e do custo de um trecho.
#include <gtest/gtest.h>

#include <cmath>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <vector>

#include "directional_cost_cpp/field.hpp"

using directional_cost_cpp::DirectionalField;
using directional_cost_cpp::FieldCell;
using directional_cost_cpp::RandersMetric;
using directional_cost_cpp::Vec2;
using directional_cost_cpp::asymmetry_ratio;
using directional_cost_cpp::combined_metric;
using directional_cost_cpp::cost_lower_bound;
using directional_cost_cpp::cost_at_cell;
using directional_cost_cpp::edge_cost;
using directional_cost_cpp::randers_cost;

namespace
{
const double kCb1 = 1.0;     // c_b = c0 = 1

void expect_zero(const FieldCell & c)
{
  EXPECT_EQ(c.kappa_e_x, 0.0);
  EXPECT_EQ(c.kappa_e_y, 0.0);
  EXPECT_EQ(c.dh_dx, 0.0);
  EXPECT_EQ(c.dh_dy, 0.0);
  EXPECT_EQ(c.steep, 0.0);
}

// Campo sintetico 4 x 3 com origem (-1, 2) e resolucao 0.5: canal c da celula (i, j) = 100 j + 10 i + c.
std::string write_synthetic(const std::string & name, int version = 1, int drop_bytes = 0)
{
  const std::string dir = ::testing::TempDir();
  const std::string yaml = dir + name + ".yaml";
  std::ofstream y(yaml);
  y << "format_version: " << version << "\n"
    << "data_file: " << name << ".bin\ndtype: float32\nbyte_order: little\n"
    << "resolution: 0.5\norigin: [-1.0, 2.0]\nwidth: 4\nheight: 3\n"
    << (version == 2 ? "channels: [kappa_e_x, kappa_e_y, dh_dx, dh_dy, steep, b_centerline]\n" :
    "channels: [kappa_e_x, kappa_e_y, dh_dx, dh_dy, steep]\n")
    << (version == 2 ? "centerline_penalty: {gamma: 0.5, w: 0.3}\n" : "")
    << "weights: {w: 2.0, lam: 3.0}\n"
    << "ramp_params: {phi_lim_deg: 12.0, eps: 3.0, delta_max: 6.0, rho_f: 5.0, rho_l: 7.0}\n"
    << "validation: null\nsources: {}\n";
  std::vector<float> data;
  for (int j = 0; j < 3; ++j) {
    for (int i = 0; i < 4; ++i) {
      for (int c = 0; c < (version == 2 ? 6 : 5); ++c) {
        data.push_back(static_cast<float>(100 * j + 10 * i + c));
      }
    }
  }
  std::ofstream b(dir + name + ".bin", std::ios::binary);
  b.write(reinterpret_cast<const char *>(data.data()),
    static_cast<std::streamsize>(data.size() * sizeof(float) - drop_bytes));
  return yaml;
}
}  // namespace

TEST(Field, SinteticoIndicesEOrdemDasLinhas)
{
  const DirectionalField f(write_synthetic("sintetico"));
  EXPECT_EQ(f.width(), 4);
  EXPECT_EQ(f.height(), 3);
  EXPECT_DOUBLE_EQ(f.resolution(), 0.5);
  EXPECT_DOUBLE_EQ(f.origin_x(), -1.0);
  EXPECT_DOUBLE_EQ(f.origin_y(), 2.0);
  EXPECT_DOUBLE_EQ(f.lam(), 3.0);
  EXPECT_DOUBLE_EQ(f.ramp_params().phi_lim_deg, 12.0);
  EXPECT_DOUBLE_EQ(f.ramp_params().rho_l, 7.0);
  EXPECT_FALSE(f.has_validation());
  for (int j = 0; j < 3; ++j) {
    for (int i = 0; i < 4; ++i) {
      const FieldCell c = f.at(i, j);
      EXPECT_EQ(c.kappa_e_x, 100 * j + 10 * i);
      EXPECT_EQ(c.steep, 100 * j + 10 * i + 4);
      // centro da celula: linha 0 = menor y
      const FieldCell p = f.at_point(-1.0 + (i + 0.5) * 0.5, 2.0 + (j + 0.5) * 0.5);
      EXPECT_EQ(p.dh_dy, 100 * j + 10 * i + 3);
    }
  }
  // bordas: a celula contem o lado de baixo/esquerda
  EXPECT_EQ(f.at_point(-1.0, 2.0).kappa_e_x, 0.0);
  EXPECT_EQ(f.at_point(-0.5, 2.5).kappa_e_x, 110.0);
}

TEST(Field, CampoZeroForaDaGrade)
{
  const DirectionalField f(write_synthetic("fora"));
  expect_zero(f.at(-1, 0));
  expect_zero(f.at(0, -1));
  expect_zero(f.at(4, 0));
  expect_zero(f.at(0, 3));
  expect_zero(f.at_point(-1.0001, 2.2));
  expect_zero(f.at_point(1.0, 2.2));         // x = origem + 4 * 0.5: ja fora
  expect_zero(f.at_point(0.0, 3.5));
  expect_zero(f.at_point(0.0, 1.99));
}

TEST(Field, ArquivosInvalidos)
{
  EXPECT_THROW(DirectionalField("/nao/existe.yaml"), std::runtime_error);
  EXPECT_THROW(DirectionalField(write_synthetic("versao", 3)), std::runtime_error);
  EXPECT_THROW(DirectionalField(write_synthetic("curto2", 2, 4)), std::runtime_error);
  EXPECT_THROW(DirectionalField(write_synthetic("curto", 1, 4)), std::runtime_error);
  // campo antigo com ramp_params.C_rr (antes de c_b = c0): recusado, pede para gerar de novo
  const std::string antigo = write_synthetic("antigo");
  {
    std::ifstream in(antigo);
    std::string txt((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
    const std::string chave = "ramp_params: {";
    txt.replace(txt.find(chave), chave.size(), chave + "C_rr: 0.02, ");
    std::ofstream(antigo) << txt;
  }
  try {
    DirectionalField f(antigo);
    ADD_FAILURE() << "campo com C_rr deveria ser recusado";
  } catch (const std::runtime_error & e) {
    EXPECT_NE(std::string(e.what()).find("C_rr"), std::string::npos) << e.what();
  }
}

TEST(Field, VersaoComCanalB)
{
  // versao 2 (I6.5): 6 canais, o sexto e b; gamma e w no .yaml
  const DirectionalField f(write_synthetic("v2", 2));
  EXPECT_EQ(f.format_version(), 2);
  EXPECT_DOUBLE_EQ(f.gamma(), 0.5);
  EXPECT_DOUBLE_EQ(f.centerline_w(), 0.3);
  const FieldCell c = f.at(2, 1);                    // 100 j + 10 i + c
  EXPECT_EQ(c.kappa_e_x, 120.0);
  EXPECT_EQ(c.steep, 124.0);
  EXPECT_EQ(c.b, 125.0);
  EXPECT_EQ(f.at(9, 9).b, 0.0);                      // fora da grade
  // versao 1: b = 0 e gamma = 0
  const DirectionalField v1(write_synthetic("v1", 1));
  EXPECT_EQ(v1.format_version(), 1);
  EXPECT_EQ(v1.gamma(), 0.0);
  EXPECT_EQ(v1.at(2, 1).b, 0.0);
  EXPECT_EQ(v1.at(2, 1).steep, 124.0);
}

TEST(EdgeCost, LinhaCentralCustaUmMaisGamma)
{
  // c0' = c0 (1 + gamma b); com kappa = 0 e sem rampa, C = c0' em qualquer direcao
  EXPECT_EQ(directional_cost_cpp::penalized_base_cost(1.7, 0.0, 0.8), 1.7);
  EXPECT_EQ(directional_cost_cpp::penalized_base_cost(1.7, 0.5, 0.0), 1.7);
  EXPECT_DOUBLE_EQ(directional_cost_cpp::penalized_base_cost(1.7, 0.5, 1.0), 1.5 * 1.7);
  // com kappa = 1 e b = 1, a favor custa (1 + gamma) c0
  const RandersMetric m = combined_metric(
    directional_cost_cpp::penalized_base_cost(1.7, 0.5, 1.0), Vec2{0.0, 0.0}, Vec2{1.0, 0.0}, 2.0);
  EXPECT_NEAR(randers_cost(m, Vec2{1.0, 0.0}), 1.5 * 1.7, 1e-12);
}

TEST(Field, LeituraDoFieldWarehouse)
{
  const DirectionalField f(FIELD_WAREHOUSE_YAML);
  EXPECT_EQ(f.width(), 300);
  EXPECT_EQ(f.height(), 160);
  EXPECT_DOUBLE_EQ(f.resolution(), 0.05);
  EXPECT_DOUBLE_EQ(f.origin_x(), 0.0);
  EXPECT_DOUBLE_EQ(f.origin_y(), 0.0);
  EXPECT_DOUBLE_EQ(f.lam(), 2.0);
  EXPECT_DOUBLE_EQ(f.w(), 2.0);
  EXPECT_DOUBLE_EQ(f.ramp_params().phi_lim_deg, 15.0);
  EXPECT_DOUBLE_EQ(f.ramp_params().eps, 4.0);
  EXPECT_DOUBLE_EQ(f.ramp_params().delta_max, 8.0);
  EXPECT_DOUBLE_EQ(f.ramp_params().rho_f, 10.0);
  EXPECT_DOUBLE_EQ(f.ramp_params().rho_l, 20.0);
  ASSERT_TRUE(f.has_validation());
  EXPECT_EQ(f.format_version(), 2);       // gerado de novo no I6.6, com a penalidade
  EXPECT_DOUBLE_EQ(f.gamma(), 0.5);
  EXPECT_DOUBLE_EQ(f.centerline_w(), 0.3);
  // b nas linhas do corredor B: y = 4,025 (j = 80, d = 0,025) e y = 3,825 (j = 76, d = 0,175)
  EXPECT_NEAR(f.at(140, 80).b, std::pow(std::cos(M_PI * 0.025 / 0.6), 2), 1e-7);
  EXPECT_NEAR(f.at(140, 76).b, std::pow(std::cos(M_PI * 0.175 / 0.6), 2), 1e-7);
  EXPECT_EQ(f.at(100, 16).b, 0.0);        // corredor A (mao unica)
  // a versao 1 congelada (antes do I6.6) tem os mesmos 5 canais
  const DirectionalField v1(FIELD_WAREHOUSE_V1_YAML);
  EXPECT_EQ(v1.format_version(), 1);
  EXPECT_EQ(v1.gamma(), 0.0);
  EXPECT_EQ(v1.at(140, 76).kappa_e_x, f.at(140, 76).kappa_e_x);

  // Celulas (i, j) com os valores lidos pelo Python (load_field).
  struct Ref {int i, j; double kx, ky, gx, gy, steep;};
  const Ref refs[] = {
    {140, 80, -0.019675925374031067, 0.0, 0.0, 0.0, 0.0},    // corredor B, linha central
    {140, 76, 0.6238425970077515, 0.0, 0.0, 0.0, 0.0},       // corredor B, mao sul (+x)
    {140, 84, -0.84375, 0.0, 0.0, 0.0, 0.0},                 // corredor B, mao norte (-x)
    {100, 16, 1.0, 0.0, 0.0, 0.0, 0.0},                      // corredor A (+x)
    {130, 144, -1.0, 0.0, 0.17632697522640228, 0.0, 0.0},    // corredor C sobre a bump_C
    {135, 136, -1.0, 0.0, 0.10302016139030457, 0.0, 0.0},    // celula do q maximo
    {258, 80, 0.0, 0.0, 0.0, 0.0, 0.0},                      // plano da ramp_east
  };
  for (const Ref & r : refs) {
    const FieldCell c = f.at(r.i, r.j);
    EXPECT_EQ(c.kappa_e_x, r.kx) << r.i << ", " << r.j;
    EXPECT_EQ(c.kappa_e_y, r.ky);
    EXPECT_EQ(c.dh_dx, r.gx);
    EXPECT_EQ(c.dh_dy, r.gy);
    EXPECT_EQ(c.steep, r.steep);
  }
  // ponto (x, y) -> celula (floor(x / 0.05), floor(y / 0.05))
  EXPECT_EQ(f.at_point(7.01, 3.81).kappa_e_x, f.at(140, 76).kappa_e_x);
  expect_zero(f.at_point(-0.01, 1.0));
  expect_zero(f.at_point(15.0, 1.0));
  expect_zero(f.at_point(3.0, 8.0));
}

TEST(Field, ValidacaoDoArquivoReproduzidaEmC)
{
  // q e limite inferior na celula do q maximo (136, 135) -> (i, j) = (135, 136), com c0 = 1.
  // O .bin guarda float32, por isso a tolerancia de 1e-6 em relacao ao Python (float64).
  const DirectionalField f(FIELD_WAREHOUSE_YAML);
  const FieldCell c = f.at(135, 136);
  const RandersMetric m = combined_metric(1.0, c.grad_h(), c.kappa_e(), f.lam(), f.ramp_params());
  EXPECT_NEAR(asymmetry_ratio(m), f.q_max(), 1e-6);
  EXPECT_NEAR(cost_lower_bound(m), f.C_min(), 1e-6);
  EXPECT_NEAR(f.q_max(), 0.6367337802401031, 1e-15);
  EXPECT_NEAR(f.C_min(), 0.7361078399608835, 1e-15);
}

TEST(EdgeCost, CorredorAFavorContraEForaDaGrade)
{
  const DirectionalField f(FIELD_WAREHOUSE_YAML);
  // corredor A (kappa = 1, +x) em y = 0.8: a favor = L c_b, contra = L c_b (1 + 2a), a = 1
  EXPECT_NEAR(edge_cost(f, 1.0, 5.0, 0.8, 5.5, 0.8), 0.5 * kCb1, 1e-6);
  EXPECT_NEAR(edge_cost(f, 1.0, 5.5, 0.8, 5.0, 0.8), 0.5 * kCb1 * 3.0, 1e-6);
  EXPECT_NEAR(edge_cost(f, 1.0, 5.0, 0.7, 5.0, 0.9), 0.2 * kCb1 * 2.0, 1e-6);   // transversal
  // fora da grade: campo zero, C = c_b = c0
  EXPECT_NEAR(edge_cost(f, 1.5, -2.0, -2.0, -1.0, -2.0), 1.0 * 1.5, 1e-12);
  // trecho nulo
  EXPECT_EQ(edge_cost(f, 1.0, 5.0, 0.8, 5.0, 0.8), 0.0);
}

TEST(EdgeCost, IgualAoCustoNaCelulaDeDestino)
{
  const DirectionalField f(FIELD_WAREHOUSE_YAML);
  // trecho na bump_C (corredor C + rampa), diagonal
  const double x0 = 6.70, y0 = 7.10, x1 = 6.86, y1 = 7.22;
  const FieldCell c = f.at_point(x1, y1);
  const RandersMetric m = combined_metric(1.3, c.grad_h(), c.kappa_e(), f.lam(), f.ramp_params());
  const double L = std::hypot(x1 - x0, y1 - y0);
  EXPECT_NEAR(edge_cost(f, 1.3, x0, y0, x1, y1), L * randers_cost(m, Vec2{(x1 - x0) / L, (y1 - y0) / L}),
    1e-14);
  EXPECT_NEAR(edge_cost(f, 1.3, x0, y0, x1, y1), randers_cost(m, Vec2{x1 - x0, y1 - y0}), 1e-14);
  // so a celula de destino conta: outra origem com a mesma direcao da o mesmo C por metro
  const double xs = x1 - 3.0 * (x1 - x0), ys = y1 - 3.0 * (y1 - y0);
  EXPECT_NEAR(edge_cost(f, 1.3, xs, ys, x1, y1), 3.0 * edge_cost(f, 1.3, x0, y0, x1, y1), 1e-13);
  // ida e volta entre centros de celulas vizinhas: cada sentido usa a sua celula de destino
  const double ax = 6.775, ay = 6.825, bx = 6.825, by = 6.825;    // (i, j) = (135, 136) -> (136, 136)
  const FieldCell ca = f.at(135, 136), cb = f.at(136, 136);
  const RandersMetric ma = combined_metric(1.0, ca.grad_h(), ca.kappa_e(), f.lam(), f.ramp_params());
  const RandersMetric mb = combined_metric(1.0, cb.grad_h(), cb.kappa_e(), f.lam(), f.ramp_params());
  EXPECT_NEAR(edge_cost(f, 1.0, ax, ay, bx, by), 0.05 * randers_cost(mb, Vec2{1, 0}), 1e-14);
  EXPECT_NEAR(edge_cost(f, 1.0, bx, by, ax, ay), 0.05 * randers_cost(ma, Vec2{-1, 0}), 1e-14);
}

TEST(EdgeCost, CustoPorCelulaIgualAoEdgeCostNoCentro)
{
  // cost_at_cell (indexado por (i, j), como no Smac) = edge_cost / comprimento num passo
  // entre centros de celulas vizinhas; fora da grade, C = c0.
  const DirectionalField f(FIELD_WAREHOUSE_YAML);
  const double r = 0.05;
  for (int i = 130; i < 140; ++i) {
    for (int j = 130; j < 140; ++j) {
      for (int di = -1; di <= 1; ++di) {
        for (int dj = -1; dj <= 1; ++dj) {
          if (di == 0 && dj == 0) {continue;}
          const double L = std::hypot(di, dj);
          const Vec2 u{di / L, dj / L};
          const double x1 = (i + 0.5) * r, y1 = (j + 0.5) * r;
          EXPECT_NEAR(cost_at_cell(f, 1.2, i, j, u) * L * r,
            edge_cost(f, 1.2, x1 - di * r, y1 - dj * r, x1, y1), 1e-14);
        }
      }
    }
  }
  EXPECT_EQ(cost_at_cell(f, 1.7, -1, 3, Vec2{1, 0}), 1.7);
  EXPECT_EQ(cost_at_cell(f, 1.7, 300, 3, Vec2{0, -1}), 1.7);
}

TEST(Field, AnelDeCirculacao)
{
  // field_ring (I3.4): anel anti-horario; nos centros dos cantos kappa = 1 e a seta na
  // diagonal da curva; corredor B sem campo; a favor do anel custa c0, contra custa 3 c0.
  const DirectionalField f(FIELD_RING_YAML);
  struct Corner {double x, y, ex, ey;};
  const double r = 1.0 / std::sqrt(2.0);
  const Corner corners[] = {
    {14.25, 0.8, r, r},      // sudeste: sul +x -> leste +y
    {14.25, 7.2, -r, r},     // nordeste: leste +y -> norte -x
    {2.25, 7.2, -r, -r},     // noroeste: norte -x -> oeste -y
    {2.25, 0.8, r, -r},      // sudoeste: oeste -y -> sul +x
  };
  for (const Corner & c : corners) {
    const FieldCell cell = f.at_point(c.x + 1e-4, c.y + 1e-4);
    EXPECT_NEAR(cell.kappa(), 1.0, 1e-6) << c.x << ", " << c.y;
    EXPECT_NEAR(cell.kappa_e_x, c.ex, 1e-6);
    EXPECT_NEAR(cell.kappa_e_y, c.ey, 1e-6);
  }
  expect_zero(f.at_point(7.0, 4.0));                      // corredor B: sem regra
  // cantos em L (I3.4b): sul e norte comecam em x = 1.6; a area oeste fica sem campo
  for (double y : {0.8, 4.0, 7.2}) {
    expect_zero(f.at_point(0.8, y));
    expect_zero(f.at_point(1.575, y));
  }
  // trecho leste (+y): passo de 0,05 m a favor e contra
  EXPECT_NEAR(edge_cost(f, 1.0, 14.225, 3.975, 14.225, 4.025), 0.05, 1e-9);
  EXPECT_NEAR(edge_cost(f, 1.0, 14.225, 4.025, 14.225, 3.975), 0.05 * 3.0, 1e-9);
  EXPECT_DOUBLE_EQ(f.lam(), 2.0);
  EXPECT_DOUBLE_EQ(f.w(), 2.0);
}
