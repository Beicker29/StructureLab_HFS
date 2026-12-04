"""Appendix 6 of AISC 360-22: required strength and stiffness of the stability bracing of one member (docs/appendix-6.md).

The bracing is not part of the member: these values are for designing the braces and never change the status (user's
decisions of 2026-12-04, DA6-1 to DA6-7).

- Braces exist in a direction when its ultimate unbraced length is shorter than quantities.fabricated_length (DA6-1): lateral
  braces in direction 2 every Lx_3, in direction 3 every Ly_2, torsional braces every Lz_1, counted from station 0.
- Each brace takes Pr and Mr of the ETABS stations of its adjacent unbraced lengths (point bracing) or of its panel (panel
  bracing), combination by combination, in the ultimate and overstrength cases (DA6-3). Compression only: 6.2; flexure Mx_3
  only: 6.3; both: 6.4, the sum, with the actual Lbr (DA6-2).
- Point bracing of a column or a beam uses Lbr no shorter than the largest length that develops Pr or Mr (6.2.2, 6.3.1b,
  A-6-9), found with Chapters E and F (Cb = 1 in F) (DA6-4).
- Every type that applies is reported: panel and point lateral bracing, and point torsional bracing of I-shaped beams (DA6-5).
- Beams braced by AISC 341-22 D1.2 take Mr = Ry·Fy·Z (D1-1) with Cd = 1 and Cb = 1, and the braces adjacent to plastic
  hinges D1.2c (D1-4, D1-5).
"""
import math
from collections.abc import Callable

from ..codes.aisc_341_22 import members as seismic_eq
from ..codes.aisc_360_22 import appendix_6 as eq
from ..errors import SteelDesignError
from ..models import FlexureBasis, Lengths, SteelCase
from ..sections.models import Section
from .compression import compression_strength
from .flexure import flexure_strength, segment_cb
from .seismic import BRACED_SHAPES, beam_bracing_designation, hinge_bracing_clause

CONDITIONS = ("ultimate", "overstrength")
I_SHAPES = {"W", "I_BUILT_UP"}
TOL = 1e-6
DIRECTIONS = (
    ("lateral_2", "Arriostramiento lateral en la dirección 2 (pandeo respecto de x, eje 3)", "Lx_3"),
    ("lateral_3", "Arriostramiento lateral en la dirección 3 (pandeo respecto de y, eje 2, y pandeo lateral-torsional)", "Ly_2"),
    ("torsional", "Arriostramiento torsional (giro respecto del eje 1)", "Lz_1"),
)


def _absent(status: str, reason: str) -> dict:
    return {"status": status, "reason": reason}


# --- diagrams ----------------------------------------------------------------------------------------------------

def _diagrams(cases: list[tuple]) -> dict[str, list[tuple]]:
    """(x mm, compression kN, |M3| kN·m, M3 kN·m, tag) of each combination, sorted along the element."""
    out: dict[str, list[tuple]] = {}
    for tag, case in cases:
        point = (case.station.x * 1000.0, max(-case.P, 0.0), abs(case.Mx_3), case.Mx_3, tag)
        out.setdefault(case.station.combination, []).append(point)
    return {k: sorted(v) for k, v in out.items()}


def _at(points: list[tuple], x: float, index: int) -> float:
    """Value index of the diagram at x, interpolated between stations, constant beyond the first and last stations."""
    if x <= points[0][0]:
        return points[0][index]
    if x >= points[-1][0]:
        return points[-1][index]
    for (x0, *a), (x1, *b) in zip(points, points[1:]):
        if x0 <= x <= x1:
            v0, v1 = a[index - 1], b[index - 1]
            return v0 if x1 == x0 else v0 + (v1 - v0) * (x - x0) / (x1 - x0)
    return points[-1][index]


def _largest(points: list[tuple], start: float, end: float, index: int) -> float:
    """Largest value index within [start, end]: the stations inside and the interpolated ends."""
    inside = [p[index] for p in points if start - TOL <= p[0] <= end + TOL]
    return max(inside + [_at(points, start, index), _at(points, end, index)])


