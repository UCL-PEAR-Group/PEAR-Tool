// Numerical verification fixture only. Open, free-ended cylinder, plane stress.
// Internal SI units, tensile stresses and outward radial displacement positive.
#include <array>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <vector>

namespace {
constexpr double a = 0.040, b = 0.045, E = 3.0e9, nu = 0.35, p = 16000.0;
constexpr double C = E / (1.0 - nu * nu);
constexpr double gauss = 0.57735026918962576451;
constexpr std::array<double, 2> points{-gauss, gauss};
static_assert(0 < a && a < b && E > 0 && nu > -1 && nu < 0.5 && p > 0);

struct Result {
    double bore, exact, err, hoop, exact_hoop, hoop_err, residual;
};

Result solve(int cells) {
    const double h = (b - a) / cells;
    // Symmetric tridiagonal K per unit axial length and per radian.
    std::vector<double> diagonal(cells + 1), upper(cells), u(cells + 1);
    u[0] = p * a;  // Right-hand side at the bore. Outer surface is free.
    for (int e = 0; e < cells; ++e) {
        for (double xi : points) {
            const double right = (1 + xi) / 2, r = a + h * (e + right);
            const std::array<double, 2> dr{-1 / h, 1 / h};
            const std::array<double, 2> hoop{(1 - right) / r, right / r};
            auto k = [&](int i, int j) {
                return C * r * h / 2 * (dr[i] * dr[j] + hoop[i] * hoop[j]
                    + nu * (dr[i] * hoop[j] + hoop[i] * dr[j]));
            };
            diagonal[e] += k(0, 0);
            diagonal[e + 1] += k(1, 1);
            upper[e] += k(0, 1);
        }
    }
    // The hoop strain removes the radial rigid mode. Do not pin the bore.
    for (int i = 0; i <= cells; ++i) {
        if (!(diagonal[i] > 0 && std::isfinite(diagonal[i])))
            throw std::runtime_error("Invalid stiffness pivot");
        if (i == cells) break;
        const double factor = upper[i] / diagonal[i];
        diagonal[i + 1] -= factor * upper[i];
        u[i + 1] -= factor * u[i];
    }
    u[cells] /= diagonal[cells];
    for (int i = cells - 1; i >= 0; --i)
        u[i] = (u[i] - upper[i] * u[i + 1]) / diagonal[i];

    auto hoop_stress = [&](int e, double xi) {
        const double right = (1 + xi) / 2, r = a + h * (e + right);
        const double radial_strain = (u[e + 1] - u[e]) / h;
        const double hoop_strain = ((1 - right) * u[e] + right * u[e + 1]) / r;
        return C * (hoop_strain + nu * radial_strain);
    };
    double resultant = 0;
    for (int e = 0; e < cells; ++e)
        for (double xi : points) resultant += h / 2 * hoop_stress(e, xi);

    // Independent Lame reference. Stress is evaluated at the same radius.
    const double A = p * a * a / (b * b - a * a), mid = a + h / 2;
    const double exact = A / E * ((1 - nu) * a + (1 + nu) * b * b / a);
    const double exact_hoop = A * (1 + b * b / (mid * mid));
    const double hoop = hoop_stress(0, 0);
    return {u[0], exact, std::abs(u[0] / exact - 1), hoop, exact_hoop,
            std::abs(hoop / exact_hoop - 1), std::abs(resultant / (p * a) - 1)};
}
} // namespace

int main() try {
    std::cout << "cells,bore_motion_m,exact_m,relative_error,hoop_mid_Pa,"
                 "exact_hoop_mid_Pa,hoop_error,force_residual\n"
              << std::setprecision(std::numeric_limits<double>::max_digits10);
    double previous = 1, previous_hoop = 1;
    for (int n : {4, 8, 16, 32, 64}) {
        const auto x = solve(n);
        std::cout << n;
        for (double value : {x.bore, x.exact, x.err, x.hoop, x.exact_hoop,
                             x.hoop_err, x.residual}) {
            if (!std::isfinite(value)) throw std::runtime_error("Non-finite result");
            std::cout << ',' << value;
        }
        std::cout << '\n';
        if (x.err >= previous || x.hoop_err >= previous_hoop)
            throw std::runtime_error("Refinement failed to reduce relative error");
        if (x.residual > 1e-8)
            throw std::runtime_error("Hoop resultant violates radial equilibrium");
        previous = x.err;
        previous_hoop = x.hoop_err;
    }
    if (previous > 1e-5 || previous_hoop > 1e-5)
        throw std::runtime_error("Fine mesh does not meet verification tolerances");
    return EXIT_SUCCESS;
} catch (const std::exception& error) {
    std::cerr << "Elastic verification failed: " << error.what() << '\n';
    return EXIT_FAILURE;
}
