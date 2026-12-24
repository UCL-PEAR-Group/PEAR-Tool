// PEAR. Synthetic 1D radial finite-volume verification for a straight pipe.
// SI units. No geometry, fluid properties or limits are inferred for the pump.
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numbers>
#include <stdexcept>
#include <vector>

namespace {
constexpr double radius = 0.005;      // m
constexpr double length = 0.2;        // m
constexpr double viscosity = 0.004;   // Pa s
constexpr double drop = 10.0;         // Pa, upstream minus downstream
constexpr double gradient = drop / length;
constexpr double pi = std::numbers::pi;

struct Result {
    int cells;
    double flow, exact_flow, flow_error;
    double centre_cell, exact_cell, velocity_error, force_residual;
};

Result solve(int n) {
    const double h = radius / n;
    std::vector<double> diagonal(n), rhs(n);
    // Integrate -(r u')' = r G / mu over each annulus. The inner face at
    // r = 0 has zero area. At the wall the distance to zero velocity is h/2.
    // The off-diagonals are -i and -(i+1) at internal faces.
    for (int i = 0; i < n; ++i) {
        const double west = i;
        const double east = (i + 1) * (i + 1 == n ? 2.0 : 1.0);
        diagonal[i] = west + east;
        rhs[i] = (i + 0.5) * h * h * gradient / viscosity;
    }
    // Thomas elimination, then back substitution for the axial velocity.
    for (int i = 1; i < n; ++i) {
        const double factor = i / diagonal[i - 1];
        diagonal[i] -= factor * i;
        rhs[i] += factor * rhs[i - 1];
    }
    std::vector<double> u(n);
    u.back() = rhs.back() / diagonal.back();
    for (int i = n - 2; i >= 0; --i)
        u[i] = (rhs[i] + (i + 1) * u[i + 1]) / diagonal[i];

    double q = 0.0;
    for (int i = 0; i < n; ++i) {
        if (!std::isfinite(u[i]) || u[i] <= 0 || (i && u[i] >= u[i - 1]))
            throw std::runtime_error("Invalid radial velocity profile");
        q += u[i] * pi * (2 * i + 1) * h * h;
    }
    const double thrust = drop * pi * radius * radius;
    const double shear = viscosity * u.back() / (0.5 * h);
    const double drag = 2 * pi * radius * length * shear;
    const double q_ref = pi * std::pow(radius, 4) * gradient / (8 * viscosity);
    const double u_ref = gradient * (radius * radius - h * h / 4) / (4 * viscosity);
    return {n, q, q_ref, std::abs(q - q_ref) / q_ref,
            u.front(), u_ref, std::abs(u.front() - u_ref) / u_ref,
            std::abs(thrust - drag) / thrust};
}

void verify(const Result& r, const Result* coarse) {
    for (double value : {r.flow, r.exact_flow, r.flow_error, r.centre_cell,
                         r.exact_cell, r.velocity_error, r.force_residual})
        if (!std::isfinite(value)) throw std::runtime_error("Non-finite result");
    const double h2 = 1.0 / (r.cells * r.cells);
    if (r.force_residual > 1e-11 || r.flow_error > 1.01 * h2 ||
        r.velocity_error > 0.26 * h2)
        throw std::runtime_error("Pipe accuracy or force balance check failed");
    if (coarse && (r.flow_error > 0.26 * coarse->flow_error ||
                   r.velocity_error > 0.26 * coarse->velocity_error))
        throw std::runtime_error("Expected second-order convergence");
}
} // namespace

int main(int argc, char**) {
    if (argc != 1) {
        std::cerr << "Usage: pipe\n";
        return 2;
    }
    try {
        std::array<Result, 5> rows{};
        int n = 4;
        const Result* previous = nullptr;
        for (auto& row : rows) {
            row = solve(n);
            verify(row, previous);
            previous = &row;
            n *= 2;
        }
        std::cout << "cells,flow_m3_s,exact_m3_s,relative_error,centre_cell_m_s,"
                     "exact_cell_m_s,velocity_error,force_residual\n"
                  << std::setprecision(std::numeric_limits<double>::max_digits10);
        for (const auto& r : rows)
            std::cout << r.cells << ',' << r.flow << ',' << r.exact_flow << ','
                      << r.flow_error << ',' << r.centre_cell << ',' << r.exact_cell
                      << ',' << r.velocity_error << ',' << r.force_residual << '\n';
        return std::cout.flush() ? 0 : 1;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