def _inflections(points: list[tuple]) -> list[float]:
    """Where M3 changes sign (double curvature), interpolated between stations."""
    found = []
    for (x0, *_, m0, _t0), (x1, *_, m1, _t1) in zip(points, points[1:]):
        if m0 * m1 < 0:
            found.append(x0 + (x1 - x0) * m0 / (m0 - m1))
    return found


def _cd(points: list[tuple], braces: list[float], x: float) -> float:
    """Cd = 2.0 for the brace closest to an inflection point of a beam in double curvature (6.3.1); 1.0 otherwise."""
    for inflection in _inflections(points):
        if min(braces, key=lambda b: abs(b - inflection)) == x:
            return 2.0
    return 1.0


# --- longest unbraced length that develops Pr or Mr (6.2.2, 6.3.1b, A-6-9) ----------------------------------------

def _longest(strength: Callable[[float], float | None], demand: float, start: float, stop: float) -> float:
    """The largest length whose available strength still reaches the demand; start when not even start does."""
    first = strength(start)
    if first is None or first < demand:
        return start
    low, high = start, start
    while high < stop:
        high = min(2 * high, stop)
        value = strength(high)
        if value is None or value < demand:
            break
        low = high
    else:
        return stop
    for _ in range(40):
        middle = 0.5 * (low + high)
        value = strength(middle)
        low, high = (middle, high) if value is not None and value >= demand else (low, middle)
    return low


def _axial_strength(case: SteelCase, section: Section, catalog, axis: str) -> Callable[[float], float | None]:
    lengths = case.lengths
    assert lengths is not None

    def at(length: float) -> float | None:
        changed = lengths.model_copy(update={axis: length})
        try:
            return compression_strength(case.model_copy(update={"P": -1.0, "lengths": changed}), section, catalog)["available_kN"]
        except (SteelDesignError, KeyError):
            return None
    return at


def _flexural_strength(case: SteelCase, section: Section, catalog) -> Callable[[float], float | None]:
    basis = (case.flexure or FlexureBasis()).model_copy(update={"Cb": 1.0, "Cb_F1_1": None})
    lengths = case.lengths
    assert lengths is not None

    def at(length: float) -> float | None:
        changed = Lengths(Lx_3=lengths.Lx_3, Ly_2=length, Lz_1=length)
        try:
            update = {"Mx_3": 1.0, "P": 0.0, "lengths": changed, "flexure": basis}
            return flexure_strength(case.model_copy(update=update), section, "x_3", catalog)["available_kNm"]
        except (SteelDesignError, KeyError):
            return None
    return at


# --- one direction ----------------------------------------------------------------------------------------------

def _braces(length: float, lbr: float) -> list[float]:
    count = math.ceil(length / lbr - TOL) - 1
    return [k * lbr for k in range(1, count + 1)]


def _windows(braces: list[float], lbr: float, length: float, kind: str) -> list[tuple[float, float, float]]:
    """(brace, start, end): the panels between braced points (panel) or the two lengths next to each brace (point)."""
    if kind == "panel":
        points = [0.0, *braces, length]
        return [(end, start, end) for start, end in zip(points, points[1:])]
    return [(x, max(x - lbr, 0.0), min(x + lbr, length)) for x in braces]


def _better(found: dict | None, candidate: dict, key: str) -> dict:
    return candidate if found is None or candidate[key] > found[key] else found


def _lateral(ctx: dict, direction: str, lbr: float, kind: str) -> dict:
    """Panel or point lateral bracing in one direction: the governing brace for strength and for stiffness."""
    flexure = direction == "lateral_3" and ctx["beam_shape"]
    braces = _braces(ctx["L"], lbr)
    strength = stiffness = None
    for combination, points in ctx["diagrams"].items():
        for x, start, end in _windows(braces, lbr, ctx["L"], kind):
            pr = _largest(points, start, end, 1)
            mr = _largest(points, start, end, 2) if flexure else 0.0
            if ctx["seismic_Mr"] is not None and flexure:
                mr, cd = ctx["seismic_Mr"], 1.0
            else:
                cd = _cd(points, braces, x) if mr else 1.0
            row = _lateral_values(ctx, direction, kind, pr, mr, cd, lbr)
            if row is None:
                continue
            row |= {"combination": combination, "x_mm": x, "start_mm": start, "end_mm": end}
            strength, stiffness = _better(strength, row, "strength"), _better(stiffness, row, "stiffness")
    if strength is None:
        return _absent("no_aplica", "Ningún case tiene compresión" + (" ni Mx_3" if flexure else "") + " en estos tramos.")
    return {"status": "calculado", "strength": strength, "stiffness": stiffness}


