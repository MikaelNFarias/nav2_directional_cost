// Custo direcional de Randers e metrica combinada de corredor e rampa (Secoes 4.2 a 4.7).
//
// Equivalente a directional_cost_core (Python): cost.randers_cost,
// metric.asymmetry_ratio / cost_lower_bound e combined.combined_metric.
// Contas 2x2 escritas a mao, em double, sem alocacao dinamica: estas funcoes sao
// chamadas milhoes de vezes pelo planejador.
#ifndef DIRECTIONAL_COST_CPP__METRIC_HPP_
#define DIRECTIONAL_COST_CPP__METRIC_HPP_

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace directional_cost_cpp
{

constexpr double kPi = 3.14159265358979323846;

struct Vec2
{
  double x{0.0};
  double y{0.0};
};

inline double dot(const Vec2 & a, const Vec2 & b) {return a.x * b.x + a.y * b.y;}
inline double norm(const Vec2 & a) {return std::hypot(a.x, a.y);}

// Matriz 2x2 simetrica [[xx, xy], [xy, yy]].
struct Sym2
{
  double xx{0.0};
  double xy{0.0};
  double yy{0.0};

  double det() const {return xx * yy - xy * xy;}
  double quad(const Vec2 & u) const {return xx * u.x * u.x + 2.0 * xy * u.x * u.y + yy * u.y * u.y;}
  // Menor autovalor.
  double lambda_min() const
  {
    const double m = 0.5 * (xx + yy);
    const double r = std::hypot(0.5 * (xx - yy), xy);
    return m - r;
  }
  // Definida positiva (criterio de Sylvester).
  bool positive_definite() const {return xx > 0.0 && det() > 0.0;}
};

// Metrica de Randers de uma celula: C(u) = sqrt(u^T M u) + <omega, u>.
struct RandersMetric
{
  Sym2 M;
  Vec2 omega;
};

// Parametros da rampa (valores padrao ESTIPULADOS para o TurtleBot3 Burger, nao medidos;
// os mesmos de directional_cost_core.ramp.RampParams). Sem C_rr: a resistencia ao
// rolamento esta no c0 (a energia de rolamento por metro horizontal e a mesma em qualquer
// inclinacao), entao c_b = c0.
struct RampParams
{
  double phi_lim_deg{15.0};   // inclinacao limite (graus)
  double eps{4.0};            // peso da energia
  double delta_max{8.0};      // risco de descida em phi_lim
  double rho_f{10.0};         // peso ao longo do gradiente
  double rho_l{20.0};         // peso ao longo da curva de nivel

  double tan_phi_lim() const {return std::tan(phi_lim_deg * kPi / 180.0);}
};

// Tolerancia de arredondamento em q = 1 (a mesma do Python, _Q_TOL).
constexpr double kQTol = 1e-12;

// C(u) = sqrt(u^T M u) + <omega, u>. u nao precisa ser unitario (C e positivamente homogenea).
inline double randers_cost(const Sym2 & M, const Vec2 & omega, const Vec2 & u)
{
  return std::sqrt(std::max(M.quad(u), 0.0)) + dot(omega, u);
}

inline double randers_cost(const RandersMetric & m, const Vec2 & u)
{
  return randers_cost(m.M, m.omega, u);
}

// q = sqrt(omega^T M^{-1} omega). Erro (std::invalid_argument) se M nao for definida positiva.
inline double asymmetry_ratio(const Sym2 & M, const Vec2 & omega)
{
  if (!M.positive_definite()) {
    throw std::invalid_argument("asymmetry_ratio: M nao e definida positiva");
  }
  const double d = M.det();
  // M^{-1} = [[yy, -xy], [-xy, xx]] / det
  const double v = (M.yy * omega.x * omega.x - 2.0 * M.xy * omega.x * omega.y +
    M.xx * omega.y * omega.y) / d;
  return std::sqrt(std::max(v, 0.0));
}

inline double asymmetry_ratio(const RandersMetric & m) {return asymmetry_ratio(m.M, m.omega);}

// Limite inferior do custo de qualquer direcao unitaria: sqrt(lambda_min(M)) * (1 - q)
// (Secao 4.7). Erro (std::domain_error) se q > 1 (metrica mal formada).
inline double cost_lower_bound(const Sym2 & M, const Vec2 & omega)
{
  const double q = asymmetry_ratio(M, omega);
  if (q > 1.0 + kQTol) {
    throw std::domain_error("cost_lower_bound: q > 1, metrica mal formada");
  }
  return std::sqrt(M.lambda_min()) * std::max(1.0 - q, 0.0);
}

inline double cost_lower_bound(const RandersMetric & m) {return cost_lower_bound(m.M, m.omega);}

// Custo de base com a penalidade da linha central dos corredores de mao dupla (I6.5):
// c0' = c0 * (1 + gamma * b), b em [0, 1] o canal b_centerline do campo. Com gamma = 0 ou
// b = 0, c0' = c0 * 1 = c0 exatamente. Mesma conta de centerline.penalized_base_cost.
inline double penalized_base_cost(double c0, double gamma, double b)
{
  return c0 * (1.0 + gamma * b);
}

// Metrica combinada de corredor e rampa na mesma celula (Secao 4.6):
//   c_b   = c0 (a resistencia ao rolamento ja esta no c0)
//   a     = lam * kappa / 2
//   M     = (1 + a)^2 c_b^2 I + rho_f g g^T + rho_l n n^T,  n = g girado de 90 graus
//   omega = (eps - delta) g - a c_b e,  delta = delta_max (|g| / tan(phi_lim))^2
// Recebe kappa*e (como no arquivo do campo): a * e = (lam / 2) * (kappa*e).
inline RandersMetric combined_metric(
  double c0, const Vec2 & grad_h, const Vec2 & kappa_e, double lam,
  const RampParams & p = RampParams())
{
  const double kappa = norm(kappa_e);
  const double a = 0.5 * lam * kappa;
  const double cb = c0;
  const double t = norm(grad_h);
  const double r = t / p.tan_phi_lim();
  const double delta = p.delta_max * r * r;
  const double iso = (1.0 + a) * (1.0 + a) * cb * cb;
  const double gx = grad_h.x, gy = grad_h.y;
  const double nx = -gy, ny = gx;
  RandersMetric m;
  m.M.xx = iso + p.rho_f * gx * gx + p.rho_l * nx * nx;
  m.M.xy = p.rho_f * gx * gy + p.rho_l * nx * ny;
  m.M.yy = iso + p.rho_f * gy * gy + p.rho_l * ny * ny;
  const double k = p.eps - delta;
  const double s = 0.5 * lam * cb;
  m.omega.x = k * gx - s * kappa_e.x;
  m.omega.y = k * gy - s * kappa_e.y;
  return m;
}

}  // namespace directional_cost_cpp

#endif  // DIRECTIONAL_COST_CPP__METRIC_HPP_
