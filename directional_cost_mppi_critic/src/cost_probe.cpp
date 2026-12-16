// Criticos-sonda: nao somam nada; registram o que os criticos entre duas sondas somaram.
//
// Uso so para medir (I7.1): na lista critics, CostProbe0 primeiro e uma sonda depois de cada
// critico (o MPPI do Humble exige um nome de classe por critico, por isso CostProbe0..9).
// Cada sonda N >= 1 grava uma linha por ciclo em <file> (CSV): o incremento de data.costs
// desde a sonda anterior (o custo do critico entre elas) resumido sobre as trajetorias
// (media, desvio, minimo, p05, p50, p95, maximo) e o tempo desde a sonda anterior, com o
// instante (relogio ROS do no, tempo de simulacao) e a pose do robo no ciclo (data.state.pose,
// no frame do costmap local: odom, que no Gazebo deste trabalho e a pose do mundo).
// Parametros (namespace da sonda): label (nome do critico medido), file (CSV; basta em uma).
#include <algorithm>
#include <chrono>
#include <cmath>
#include <fstream>
#include <mutex>
#include <string>
#include <vector>

#include "directional_cost_mppi_critic/xtensor_abi.hpp"
#include "nav2_mppi_controller/critic_function.hpp"

namespace directional_cost_mppi_critic
{

namespace
{
struct ProbeState
{
  std::mutex mutex;
  std::ofstream out;
  std::vector<float> snapshot;
  std::chrono::steady_clock::time_point last;
  long cycle{-1};
  double t{0.0};
  double x{0.0};
  double y{0.0};
};
ProbeState & state()
{
  static ProbeState s;
  return s;
}
}  // namespace

template<int N>
class CostProbe : public mppi::critics::CriticFunction
{
public:
  void initialize() override
  {
    auto getParam = parameters_handler_->getParamGetter(name_);
    getParam(label_, "label", std::string(""));
    std::string file;
    getParam(file, "file", std::string(""));
    auto & s = state();
    std::lock_guard<std::mutex> lock(s.mutex);
    if (!file.empty() && !s.out.is_open()) {
      s.out.open(file);
      s.out.precision(10);
      s.out << "ciclo,t,x,y,sonda,critico,n,dt_ms,media,desvio,min,p05,p50,p95,max\n";
      RCLCPP_INFO(logger_, "CostProbe: gravando em %s", file.c_str());
    }
  }

  void score(mppi::CriticData & data) override
  {
    if (!enabled_) {
      return;
    }
    const auto now = std::chrono::steady_clock::now();
    auto & s = state();
    std::lock_guard<std::mutex> lock(s.mutex);
    const auto & c = data.costs;
    const std::size_t n = c.shape(0);
    if (N == 0) {
      ++s.cycle;
      s.t = parent_.lock()->get_clock()->now().seconds();
      s.x = data.state.pose.pose.position.x;
      s.y = data.state.pose.pose.position.y;
      if (s.out.is_open()) {
        s.out.flush();
      }
    } else if (s.out.is_open() && s.snapshot.size() == n) {
      std::vector<double> d(n);
      double sum = 0.0;
      for (std::size_t b = 0; b < n; ++b) {
        d[b] = static_cast<double>(c(b)) - static_cast<double>(s.snapshot[b]);
        sum += d[b];
      }
      const double mean = sum / static_cast<double>(n);
      double var = 0.0;
      for (double v : d) {
        var += (v - mean) * (v - mean);
      }
      std::sort(d.begin(), d.end());
      auto q = [&d](double f) {return d[static_cast<std::size_t>(f * static_cast<double>(d.size() - 1))];};
      const double dt = std::chrono::duration<double, std::milli>(now - s.last).count();
      s.out << s.cycle << ',' << s.t << ',' << s.x << ',' << s.y << ',' << N << ',' << label_ << ',' << n << ',' << dt << ',' << mean << ',' <<
        std::sqrt(var / static_cast<double>(n)) << ',' << d.front() << ',' << q(0.05) << ',' <<
        q(0.5) << ',' << q(0.95) << ',' << d.back() << '\n';
    }
    s.snapshot.assign(c.begin(), c.end());
    s.last = std::chrono::steady_clock::now();   // o tempo da propria sonda nao entra
  }

protected:
  std::string label_;
};

class CostProbe0 : public CostProbe<0> {};
class CostProbe1 : public CostProbe<1> {};
class CostProbe2 : public CostProbe<2> {};
class CostProbe3 : public CostProbe<3> {};
class CostProbe4 : public CostProbe<4> {};
class CostProbe5 : public CostProbe<5> {};
class CostProbe6 : public CostProbe<6> {};
class CostProbe7 : public CostProbe<7> {};
class CostProbe8 : public CostProbe<8> {};
class CostProbe9 : public CostProbe<9> {};

}  // namespace directional_cost_mppi_critic

#include "pluginlib/class_list_macros.hpp"
PLUGINLIB_EXPORT_CLASS(directional_cost_mppi_critic::CostProbe0, mppi::critics::CriticFunction)
PLUGINLIB_EXPORT_CLASS(directional_cost_mppi_critic::CostProbe1, mppi::critics::CriticFunction)
PLUGINLIB_EXPORT_CLASS(directional_cost_mppi_critic::CostProbe2, mppi::critics::CriticFunction)
PLUGINLIB_EXPORT_CLASS(directional_cost_mppi_critic::CostProbe3, mppi::critics::CriticFunction)
PLUGINLIB_EXPORT_CLASS(directional_cost_mppi_critic::CostProbe4, mppi::critics::CriticFunction)
PLUGINLIB_EXPORT_CLASS(directional_cost_mppi_critic::CostProbe5, mppi::critics::CriticFunction)
PLUGINLIB_EXPORT_CLASS(directional_cost_mppi_critic::CostProbe6, mppi::critics::CriticFunction)
PLUGINLIB_EXPORT_CLASS(directional_cost_mppi_critic::CostProbe7, mppi::critics::CriticFunction)
PLUGINLIB_EXPORT_CLASS(directional_cost_mppi_critic::CostProbe8, mppi::critics::CriticFunction)
PLUGINLIB_EXPORT_CLASS(directional_cost_mppi_critic::CostProbe9, mppi::critics::CriticFunction)