def _lateral_values(ctx: dict, direction: str, kind: str, pr: float, mr: float, cd: float, lbr: float) -> dict | None:
    """6.2, 6.3.1 or 6.4 for one window: strength in kN and stiffness in kN/mm."""
    if pr <= 0 and mr <= 0:
        return None
    axis = "Lx_3" if direction == "lateral_2" else "Ly_2"
    ho = ctx["ho"]
    parts, equations, section = [], [], "6.4" if pr > 0 and mr > 0 else ("6.2" if pr > 0 else "6.3")
    lbr_axial = lbr_flexure = lbr
    if section != "6.4" and kind == "point":          # 6.4(b): the actual length; 6.2.2 and 6.3.1b let it be longer
        if pr > 0:
            lbr_axial = _longest(ctx["axial"][axis], pr, lbr, 50 * ctx["L"])
        elif ctx["seismic_Mr"] is None:
            lbr_flexure = _longest(ctx["flexural"], mr, lbr, 50 * ctx["L"])
    if pr > 0:
        axial = eq.column_panel if kind == "panel" else eq.column_point
        parts.append(axial(Pr=pr * 1000.0, Lbr=lbr_axial))
    if mr > 0:
        bending = eq.beam_panel if kind == "panel" else eq.beam_point
        parts.append(bending(Mr=mr * 1e6, Cd=cd, ho=ho, Lbr=lbr_flexure))
    for part in parts:
        equations += part["equations"]
    return {"section": section, "Pr_kN": pr, "Mr_kNm": mr, "Cd": cd if mr > 0 else None, "Lbr_mm": lbr,
            "Lbr_axial_mm": lbr_axial if pr > 0 else None, "Lbr_flexure_mm": lbr_flexure if mr > 0 else None,
            "strength": sum(p["strength"] for p in parts) / 1000.0, "stiffness": sum(p["stiffness"] for p in parts) / 1000.0,
            "equations": equations, "unit_strength": "kN", "unit_stiffness": "kN/mm"}


# --- torsional bracing of I-shaped beams (6.3.2a) ------------------------------------------------------------------

def _iy_effective(section: Section, compression_on_plus2: bool) -> float | None:
    """Iy for doubly symmetric I-shapes; Iyc + (t/c)·Iyt for built-up I-shapes with unequal flanges (6.3.2a)."""
    top = (section.bf, section.tf)
    bottom = (section.bf_minus2 or section.bf, section.tf_minus2 or section.tf)
    if section.type.upper() == "W" or top == bottom:
        return section.iy
    d, tw = section.d, section.tw
    if not (d and tw and top[0] and top[1] and bottom[0] and bottom[1]):
        return None
    web = (d - top[1] - bottom[1]) * tw
    areas = (top[0] * top[1], web, bottom[0] * bottom[1])
    levels = (d - top[1] / 2, bottom[1] + (d - top[1] - bottom[1]) / 2, bottom[1] / 2)
    y = sum(a * yy for a, yy in zip(areas, levels)) / sum(areas)
    iy_top, iy_bottom = top[1] * top[0] ** 3 / 12, bottom[1] * bottom[0] ** 3 / 12
    if compression_on_plus2:
        return eq.effective_iy(Iyc=iy_top, Iyt=iy_bottom, c=d - y, t=y)
    return eq.effective_iy(Iyc=iy_bottom, Iyt=iy_top, c=y, t=d - y)


def _web_stiffness(ctx: dict) -> float:
    stiffeners = ctx["case"].stiffeners
    tst = stiffeners.t if stiffeners else 0.0
    bs = (2 * stiffeners.b if stiffeners.arrangement == "pair" else stiffeners.b) if stiffeners else 0.0
    return eq.web_distortional_stiffness(E=ctx["case"].material.E, ho=ctx["ho"], tw=ctx["section"].tw, tst=tst, bs=bs)


