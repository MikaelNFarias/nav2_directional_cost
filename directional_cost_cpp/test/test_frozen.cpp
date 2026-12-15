// Testes do costmap congelado (I8.1): conversao m' = 252 (C(u_psi) - 1) / w.
#include <gtest/gtest.h>

#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include "directional_cost_cpp/frozen.hpp"

using directional_cost_cpp::DirectionalField;
using directional_cost_cpp::FrozenReport;
using directional_cost_cpp::freeze_costmap;
using directional_cost_cpp::frozen_value;

namespace
{
constexpr int kW = 300, kH = 160;
constexpr double kPi = 3.14159265358979323846;

std::vector<unsigned char> read_bytes(const std::string & path, std::size_t n, std::size_t offset = 0)
{
  std::ifstream f(path, std::ios::binary);
  if (!f) {
    throw std::runtime_error("nao abriu " + path);
  }
  f.seekg(static_cast<std::streamoff>(offset));
  std::vector<unsigned char> v(n);
  f.read(reinterpret_cast<char *>(v.data()), static_cast<std::streamsize>(n));
  if (f.gcount() != static_cast<std::streamsize>(n)) {
    throw std::runtime_error("curto: " + path);
  }
  return v;
}

std::vector<unsigned char> costmap() {return read_bytes(COSTMAP_BIN, kW * kH);}
}  // namespace

TEST(Frozen, ValorDeUmaCelula)
{
  // C = c0 = 1 + w m / 252 da m' = m, para todo m livre e alguns w
  for (double w : {0.5, 1.0, 2.0, 3.7}) {
    for (int m = 0; m <= 252; ++m) {
      EXPECT_EQ(frozen_value(1.0 + w * m / 252.0, w), m) << "w " << w << ", m " << m;
    }
  }
  // saturacao: C < 1 -> 0; C > 1 + w -> 252; arredondamento floor(x + 0.5)
  EXPECT_EQ(frozen_value(0.7, 2.0), 0);
  EXPECT_EQ(frozen_value(1.0 - 1e-12, 2.0), 0);
  EXPECT_EQ(frozen_value(3.0, 2.0), 252);
  EXPECT_EQ(frozen_value(10.0, 2.0), 252);
  EXPECT_EQ(frozen_value(1.0 + 2.0 * 10.49 / 252.0, 2.0), 10);
  EXPECT_EQ(frozen_value(1.0 + 2.0 * 10.51 / 252.0, 2.0), 11);
}

TEST(Frozen, CampoVazioNaoMudaNada)
{
  const DirectionalField f(FIELD_EMPTY_YAML);
  const auto orig = costmap();
  for (double psi : {0.0, 0.3, kPi / 2, 2.0, kPi, -2.5, 5.0}) {
    auto c = orig;
    const FrozenReport r = freeze_costmap(f, c.data(), kW, kH, psi, f.w());
    EXPECT_EQ(c, orig) << "psi " << psi;
    EXPECT_EQ(r.cells_changed, 0u);
    EXPECT_EQ(r.below_1, 0u);
    EXPECT_EQ(r.above_252, 0u);
    EXPECT_EQ(r.cells_free, 32184u);
  }
}

TEST(Frozen, CorredorSaturacaoEOcupadas)
{
  // field_warehouse: corredor A (+x, kappa = 1) na celula (100, 16), m = 0 no costmap
  const DirectionalField f(FIELD_WAREHOUSE_YAML);
  auto c = costmap();
  ASSERT_EQ(c[16 * kW + 100], 0);
  const auto orig = c;
  auto a = c, b = c, s = c;
  freeze_costmap(f, a.data(), kW, kH, 0.0, 2.0);        // a favor: C = c0 = 1 -> 0
  freeze_costmap(f, b.data(), kW, kH, kPi, 2.0);        // contra: C = 3 -> 252
  freeze_costmap(f, s.data(), kW, kH, kPi / 2, 2.0);    // de lado: C = 2 -> 126
  EXPECT_EQ(a[16 * kW + 100], 0);
  EXPECT_EQ(b[16 * kW + 100], 252);
  EXPECT_EQ(s[16 * kW + 100], 126);
  // inscritas, letais e desconhecidas nao mudam
  for (std::size_t k = 0; k < orig.size(); ++k) {
    if (orig[k] > 252) {
      ASSERT_EQ(a[k], orig[k]);
      ASSERT_EQ(b[k], orig[k]);
    }
  }
  // grade diferente
  std::vector<unsigned char> small(10 * 10, 0);
  EXPECT_THROW(freeze_costmap(f, small.data(), 10, 10, 0.0, 2.0), std::runtime_error);
  EXPECT_THROW(freeze_costmap(f, c.data(), kW, kH, 0.0, 0.0), std::invalid_argument);
}

TEST(Golden, CongeladoIgualAoPython)
{
  // golden_frozen.{csv,bin}: 20 costmaps congelados pelo Python (2 campos x 10 psi)
  std::ifstream csv(std::string(GOLDEN_DIR) + "/golden_frozen.csv");
  ASSERT_TRUE(csv);
  const DirectionalField fw(FIELD_WAREHOUSE_YAML), fr(FIELD_RING_YAML);
  const auto orig = costmap();
  std::string line;
  bool header = true;
  std::size_t n = 0, diff_cells = 0;
  while (std::getline(csv, line)) {
    if (line.empty() || line[0] == '#') {
      continue;
    }
    if (header) {
      header = false;
      continue;
    }
    std::stringstream ss(line);
    std::string name, tok;
    std::getline(ss, name, ',');
    std::vector<double> v;
    while (std::getline(ss, tok, ',')) {
      v.push_back(std::stod(tok));
    }
    ASSERT_EQ(v.size(), 6u);
    const DirectionalField & f = name == "warehouse" ? fw : fr;
    auto c = orig;
    const FrozenReport r = freeze_costmap(f, c.data(), kW, kH, v[1], f.w());
    const auto py = read_bytes(std::string(GOLDEN_DIR) + "/golden_frozen.bin", kW * kH, n * kW * kH);
    for (std::size_t k = 0; k < c.size(); ++k) {
      diff_cells += c[k] != py[k] ? 1 : 0;
    }
    EXPECT_EQ(c, py) << name << " psi " << v[1];
    EXPECT_EQ(r.cells_free, static_cast<std::size_t>(v[2]));
    EXPECT_EQ(r.cells_changed, static_cast<std::size_t>(v[3]));
    EXPECT_EQ(r.below_1, static_cast<std::size_t>(v[4]));
    EXPECT_EQ(r.above_252, static_cast<std::size_t>(v[5]));
    ++n;
  }
  EXPECT_EQ(n, 20u);
  std::cout << "[ golden   ] congelado: " << n << " costmaps (" << n * kW * kH << " celulas), "
            << diff_cells << " diferentes do Python" << std::endl;
}
