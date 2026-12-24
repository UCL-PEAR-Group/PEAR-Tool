// PEAR V2. Prescribed motion and geometric displacement over one mechanical cycle.
// pump.pdf §§1, 2.1–2.4, 2.14, 2.16 and Studies 28–29. No pressure or loss model.
// Positive z points from the inner rod plate (0) towards the inner cap plate (L).
#include <algorithm>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numbers>
#include <stdexcept>
#include <string_view>

namespace {
using std::numbers::pi;
constexpr double lead = 0.012; // TR12×12, m per revolution
using Index = std::int64_t;

void require(bool ok, const char* why) {
    if (!ok) throw std::invalid_argument(why);
}

template<class T>
T number(std::string_view input) {
    T value{};
    const auto end = input.data() + input.size();
    const auto [ptr, ec] = std::from_chars(input.data(), end, value);
    require(ec == std::errc{} && ptr == end && std::isfinite(value),
            "Expected a finite numeric argument, with integer N.");
    return value;
}

struct Case {
    bool screw, parallel, wet_rod;
    double cap_area, rod_area, stroke, length, beat, ramp;
    Index intervals, advance;
};

Case read_case(int argc, char** argv) {
    require(argc == 12, "Usage: motion drive mode bore_m rod_m stroke_m length_m Q_L_min H_bpm s b N");
    const std::string_view drive = argv[1], mode = argv[2];
    require(drive == "screw" || drive == "disc", "Drive must be screw or disc.");
    require(mode == "I" || mode == "II" || mode == "III", "Mode must be I, II or III.");
    const bool screw = drive == "screw", parallel = mode == "II";
    const double bore = number<double>(argv[3]), rod = number<double>(argv[4]);
    const double stroke = number<double>(argv[5]), length = number<double>(argv[6]);
    const double flow = number<double>(argv[7]), rate = number<double>(argv[8]);
    const double s = number<double>(argv[9]), b = number<double>(argv[10]);
    const Index n = number<int>(argv[11]);
    require(bore > rod && rod > 0 && length > stroke && stroke > 0,
            "Require 0 < rod < bore and 0 < stroke < inside length.");
    require(flow > 0 && rate > 0 && std::isfinite(60.0 / rate), "Invalid flow or beat rate.");
    require(s == 0.4 || s == 0.5 || s == 0.6, "Use movement fraction 0.4, 0.5 or 0.6.");
    require(n > 0 && n % 10 == 0, "N must be a positive multiple of 10.");
    require(screw ? b == 0 : (b >= 0 && b <= 0.5), "Use b=0 for screw, 0 to 0.5 for disc.");
    require(screw || b > 0 || (!parallel && s == 0.5),
            "Uniform disc rotation requires equal moves and no dwell.");
    const double ac = pi * bore * bore / 4;
    const double ar = pi * (bore - rod) * (bore + rod) / 4;
    // F2.10–16. II averages two beats. III presumes adequate make-up liquid.
    const double required = (flow / rate) * 1e-3 / (parallel ? (ac + ar) / 2 : ac);
    require(std::isfinite(required) && required > 0 && std::abs(stroke / required - 1) <= 1e-8,
            "Stroke disagrees with the unit-delivery demand at this bore, flow, rate and mode.");
    return {screw, parallel, mode != "I", ac, ar, stroke, length, 60 / rate, b,
            n, (n / 10) * std::lround(10 * s)};
}

struct Motion {
    double z, v, a, omega, alpha; // position in m from commanded BDC, output shaft in rad
};

Motion screw_move(double S, double T, double u, bool back) {
    const double x = std::min(u, 1 - u);
    const double f = x * x * x * (10 + x * (6 * x - 15));
    const double z = S * ((back ? u < 0.5 : u > 0.5) ? 1 - f : f);
    const double y = u * (1 - u), signed_S = back ? -S : S;
    const double v = 30 * signed_S * y * y / T;
    const double a = 60 * signed_S * y * (1 - 2 * u) / (T * T);
    return {z, v, a, 2 * pi * v / lead, 2 * pi * a / lead};
}

Motion disc_move(double S, double T, double u, bool back, double b) {
    // Half-turn with symmetric raised-cosine speed ramps. b=0 is uniform rotation.
    const double x = std::min(u, 1 - u), W = pi / (1 - b);
    double theta = W * (x - b / 2), omega = W / T, alpha = 0;
    if (x < b) {
        const double t = pi * x / b;
        theta = W * (x - b * std::sin(t) / pi) / 2;
        omega *= (1 - std::cos(t)) / 2;
        alpha = W * pi * std::sin(t) / (2 * b * T * T);
    }
    if (u > 0.5) {
        theta = pi - theta;
        alpha = -alpha;
    }
    const double r = S / 2, sign = back ? -1 : 1;
    const double sn = x == 0 ? 0 : sign * std::sin(theta);
    const double cs = sign * std::cos(theta);
    return {r * (1 - cs), r * sn * omega, r * (cs * omega * omega + sn * alpha), omega, alpha};
}

Motion sample(const Case& c, Index k) {
    // Integer boundaries avoid floating-point ambiguity at reversal and dwell.
    const Index start_back = c.parallel ? c.intervals : c.advance;
    const bool back = k >= start_back;
    const Index local = back ? k - start_back : k;
    const Index duration = back && !c.parallel ? c.intervals - c.advance : c.advance;
    if (local > duration) return {back ? 0.0 : c.stroke, 0, 0, 0, 0};
    const double T = c.beat * duration / c.intervals;
    const double u = static_cast<double>(local) / duration;
    return c.screw ? screw_move(c.stroke, T, u, back) : disc_move(c.stroke, T, u, back, c.ramp);
}

void write_cycle(const Case& c) {
    const double bdc = (c.length - c.stroke) / 2;
    const Index count = (c.parallel ? 2 : 1) * c.intervals;
    std::cout << std::setprecision(std::numeric_limits<double>::max_digits10)
              << "time_s,z_m,v_m_s,a_m_s2,omega_rad_s,alpha_rad_s2,Qcap_m3_s,Qrod_m3_s,Qout_m3_s\n";
    for (Index k = 0; k <= count; ++k) {
        const auto m = sample(c, k);
        // Positive flows leave each wet chamber. Mode III rod flow is internal.
        const double qc = c.cap_area * m.v;
        const double qr = c.wet_rod ? -c.rod_area * m.v : 0;
        const double out = std::max(0.0, qc) + (c.parallel ? std::max(0.0, qr) : 0);
        const double row[] = {c.beat * k / c.intervals, bdc + m.z, m.v, m.a, m.omega, m.alpha, qc, qr, out};
        const char* sep = "";
        for (const auto value : row) {
            require(std::isfinite(value), "Non-finite motion or flow. Check the input scale.");
            std::cout << sep << value;
            sep = ",";
        }
        std::cout << '\n';
    }
    std::cout.flush();
    require(std::cout.good(), "Failed to write the cycle.");
}
} // namespace

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    try {
        write_cycle(read_case(argc, argv));
    } catch (const std::exception& e) {
        std::cerr << "motion: " << e.what() << '\n';
        return 1;
    }
}