def _mr_over_cb(points: list[tuple], start: float, x: float, end: float) -> float:
    """Largest Mr/Cb of the two unbraced lengths next to the brace, with Cb of F1-1 of each one."""
    stations, moments = [p[0] / 1000.0 for p in points], [p[3] for p in points]
    values = []
    for a, b in ((start, x), (x, end)):
        cb = segment_cb(stations, moments, a / 1000.0, b / 1000.0)
        if cb is not None:
            values.append(cb["Mmax"] / cb["Cb"])
    return max(values, default=0.0)


def _torsional(ctx: dict, lbr: float) -> dict:
    if not ctx["i_shape"]:
        return _absent("no_aplica", "El Apéndice 6 da arriostramiento torsional solo para la flexión de perfiles I (6.3.2); "
                                    "6.2 no lo da para la compresión.")
    braces = _braces(ctx["L"], lbr)
    n, best = len(braces), None
    beta_sec = _web_stiffness(ctx)
    for combination, points in ctx["diagrams"].items():
        for x, start, end in _windows(braces, lbr, ctx["L"], "point"):
            seismic = ctx["seismic_Mr"]
            mr = seismic if seismic is not None else _largest(points, start, end, 2)
            mr_cb = seismic if seismic is not None else _mr_over_cb(points, start, x, end)
            if mr <= 0 or mr_cb <= 0:
                continue
            row = _torsional_values(ctx, points, combination, x, start, end, mr, mr_cb, n, lbr, beta_sec)
            if row is not None:
                best = _better(best, row, "beta_T")
    if best is None:
        return _absent("no_aplica", "Ningún case tiene Mx_3 en estos tramos.")
    return {"status": "calculado", "strength": best, "stiffness": best}


def _torsional_values(ctx, points, combination, x, start, end, mr, mr_cb, n, lbr, beta_sec) -> dict | None:
    sign = _at(points, x, 3)
    iyeff = _iy_effective(ctx["section"], sign >= 0)
    if not iyeff:
        return None
    lbr_eff = lbr if ctx["seismic_Mr"] is not None else _longest(ctx["flexural"], mr, lbr, 50 * ctx["L"])
    out = eq.torsional_point(Mr=mr * 1e6, Mr_Cb=mr_cb * 1e6, L=ctx["L"], n=n, E=ctx["case"].material.E, Iyeff=iyeff,
                             Lbr=lbr_eff, ho=ctx["ho"])
    beta = eq.torsional_brace_stiffness(beta_T=out["beta_T"], beta_sec=beta_sec)
    return {"section": "6.3.2a", "combination": combination, "x_mm": x, "start_mm": start, "end_mm": end, "Mr_kNm": mr,
            "Mr_Cb_kNm": mr_cb, "n": n, "L_mm": ctx["L"], "Iyeff_mm4": iyeff, "Lbr_mm": lbr, "Lbr_flexure_mm": lbr_eff,
            "strength": out["strength"] / 1e6, "strength_minimum": out["strength_minimum"] / 1e6,
            "beta_T": out["beta_T"] / 1e6, "beta_sec": beta_sec / 1e6, "stiffness": None if beta is None else beta / 1e6,
            "effective": beta is not None, "equations": [*out["equations"], "A-6-12", "A-6-10"],
            "unit_strength": "kN·m", "unit_stiffness": "kN·m/rad"}


# --- member ------------------------------------------------------------------------------------------------------

