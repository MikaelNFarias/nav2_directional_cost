// Leitura do arquivo do campo direcional (mesmo formato de
// directional_cost_core.directional_field.save_field, versoes 1 e 2) e custo de um trecho.
//
// .bin: float32 little-endian, H x W x C, canal mais rapido: o canal c da celula (i, j)
// (coluna i, linha j) esta no indice (j * W + i) * C + c. Canais:
// versao 2 (I6.5, C = 6): [kappa*e_x, kappa*e_y, dh/dx, dh/dy, steep, b_centerline];
// versao 1 (C = 5): os 5 primeiros, lidos com b = 0 e gamma = 0 (custo de antes do I6.5).
// Linha 0 = menor y, como o costmap. O custo de base da celula e
// c0' = c0 (1 + gamma b) (penalidade da linha central, gamma e w no .yaml).
#ifndef DIRECTIONAL_COST_CPP__FIELD_HPP_
#define DIRECTIONAL_COST_CPP__FIELD_HPP_

#include <yaml-cpp/yaml.h>

#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#include "directional_cost_cpp/metric.hpp"

namespace directional_cost_cpp
{

constexpr int kFieldFormatVersion = 2;
constexpr int kNumChannels = 6;           // versao 2; a versao 1 tem os 5 primeiros
inline const std::array<const char *, kNumChannels> & channel_names()
{
  static const std::array<const char *, kNumChannels> names{
    "kappa_e_x", "kappa_e_y", "dh_dx", "dh_dy", "steep", "b_centerline"};
  return names;
}

// Os canais de uma celula (zero fora da grade; b = 0 na versao 1).
struct FieldCell
{
  double kappa_e_x{0.0};
  double kappa_e_y{0.0};
  double dh_dx{0.0};
  double dh_dy{0.0};
  double steep{0.0};
  double b{0.0};

  Vec2 kappa_e() const {return {kappa_e_x, kappa_e_y};}
  Vec2 grad_h() const {return {dh_dx, dh_dy};}
  double kappa() const {return std::hypot(kappa_e_x, kappa_e_y);}
  bool is_steep() const {return steep > 0.5;}
};

class DirectionalField
{
public:
  DirectionalField() = default;
  explicit DirectionalField(const std::string & yaml_path) {load(yaml_path);}

