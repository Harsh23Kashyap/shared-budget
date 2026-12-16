// Frozen simulation collector. No model-based evaluation or policy safety
// oracle.
#include <algorithm>
#include <array>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
using Vec = std::array<double, 4>;
using Policy = std::array<double, 8>;
using Noise = std::vector<Vec>;
constexpr int neighbor[4][2] = {{1, 2}, {0, 3}, {0, 3}, {1, 2}};
Vec mix(const Vec &x) {
  Vec y{};
  for (int i = 0; i < 4; i++)
    y[i] = .5 * x[i] + .25 * (x[neighbor[i][0]] + x[neighbor[i][1]]);
  return y;
}
Policy direction(const Policy &v, int horizon) {
  Vec q{};
  for (int i = 0; i < 4; i++)
    q[i] = v[2 * i] * v[2 * i] + v[2 * i + 1] * v[2 * i + 1];
  for (int t = 0; t < horizon; t++)
    q = mix(q);
  Policy d{};
  for (int i = 0; i < 4; i++) {
    if (!(q[i] > 0) || !std::isfinite(q[i]))
      throw std::runtime_error("Invalid perturbation normalization");
    for (int j = 0; j < 2; j++)
      d[2 * i + j] = v[2 * i + j] / std::sqrt(4 * q[i]);
  }
  return d;
}
struct Rollout {
  Vec mu{};
  Vec last{};
  double peak = 0, peak_u = 0;
  int used = 0;
  bool failed = false;
};
Rollout rollout(const Policy &k, const Noise &noise) {
  Rollout out;
  Vec x{};
  for (size_t t = 0; t < noise.size(); t++) {
    Vec next{};
    for (int i = 0; i < 4; i++)
      next[i] = .1 * x[i] + .3 * (x[neighbor[i][0]] + x[neighbor[i][1]]) + 9.3 +
                .3 * (k[2 * i] * x[i] + k[2 * i + 1]) +
                std::sqrt(.009375) * noise[t][i];
    x = next;
    out.used++;
    out.last = x;
    for (double v : x) {
      out.peak = std::max(out.peak, std::abs(v));
      if (!std::isfinite(v) || std::abs(v) > 1e6)
        out.failed = true;
    }
    if (out.failed)
      return out;
    Vec costs{}, average = mix(out.mu);
    for (int i = 0; i < 4; i++) {
      double u = k[2 * i] * x[i] + k[2 * i + 1];
      out.peak_u = std::max(out.peak_u, std::abs(u));
      costs[i] = (x[i] - 22) * (x[i] - 22) + .01 * u * u;
      if (!std::isfinite(costs[i]))
        out.failed = true;
      out.mu[i] = (double(t) / (t + 1)) * average[i] + costs[i] / (t + 1);
    }
    if (out.failed)
      return out;
  }
  return out;
}
struct Update {
  Policy before{}, d{}, gradient{}, after{};
  Vec previous{}, plus{}, minus{}, failure_state{};
  int used = 0;
  double peak = 0, peak_u = 0;
  bool failed = false;
};
Update update(const Policy &k, const Vec &previous, const Policy &v,
              int horizon, int method, const Noise &plus, const Noise &minus) {
  Update u;
  u.before = k;
  u.after = k;
  u.previous = previous;
  u.d = direction(v, horizon);
  Policy kp = k, km = k;
  for (int j = 0; j < 8; j++) {
    kp[j] += .5 * u.d[j];
    km[j] -= .5 * u.d[j];
  }
  auto rp = rollout(kp, plus);
  u.used = rp.used;
  u.plus = rp.mu;
  u.peak = rp.peak;
  u.peak_u = rp.peak_u;
  u.failed = rp.failed;
  u.failure_state = rp.last;
  if (u.failed)
    return u;
  if (method == 2 || method == 3) {
    auto rm = rollout(km, method == 2 ? plus : minus);
    u.used += rm.used;
    u.minus = rm.mu;
    u.peak = std::max(u.peak, rm.peak);
    u.peak_u = std::max(u.peak_u, rm.peak_u);
    u.failed = rm.failed;
    u.failure_state = rm.last;
    if (u.failed)
      return u;
  }
  double central = 0;
  for (double x : u.plus)
    central += x / 4;
  for (int i = 0; i < 4; i++) {
    double value = std::min(u.plus[i], 1e6);
    if (method == 1)
      value -= previous[i];
    if (method == 2 || method == 3)
      value = (value - std::min(u.minus[i], 1e6)) / 2;
    if (method == 4)
      value = std::min(central, 1e6);
    for (int j = 0; j < 2; j++) {
      int p = 2 * i + j;
      u.gradient[p] = 16 * value * u.d[p];
      u.after[p] -= 1e-4 * u.gradient[p];
      if (!std::isfinite(u.after[p]))
        u.failed = true;
    }
  }
  return u;
}
template <size_t N>
void array(std::ostream &f, const std::array<double, N> &v) {
  f << '[';
  for (size_t i = 0; i < N; i++) {
    if (i)
      f << ',';
    if (!std::isfinite(v[i]))
      throw std::runtime_error("Nonfinite JSON value");
    f << v[i];
  }
  f << ']';
}
void write_update(std::ostream &out, const Update &u, int transitions,
                  int iteration) {
  out << "{\"transitions\":" << transitions << ",\"iteration\":" << iteration
      << ",\"before\":";
  array(out, u.before);
  out << ",\"direction\":";
  array(out, u.d);
  out << ",\"gradient\":";
  array(out, u.gradient);
  out << ",\"after\":";
  array(out, u.after);
  out << ",\"previous\":";
  array(out, u.previous);
  out << ",\"mu_plus\":";
  array(out, u.plus);
  out << ",\"mu_minus\":";
  array(out, u.minus);
  out << ",\"update_transitions\":" << u.used << ",\"peak_state\":" << u.peak
      << ",\"peak_control\":" << u.peak_u
      << ",\"failed\":" << (u.failed ? "true" : "false")
      << ",\"last_rollout_state\":";
  array(out, u.failure_state);
  out << '}';
}
void noise_array(std::ostream &out, const Noise &values) {
  out << '[';
  for (size_t i = 0; i < values.size(); i++) {
    if (i)
      out << ',';
    array(out, values[i]);
  }
  out << ']';
}
std::mt19937_64 generator(unsigned seed, unsigned tag) {
  std::seed_seq s{seed, tag};
  return std::mt19937_64(s);
}
Noise noise(int horizon, std::mt19937_64 &engine,
            std::normal_distribution<double> &normal) {
  Noise a(horizon);
  for (auto &row : a)
    for (auto &v : row)
      v = normal(engine);
  return a;
}
int main(int argc, char **argv) {
  try {
    if (argc < 2)
      return 2;
    std::string mode = argv[1];
    if (mode == "--fixture") {
      if (argc != 4)
        return 2;
      if (std::filesystem::exists(argv[3]))
        throw std::runtime_error("Refusing fixture overwrite");
      std::ifstream in(argv[2]);
      int method, h;
      Policy k{}, v{};
      Vec previous{};
      in >> method >> h;
      for (auto &x : k)
        in >> x;
      for (auto &x : previous)
        in >> x;
      for (auto &x : v)
        in >> x;
      Noise plus(h), minus(h);
      for (auto &row : plus)
        for (auto &x : row)
          in >> x;
      for (auto &row : minus)
        for (auto &x : row)
          in >> x;
      if (!in)
        throw std::runtime_error("Invalid fixture input");
      auto u = update(k, previous, v, h, method, plus, minus);
      std::ofstream out(argv[3]);
      out << std::setprecision(17);
      write_update(out, u, u.used, 1);
      out << '\n';
      return 0;
    }
    if (mode != "--run" || argc != 6)
      return 2;
    unsigned seed = std::stoul(argv[2]);
    int h = std::stoi(argv[3]), method = std::stoi(argv[4]);
    if (std::filesystem::exists(argv[5]))
      throw std::runtime_error("Refusing scientific output overwrite");
    if ((h != 25 && h != 50 && h != 100 && h != 300) || method < 0 ||
        method > 4)
      throw std::runtime_error("Unregistered arm");
    auto de = generator(seed, 11), pe = generator(seed, 23),
         me = generator(seed, 37);
    std::normal_distribution<double> dn(0, 1), pn(0, 1), mn(0, 1);
    Policy k{};
    Vec previous{};
    int queries = (method == 2 || method == 3) ? 2 : 1;
    int iterations = 150000 / (h * queries), used = 0, next = 15000;
    double peak = 0, peak_u = 0;
    bool failed = false;
    Noise first_plus, first_minus;
    Policy first_gaussian{};
    std::ofstream out(argv[5]);
    out << std::setprecision(17) << "{\"seed\":" << seed << ",\"horizon\":" << h
        << ",\"method\":" << method << ",\"checkpoints\":[";
    Update initial;
    write_update(out, initial, 0, 0);
    for (int s = 1; s <= iterations; s++) {
      Policy v{};
      for (auto &x : v)
        x = dn(de);
      Noise p = noise(h, pe, pn), m;
      if (method == 3)
        m = noise(h, me, mn);
      if (s == 1) {
        first_plus = p;
        first_minus = m;
        first_gaussian = v;
      }
      auto u = update(k, previous, v, h, method, p, m);
      used += u.used;
      peak = std::max(peak, u.peak);
      peak_u = std::max(peak_u, u.peak_u);
      failed = u.failed;
      if (!failed) {
        k = u.after;
        for (int i = 0; i < 4; i++)
          previous[i] = std::min(u.plus[i], 1e6);
      }
      if (s == 1 || used >= next || failed || s == iterations) {
        out << ',';
        write_update(out, u, used, s);
        out.flush();
        while (next <= used)
          next += 15000;
      }
      if (failed)
        break;
    }
    out << "],\"first_direction_gaussian\":";
    array(out, first_gaussian);
    out << ",\"first_noise_plus\":";
    noise_array(out, first_plus);
    out << ",\"first_noise_minus\":";
    noise_array(out, first_minus);
    out << ",\"realized_transitions\":" << used
        << ",\"maximum_transitions\":150000,\"numerical_failure\":"
        << (failed ? "true" : "false") << ",\"peak_training_state\":" << peak
        << ",\"peak_training_control\":" << peak_u << ",\"final_policy\":";
    array(out, k);
    out << "}\n";
    return 0;
  } catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
  }
}