def _context(cases: list[tuple], section: Section, catalog) -> dict | str:
    """What every direction needs, or the reason why the bracing cannot be computed."""
    _, case = cases[0]
    if case.quantities is None:
        return "Sin quantities.fabricated_length no se sabe si las longitudes no arriostradas indican arriostres (DA6-1)."
    if case.lengths is None:
        return "Sin lengths no hay longitudes no arriostradas."
    family = section.type.upper()
    beam_shape = family in I_SHAPES
    ho = section.ho or ((section.d - ((section.tf or 0) + (section.tf_minus2 or section.tf or 0)) / 2) if section.d else None)
    designation = beam_bracing_designation(case)
    seismic_Mr = None
    if designation and family in BRACED_SHAPES and case.material.Ry and section.zx:
        seismic_Mr = seismic_eq.expected_flexural_strength(Ry=case.material.Ry, Fy=case.material.Fy, Z=section.zx) / 1e6
    return {"case": case, "section": section, "L": case.quantities.fabricated_length, "diagrams": _diagrams(cases),
            "beam_shape": beam_shape and bool(ho), "i_shape": beam_shape and bool(ho and section.tw), "ho": ho,
            "seismic_Mr": seismic_Mr if beam_shape else None,
            "axial": {axis: _axial_strength(case, section, catalog, axis) for axis in ("Lx_3", "Ly_2")},
            "flexural": _flexural_strength(case, section, catalog)}


def _hinge(case: SteelCase, section: Section, ho: float | None) -> dict | None:
    """D1.2c: braces adjacent to the plastic hinges of moment-frame beams and EBF links (D1-4, D1-5, Cd = 1)."""
    clause = hinge_bracing_clause(case)
    if clause is None:
        return None
    Ry, Fy, Z = case.material.Ry, case.material.Fy, section.zx
    if section.type.upper() not in I_SHAPES or not (Ry and Z and ho):
        return {"clause": clause, "status": "sin_dato", "reason": "D1.2c necesita un perfil I con Z, ho y Ry del material."}
    return {"clause": clause, "status": "calculado", "Mr_kNm": seismic_eq.expected_flexural_strength(Ry=Ry, Fy=Fy, Z=Z) / 1e6,
            "Pr_kN": seismic_eq.hinge_lateral_brace_strength(Ry=Ry, Fy=Fy, Z=Z, ho=ho) / 1000.0,
            "Mr_torsional_kNm": seismic_eq.hinge_torsional_brace_strength(Ry=Ry, Fy=Fy, Z=Z) / 1e6, "ho_mm": ho}


def member_bracing(executions: list, section: Section, catalog=None) -> dict:
    """Required strength and stiffness of the braces of one element, from its ultimate and overstrength cases."""
    cases = [(tag, case) for tag, case, _ in executions if case.condition in CONDITIONS and case.station is not None]
    if not cases:
        return _absent("no_aplica", "Sin combinaciones últimas o de sobrerresistencia con estaciones de ETABS.")
    if section.type.upper() not in {"W", "I_BUILT_UP", "CHANNEL", "RECTANGULAR_HSS", "CIRCULAR_HSS", "SINGLE_ANGLE",
                                    "DOUBLE_ANGLE", "SOLID_RECTANGULAR", "SOLID_CIRCULAR"} or cases[0][1].composite:
        return _absent("falta_implementacion", "El arriostramiento del Apéndice 6 está programado para miembros de acero.")
    ctx = _context(cases, section, catalog)
    if isinstance(ctx, str):
        return _absent("sin_dato", ctx)
    lengths = ctx["case"].lengths
    directions = []
    for key, title, axis in DIRECTIONS:
        lbr = getattr(lengths, axis)
        entry: dict = {"id": key, "title": title, "axis": axis, "Lbr_mm": lbr}
        if lbr >= ctx["L"] - TOL:
            entry |= _absent("no_aplica", f"{axis} = {lbr:.0f} mm no es menor que la longitud fabricada: sin arriostres.")
        elif key == "torsional":
            entry |= {"status": "calculado", "positions_mm": _braces(ctx["L"], lbr), "types": {"point": _torsional(ctx, lbr)}}
        else:
            entry |= {"status": "calculado", "positions_mm": _braces(ctx["L"], lbr),
                      "types": {kind: _lateral(ctx, key, lbr, kind) for kind in ("panel", "point")}}
        directions.append(entry)
    return {"status": "calculado", "L_mm": ctx["L"], "lengths": lengths.model_dump(), "ho_mm": ctx["ho"],
            "seismic_Mr_kNm": ctx["seismic_Mr"], "hinge": _hinge(ctx["case"], section, ctx["ho"]), "directions": directions}