  // Le o .yaml e o .bin indicado nele (relativo a pasta do .yaml). Erro: std::runtime_error.
  void load(const std::string & yaml_path)
  {
    YAML::Node meta;
    try {
      meta = YAML::LoadFile(yaml_path);
    } catch (const YAML::Exception & ex) {
      throw std::runtime_error("campo: nao consegui ler " + yaml_path + ": " + ex.what());
    }
    const int version = meta["format_version"] ? meta["format_version"].as<int>() : 0;
    if (version != 1 && version != kFieldFormatVersion) {
      throw std::runtime_error("campo: versao do formato nao suportada em " + yaml_path);
    }
    const int nch = version == 1 ? kNumChannels - 1 : kNumChannels;
    if (meta["dtype"].as<std::string>() != "float32" ||
      meta["byte_order"].as<std::string>() != "little")
    {
      throw std::runtime_error("campo: so float32 little-endian e suportado");
    }
    const YAML::Node ch = meta["channels"];
    if (!ch || !ch.IsSequence() || static_cast<int>(ch.size()) != nch) {
      throw std::runtime_error("campo: lista de canais inesperada em " + yaml_path);
    }
    for (int c = 0; c < nch; ++c) {
      if (ch[c].as<std::string>() != channel_names()[c]) {
        throw std::runtime_error("campo: canal " + std::to_string(c) + " deveria ser " +
                channel_names()[c]);
      }
    }
    width_ = meta["width"].as<int>();
    height_ = meta["height"].as<int>();
    resolution_ = meta["resolution"].as<double>();
    origin_x_ = meta["origin"][0].as<double>();
    origin_y_ = meta["origin"][1].as<double>();
    if (width_ <= 0 || height_ <= 0 || !(resolution_ > 0.0)) {
      throw std::runtime_error("campo: grade invalida em " + yaml_path);
    }
    lam_ = meta["weights"]["lam"].as<double>();
    w_ = meta["weights"]["w"].as<double>();
    const YAML::Node rp = meta["ramp_params"];
    if (rp["C_rr"]) {
      throw std::runtime_error(
              "campo: " + yaml_path + " tem ramp_params.C_rr, que saiu do modelo (c_b = c0); "
              "gere o campo de novo com generate_field.py");
    }
    ramp_params_.phi_lim_deg = rp["phi_lim_deg"].as<double>();
    ramp_params_.eps = rp["eps"].as<double>();
    ramp_params_.delta_max = rp["delta_max"].as<double>();
    ramp_params_.rho_f = rp["rho_f"].as<double>();
    ramp_params_.rho_l = rp["rho_l"].as<double>();
    if (version == 1) {
      gamma_ = 0.0;           // antes do I6.5: sem penalidade da linha central
      centerline_w_ = 0.3;
    } else {
      const YAML::Node cl = meta["centerline_penalty"];
      if (!cl || !cl["gamma"] || !cl["w"]) {
        throw std::runtime_error("campo: falta centerline_penalty (gamma, w) em " + yaml_path);
      }
      gamma_ = cl["gamma"].as<double>();
      centerline_w_ = cl["w"].as<double>();
    }
    const YAML::Node val = meta["validation"];
    has_validation_ = val && val.IsMap();
    if (has_validation_) {
      q_max_ = val["q_max"].as<double>();
      C_min_ = val["C_min"].as<double>();
    }

    std::string dir = yaml_path;
    const auto slash = dir.find_last_of('/');
    dir = (slash == std::string::npos) ? std::string(".") : dir.substr(0, slash);
    const std::string bin_path = dir + "/" + meta["data_file"].as<std::string>();
    std::ifstream f(bin_path, std::ios::binary | std::ios::ate);
    if (!f) {
      throw std::runtime_error("campo: nao consegui abrir " + bin_path);
    }
    const std::size_t n = static_cast<std::size_t>(width_) * height_ * nch;
    if (static_cast<std::size_t>(f.tellg()) != n * sizeof(float)) {
      throw std::runtime_error("campo: " + bin_path + " tem " + std::to_string(f.tellg()) +
              " bytes; esperado " + std::to_string(n * sizeof(float)));
    }
    f.seekg(0);
    data_.resize(n);
    f.read(reinterpret_cast<char *>(data_.data()), static_cast<std::streamsize>(n * sizeof(float)));
    if (!host_is_little_endian()) {
      for (float & v : data_) {
        v = byteswap(v);
      }
    }
    num_channels_ = nch;
    version_ = version;
    yaml_path_ = yaml_path;
  }

  bool loaded() const {return !data_.empty();}
  int width() const {return width_;}
  int height() const {return height_;}
  double resolution() const {return resolution_;}
  double origin_x() const {return origin_x_;}
  double origin_y() const {return origin_y_;}
  double lam() const {return lam_;}
  double w() const {return w_;}
  double gamma() const {return gamma_;}                  // penalidade da linha central
  double centerline_w() const {return centerline_w_;}
  int format_version() const {return version_;}
  const RampParams & ramp_params() const {return ramp_params_;}
  bool has_validation() const {return has_validation_;}
  double q_max() const {return q_max_;}
  double C_min() const {return C_min_;}     // menor limite inferior do custo com c0 = 1
  const std::string & path() const {return yaml_path_;}

  bool in_bounds(int i, int j) const {return i >= 0 && j >= 0 && i < width_ && j < height_;}

  // Celula (i, j) = (coluna, linha) que contem o ponto (x, y); pode estar fora da grade.
  std::pair<int, int> world_to_cell(double x, double y) const
  {
    return {static_cast<int>(std::floor((x - origin_x_) / resolution_)),
      static_cast<int>(std::floor((y - origin_y_) / resolution_))};
  }

