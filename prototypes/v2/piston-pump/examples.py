"""Symbolic transfer identities and generated LaTeX table, without geometry defaults."""
from pathlib import Path

from sympy import Function, Symbol, diff, factor, pi, simplify, sqrt, symbols

TABLE = Path(__file__).parent / 'derivation' / 'cases.tex'
D, d, S, t = symbols("D d S t", positive=True)
x = Function("x")(t)
g_c, g_r = symbols("g_c g_r", nonnegative=True)
U_c, U_r = symbols("U_c U_r", nonnegative=True)
epsilon = Symbol("epsilon", positive=True)

# Use coherent units: all lengths in the same unit and volumes in its cube.
# The document converts mm³ to mL for the dimensional implementation.
A_c = pi * D**2 / 4
A_r = pi * (D**2 - d**2) / 4
L_c = g_c + S - x
L_r = g_r + x
V_c = U_c + A_c * L_c
V_r = U_r + A_r * L_r
cap_sweep = simplify(V_c.subs(x, 0) - V_c.subs(x, S))
rod_sweep = simplify(V_r.subs(x, S) - V_r.subs(x, 0))
rod_first = simplify(rod_sweep - cap_sweep)
cap_first = -rod_first
deficit = simplify(-rod_first / cap_sweep)
surplus = simplify(cap_first / rod_sweep)
rod_max = D * sqrt(epsilon)
rate_of_total_volume = factor(diff(V_c + V_r, t))


def table():
    """Give supply, demand and signed residual relative to cap swept volume."""
    from sympy import latex
    rows = []
    for label, supply, demand in [
        ("Cap to rod", cap_sweep, rod_sweep),
        ("Rod to cap", rod_sweep, cap_sweep),
    ]:
        cells = [label]
        for term in [supply, demand, supply - demand]:
            value = simplify(term / cap_sweep)
            cells.append("$" + latex(value) + "$")
        rows.append(" & ".join(cells) + r" \\[4pt]")
    return "\n".join(rows) + "\n"


if __name__ == '__main__':
    TABLE.write_text(table(), encoding='utf-8')
