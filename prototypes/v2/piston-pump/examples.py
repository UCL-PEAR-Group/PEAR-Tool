"""Rebuild the LaTeX table directly from the comparison cases."""
from pathlib import Path

from sizing import Geometry, Route, size

TABLE = Path(__file__).parent / 'derivation' / 'cases.tex'


def rows():
    for label, mode, rate in [
        ('Cap only', Route.CAP, 70),
        ('Separate minima', Route.SPLIT, 70),
        ('Joined outlets', Route.JOINED, 70),
        ('Joined outlets', Route.JOINED, 35),
    ]:
        case = size(Geometry(60, 8), mode, cycles_min=rate, flow_lpm=5, eta_cap=.90,
                    eta_rod=None if mode == Route.CAP else .90,
                    rod_min_lpm=5 if mode == Route.SPLIT else None)
        rod = '---' if case.rod_lpm is None else f'{case.rod_lpm:.3f}'
        yield (f'{label} & {rate} & {case.stroke_mm:.2f} & {case.cap_lpm:.3f} & '
               f'{rod} & {case.events_per_min_per_line:g}' + r' \\')


def table():
    return '\n'.join(rows()) + '\n'


if __name__ == '__main__':
    TABLE.write_text(table(), encoding='utf-8')