  // Os canais da celula (i, j); campo zero fora da grade.
  FieldCell at(int i, int j) const
  {
    FieldCell c;
    if (!in_bounds(i, j)) {
      return c;
    }
    const float * p = data_.data() + (static_cast<std::size_t>(j) * width_ + i) * num_channels_;
    c.kappa_e_x = p[0];
    c.kappa_e_y = p[1];
    c.dh_dx = p[2];
    c.dh_dy = p[3];
    c.steep = p[4];
    if (num_channels_ > 5) {
      c.b = p[5];
    }
    return c;
  }

  // Os canais da celula que contem o ponto (x, y) do referencial do mapa.
  FieldCell at_point(double x, double y) const
  {
    const auto ij = world_to_cell(x, y);
    return at(ij.first, ij.second);
  }

  // Metrica combinada da celula (i, j), com custo de base c0 (campo zero fora da grade).
  // Na celula, o custo de base e c0' = c0 (1 + gamma b) (penalidade da linha central, I6.5).
  RandersMetric metric_at_cell(double c0, int i, int j) const
  {
    const FieldCell c = at(i, j);
    return combined_metric(
      penalized_base_cost(c0, gamma_, c.b), c.grad_h(), c.kappa_e(), lam_, ramp_params_);
  }

  // Metrica combinada da celula que contem (x, y), com custo de base c0.
  RandersMetric metric_at(double c0, double x, double y) const
  {
    const auto ij = world_to_cell(x, y);
    return metric_at_cell(c0, ij.first, ij.second);
  }

private:
  static bool host_is_little_endian()
  {
    const std::uint16_t one = 1;
    std::uint8_t b;
    std::memcpy(&b, &one, 1);
    return b == 1;
  }
  static float byteswap(float v)
  {
    std::uint32_t u;
    std::memcpy(&u, &v, 4);
    u = (u >> 24) | ((u >> 8) & 0xff00u) | ((u << 8) & 0xff0000u) | (u << 24);
    std::memcpy(&v, &u, 4);
    return v;
  }

  int width_{0};
  int height_{0};
  double resolution_{0.0};
  double origin_x_{0.0};
  double origin_y_{0.0};
  double lam_{1.0};
  double w_{0.0};
  double gamma_{0.0};
  double centerline_w_{0.3};
  int num_channels_{kNumChannels};
  int version_{0};
  RampParams ramp_params_;
  bool has_validation_{false};
  double q_max_{0.0};
  double C_min_{0.0};
  std::vector<float> data_;
  std::string yaml_path_;
};

// Custo por unidade de comprimento C(u) na celula (i, j), para a direcao unitaria u, com
// custo de base c0. E o que o Smac usa (Node2D::getTraversalCost): indexa o campo pelo
// mesmo indice de celula (mx, my) do costmap, sem passar por coordenadas do mundo.
inline double cost_at_cell(const DirectionalField & field, double c0, int i, int j, const Vec2 & u)
{
  return randers_cost(field.metric_at_cell(c0, i, j), u);
}

// Custo de ir de (x0, y0) a (x1, y1): comprimento * C(celula de destino, direcao do trecho)
// (custo discreto, Secao 4.1), com a metrica da celula que contem (x1, y1) -- a mesma celula
// de que o Smac le o costmap (Node2D::getTraversalCost). Nos passos do Smac (x1, y1) e o
// centro da celula, entao a escolha nao depende de arredondamento. c0 e o custo de base.
// Fora da grade o campo e zero: C = c0 em qualquer direcao.
// Celulas steep nao sao tratadas aqui: devem ser obstaculo no costmap.
inline double edge_cost(
  const DirectionalField & field, double c0, double x0, double y0, double x1, double y1)
{
  const double dx = x1 - x0, dy = y1 - y0;
  const double length = std::hypot(dx, dy);
  if (length <= 0.0) {
    return 0.0;
  }
  const auto ij = field.world_to_cell(x1, y1);
  return length * cost_at_cell(field, c0, ij.first, ij.second, Vec2{dx / length, dy / length});
}

}  // namespace directional_cost_cpp

#endif  // DIRECTIONAL_COST_CPP__FIELD_HPP_
