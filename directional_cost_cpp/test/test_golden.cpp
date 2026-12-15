// Conferencia C++ x Python em larga escala: le os arquivos de referencia gerados por
// directional_cost_core/scripts/make_golden.py e compara caso a caso.
#include <gtest/gtest.h>

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include "directional_cost_cpp/field.hpp"

using directional_cost_cpp::DirectionalField;
using directional_cost_cpp::RandersMetric;
using directional_cost_cpp::Vec2;
using directional_cost_cpp::asymmetry_ratio;
using directional_cost_cpp::combined_metric;
using directional_cost_cpp::cost_lower_bound;
using directional_cost_cpp::edge_cost;
using directional_cost_cpp::randers_cost;

namespace
{
constexpr double kTol = 1e-9;

// Linhas numericas do CSV (ignora comentarios '#' e o cabecalho).
std::vector<std::vector<double>> read_csv(const std::string & path, std::size_t ncols)
{
  std::ifstream f(path);
  if (!f) {
    throw std::runtime_error("nao consegui abrir " + path);
  }
  std::vector<std::vector<double>> rows;
  std::string line;
  bool header = true;
  while (std::getline(f, line)) {
    if (line.empty() || line[0] == '#') {
      continue;
    }
    if (header) {
      header = false;
      continue;
    }
    std::vector<double> r;
    std::stringstream ss(line);
    std::string tok;
    while (std::getline(ss, tok, ',')) {
      r.push_back(std::strtod(tok.c_str(), nullptr));     // le "nan" tambem
    }
    if (r.size() != ncols) {
      throw std::runtime_error("linha com " + std::to_string(r.size()) + " colunas em " + path);
    }
    rows.push_back(r);
  }
  return rows;
}

struct MaxErr
{
  double abs{0.0};
  double rel{0.0};
  std::size_t row{0};
  double py{0.0};
  double cpp{0.0};

  void add(std::size_t k, double py_value, double cpp_value)
  {
    const double e = std::abs(py_value - cpp_value);
    if (e > abs || k == 0) {
      abs = e;
      row = k;
      py = py_value;
      cpp = cpp_value;
    }
    rel = std::max(rel, e / std::max(std::abs(py_value), 1e-300));
  }

  std::string text(const char * what) const
  {
    char buf[256];
    std::snprintf(buf, sizeof(buf),
      "%-16s maior erro absoluto %.3e (caso %zu: Python %.17g, C++ %.17g); maior erro relativo %.3e",
      what, abs, row, py, cpp, rel);
    return buf;
  }
};
}  // namespace

TEST(Golden, MetricaCombinada10000Casos)
{
  const auto rows = read_csv(std::string(GOLDEN_DIR) + "/golden_metric.csv", 11);
  ASSERT_EQ(rows.size(), 10000u);
  MaxErr e_cost, e_q, e_lb;
  std::size_t n_lb = 0, n_q_gt_1 = 0;
  for (std::size_t k = 0; k < rows.size(); ++k) {
    const auto & r = rows[k];
    const RandersMetric m = combined_metric(r[0], Vec2{r[1], r[2]}, Vec2{r[3], r[4]}, r[5]);
    const double cost = randers_cost(m, Vec2{r[6], r[7]});
    const double q = asymmetry_ratio(m);
    e_cost.add(k, r[8], cost);
    e_q.add(k, r[9], q);
    EXPECT_NEAR(cost, r[8], kTol) << "caso " << k;
    EXPECT_NEAR(q, r[9], kTol) << "caso " << k;
    if (std::isnan(r[10])) {          // Python: q > 1, sem limite inferior
      ++n_q_gt_1;
      EXPECT_GT(q, 1.0) << "caso " << k;
      EXPECT_THROW(cost_lower_bound(m), std::domain_error) << "caso " << k;
    } else {
      ++n_lb;
      const double lb = cost_lower_bound(m);
      e_lb.add(k, r[10], lb);
      EXPECT_NEAR(lb, r[10], kTol) << "caso " << k;
    }
  }
  std::cout << "[ golden   ] metrica: " << rows.size() << " casos (" << n_lb << " com limite inferior, "
            << n_q_gt_1 << " com q > 1, onde o C++ recusa o limite como o Python)\n"
            << "[ golden   ] " << e_cost.text("custo C(u):") << "\n"
            << "[ golden   ] " << e_q.text("q:") << "\n"
            << "[ golden   ] " << e_lb.text("limite inferior:") << std::endl;
  RecordProperty("max_err_cost", std::to_string(e_cost.abs));
  RecordProperty("max_err_q", std::to_string(e_q.abs));
  RecordProperty("max_err_lower_bound", std::to_string(e_lb.abs));
}

TEST(Golden, Arestas10000SobreOFieldWarehouse)
{
  const DirectionalField f(FIELD_WAREHOUSE_YAML);
  const auto rows = read_csv(std::string(GOLDEN_DIR) + "/golden_edges.csv", 6);
  ASSERT_EQ(rows.size(), 10000u);
  MaxErr e_edge;
  std::size_t outside = 0, ramp = 0, corridor = 0, none = 0;
  for (std::size_t k = 0; k < rows.size(); ++k) {
    const auto & r = rows[k];
    const double c = edge_cost(f, r[0], r[1], r[2], r[3], r[4]);
    e_edge.add(k, r[5], c);
    EXPECT_NEAR(c, r[5], kTol) << "aresta " << k;
    const auto ij = f.world_to_cell(r[3], r[4]);     // celula de destino
    const auto cell = f.at(ij.first, ij.second);
    if (!f.in_bounds(ij.first, ij.second)) {
      ++outside;
    } else if (cell.dh_dx != 0.0 || cell.dh_dy != 0.0) {
      ++ramp;
    } else if (cell.kappa() > 0.0) {
      ++corridor;
    } else {
      ++none;
    }
  }
  std::cout << "[ golden   ] arestas: " << rows.size() << " (celula de destino: " << ramp << " em rampa, "
            << corridor << " em corredor, " << none << " sem campo, " << outside
            << " fora da grade)\n"
            << "[ golden   ] " << e_edge.text("edge_cost:") << std::endl;
  RecordProperty("max_err_edge_cost", std::to_string(e_edge.abs));
}
