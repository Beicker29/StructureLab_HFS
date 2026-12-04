"""Independent Appendix 6 hand calculations (ANSI/AISC 360-22, a360-22w.pdf pp.16.1-271..278), LRFD, with AISC 341-22 D1.2.

Braces every Lbr from station 0 where the ultimate length is shorter than the fabricated length; Pr and Mr from the
stations of the adjacent unbraced lengths (point) or of the panel (panel), interpolated at the ends and held beyond the
first and last stations; 6.2, 6.3 or 6.4 by the demands of each combination; Lbr of point bracing no shorter than the
largest length that develops Pr or Mr, from the independent oracles of Chapters E and F (Cb = 1); Cd = 2 for the brace
closest to an inflection point; torsional point bracing of I-shapes with Mr/Cb of F1-1 on each adjacent length and
n = L/Lz_1 - 1. Beams braced by AISC 341-22 D1.2: Mr = Ry*Fy*Z, Cd = 1, Cb = 1, no longer Lbr.
Decimal arithmetic; never imports structurelab_hfs. Regenerates tests/fixtures/appendix_6/reference.json:

    python tests/oracles/appendix_6.py
"""
import json
import sys
from decimal import Decimal as D
from pathlib import Path

from _common import _plain

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chapter_e  # noqa: E402
import chapter_f  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
E, PHI = D(200000), D("0.75")
TOL = D("1e-6")


def _diagram(points):
    return sorted((D(str(x)) * 1000, max(-D(str(p)), D(0)), abs(D(str(m))), D(str(m))) for x, p, m in points)


def _at(pts, x, i):
    if x <= pts[0][0]:
        return pts[0][i]
    if x >= pts[-1][0]:
        return pts[-1][i]
    for a, b in zip(pts, pts[1:]):
        if a[0] <= x <= b[0]:
            return a[i] + (b[i] - a[i]) * (x - a[0]) / (b[0] - a[0])
    return pts[-1][i]


def _largest(pts, start, end, i):
    return max([p[i] for p in pts if start - TOL <= p[0] <= end + TOL] + [_at(pts, start, i), _at(pts, end, i)])


def _braces(L, lbr):
    k, out = 1, []
    while k * lbr < L - TOL:
        out.append(k * lbr)
        k += 1
    return out


def _windows(braces, lbr, L, kind):
    if kind == "panel":
        pts = [D(0), *braces, L]
        return [(b, a, b) for a, b in zip(pts, pts[1:])]
    return [(x, max(x - lbr, D(0)), min(x + lbr, L)) for x in braces]


def _cd(pts, braces, x):
    for a, b in zip(pts, pts[1:]):
        if a[3] * b[3] < 0:
            inflection = a[0] + (b[0] - a[0]) * a[3] / (a[3] - b[3])
            if min(braces, key=lambda c: abs(c - inflection)) == x:
                return D(2)
    return D(1)


def _longest(strength, demand, start, stop):
    """Largest length whose available strength reaches the demand (start when not even start does)."""
    if strength(start) < demand:
        return start
    low, high = start, start
    while high < stop:
        high = min(2 * high, stop)
        if strength(high) < demand:
            break
        low = high
    else:
        return stop
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if strength(mid) >= demand else (low, mid)
    return low


def _axial(spec, axis):
    def at(length):
        lengths = {"Lx_3": spec["Lx_3"], "Ly_2": spec["Ly_2"], "Lz_1": spec["Lz_1"], axis: length}
        return chapter_e.case("W", spec["name"], spec["fy"], lengths["Lx_3"], lengths["Ly_2"], lengths["Lz_1"])["LRFD_kN"]
    return at


def _flexural(spec):
    def at(length):
        return chapter_f.build({"kind": "w", "name": spec["name"], "family": "W", "fy": spec["fy"], "axis": "x_3", "Lb": length,
                                "Cb": 1})["phiMn_kNm"]
    return at


def _lateral(spec, p, direction, kind):
    L, lbr = D(spec["L"]), D(spec["Lx_3"] if direction == "lateral_2" else spec["Ly_2"])
    braces, flexure = _braces(L, lbr), direction == "lateral_3"
    ho, seismic = p["ho"], spec.get("seismic_Mr")
    strength = stiffness = None
    for name, points in spec["diagrams"].items():
        pts = _diagram(points)
        for x, start, end in _windows(braces, lbr, L, kind):
            pr = _largest(pts, start, end, 1)
            mr = _largest(pts, start, end, 2) if flexure else D(0)
            cd = D(1) if seismic is not None or not mr else _cd(pts, braces, x)
            if seismic is not None and flexure:
                mr = seismic
            if pr <= 0 and mr <= 0:
                continue
            both = pr > 0 and mr > 0
            la = lf = lbr
            if not both and kind == "point":
                if pr > 0:
                    la = _longest(_axial(spec, "Lx_3" if direction == "lateral_2" else "Ly_2"), pr, lbr, 50 * L)
                elif seismic is None:
                    lf = _longest(_flexural(spec), mr, lbr, 50 * L)
            f = s = D(0)
            if pr > 0:                                          # A-6-1, A-6-2a / A-6-3, A-6-4a
                f += (D("0.005") if kind == "panel" else D("0.01")) * pr * 1000
                s += (D(2) if kind == "panel" else D(8)) * pr * 1000 / (PHI * la)
            if mr > 0:                                          # A-6-5, A-6-6a / A-6-7, A-6-8a
                f += (D("0.01") if kind == "panel" else D("0.02")) * mr * 10**6 * cd / ho
                s += (D(4) if kind == "panel" else D(10)) * mr * 10**6 * cd / (PHI * lf * ho)
            row = {"combination": name, "x_mm": x, "Pr_kN": pr, "Mr_kNm": mr, "Cd": cd if mr > 0 else None,
                   "Lbr_axial_mm": la if pr > 0 else None, "Lbr_flexure_mm": lf if mr > 0 else None,
                   "strength": f / 1000, "stiffness": s / 1000,
                   "section": "6.4" if both else ("6.2" if pr > 0 else "6.3")}
            strength = row if strength is None or row["strength"] > strength["strength"] else strength
            stiffness = row if stiffness is None or row["stiffness"] > stiffness["stiffness"] else stiffness
    return {"strength": strength, "stiffness": stiffness} if strength else None


def _torsional(spec, p):
    L, lbr = D(spec["L"]), D(spec["Lz_1"])
    braces = _braces(L, lbr)
    n, ho, seismic = len(braces), p["ho"], spec.get("seismic_Mr")
    beta_sec = D("3.3") * E / ho * (D("1.5") * ho * p["tw"] ** 3 / 12)          # A-6-12, no stiffeners
    best = None
    for name, points in spec["diagrams"].items():
        pts = _diagram(points)
        stations, moments = [x / 1000 for x, *_ in pts], [m for *_, m in pts]
        for x, start, end in _windows(braces, lbr, L, "point"):
            if seismic is not None:
                mr = mr_cb = seismic
                lf = lbr
            else:
                mr = _largest(pts, start, end, 2)
                sides = [chapter_f.cb_segment(stations, moments, a / 1000, b / 1000) for a, b in ((start, x), (x, end))
                         if _largest(pts, a, b, 2) > 0]
                mr_cb = max([c["Mmax"] / c["Cb"] for c in sides], default=D(0))
                if mr <= 0 or mr_cb <= 0:
                    continue
                lf = _longest(_flexural(spec), mr, lbr, 50 * L)
            factor = D("3.6") * L / (n * E * p["Iy"]) * (mr_cb * 10**6) ** 2
            mbr = max(factor * lf / (500 * ho), D("0.02") * mr * 10**6)          # A-6-9
            beta_t = factor / PHI                                                 # A-6-11a
            beta_br = beta_t / (1 - beta_t / beta_sec) if beta_sec > beta_t else None   # A-6-10
            row = {"combination": name, "x_mm": x, "Mr_kNm": mr, "Mr_Cb_kNm": mr_cb, "n": n, "Lbr_flexure_mm": lf,
                   "strength": mbr / 10**6, "beta_T": beta_t / 10**6, "beta_sec": beta_sec / 10**6,
                   "stiffness": None if beta_br is None else beta_br / 10**6}
            best = row if best is None or row["beta_T"] > best["beta_T"] else best
    return best


def build(spec):
    p = chapter_f.row("W", spec["name"])
    if spec.get("Ry"):
        spec = {**spec, "seismic_Mr": D(str(spec["Ry"])) * D(spec["fy"]) * p["Zx"] / 10**6}          # D1-1
    out = {"spec": spec, "ho_mm": p["ho"], "directions": {}}
    for direction, axis in (("lateral_2", "Lx_3"), ("lateral_3", "Ly_2"), ("torsional", "Lz_1")):
        if D(spec[axis]) >= D(spec["L"]) - TOL:
            out["directions"][direction] = None
        elif direction == "torsional":
            out["directions"][direction] = {"point": _torsional(spec, p)}
        else:
            out["directions"][direction] = {kind: _lateral(spec, p, direction, kind) for kind in ("panel", "point")}
    if spec.get("Ry"):
        z, ry = p["Zx"], D(str(spec["Ry"]))
        mr = ry * D(spec["fy"]) * z
        out["d1_2"] = {"Lb_max_mm": D(spec["Lb_coefficient"]) * p["ry"] * E / (ry * D(spec["fy"])),      # D1-2, D1.2b
                       "hinge_Pr_kN": D("0.06") * mr / p["ho"] / 1000, "hinge_Mr_kNm": D("0.06") * mr / 10**6}  # D1-4, D1-5
    return out


def _parabola(L_m, mmax, steps=8):
    return [(L_m * i / steps, 0, 4 * mmax * (i / steps) * (1 - i / steps)) for i in range(steps + 1)]


CASES = {
    # Column braced in direction 3 every 2 m: 6.2, two combinations, Pr varying along the member.
    "column-W14X90": dict(name="W14X90", fy=345, L=6000, Lx_3=6000, Ly_2=2000, Lz_1=6000,
                          diagrams={"C1": [(0, -1500, 0), (3, -1600, 0), (6, -1700, 0)], "C2": [(0, -900, 0), (6, -1000, 0)]}),
    # Simply supported beam, braced every 2 m laterally and torsionally: 6.3, parabolic Mx_3.
    "beam-W18X35": dict(name="W18X35", fy=345, L=8000, Lx_3=8000, Ly_2=2000, Lz_1=2000,
                        diagrams={"U": _parabola(8, 250)}),
    # Double curvature: the brace at the inflection point takes Cd = 2.
    "beam-double-curvature": dict(name="W18X35", fy=345, L=8000, Lx_3=8000, Ly_2=2000, Lz_1=2000,
                                  diagrams={"D": [(0, 0, 200), (2, 0, 100), (4, 0, 0), (6, 0, -100), (8, 0, -200)]}),
    # Beam-column: compression and flexure in the same window, 6.4 with the actual Lbr, braced both ways.
    "beam-column-W14X90": dict(name="W14X90", fy=345, L=6000, Lx_3=3000, Ly_2=3000, Lz_1=3000,
                               diagrams={"PM": [(0, -800, 100), (3, -800, 150), (6, -800, 0)], "P": [(0, -1200, 0), (6, -1200, 0)]}),
    # SMF beam braced by D1.2b (Seismic Design Manual 4.3.3 and 4.3.4 in metric): Mr = Ry*Fy*Z, Cd = Cb = 1.
    "smf-beam-W24X76": dict(name="W24X76", fy=345, L=9144, Lx_3=9144, Ly_2=2032, Lz_1=2032, Ry="1.1", Lb_coefficient="0.086",
                            diagrams={"E": [(0, 0, -300), (4.572, 0, 50), (9.144, 0, 300)]}),
}


if __name__ == "__main__":
    target = ROOT / "tests/fixtures/appendix_6/reference.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {"source": "ANSI/AISC 360-22 (a360-22w.pdf) Appendix 6; ANSI/AISC 341-22 D1.2; catalog "
                         "src/structurelab_hfs/data/sections.xlsx",
               "generator": "tests/oracles/appendix_6.py (Decimal; independent of structurelab_hfs; strengths from chapter_e "
                            "and chapter_f)",
               "cases": _plain({cid: build(spec) for cid, spec in CASES.items()})}
    target.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print(target)
