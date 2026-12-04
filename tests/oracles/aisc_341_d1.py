"""Independent oracle of AISC 341-22 (a341-22w.pdf), first stage: Tables D1.1a and D1.1b, F1-1, F2.5b(a) and the link
length of F3 (Mp, Vp). Decimal arithmetic; it reads src/structurelab_hfs/data/sections.xlsx and Materiales.xlsx with its
own code and never imports structurelab_hfs.

Each case names a member (section, material, system, role, axial force P in kN with the ETABS sign, lengths) and the
elements that the table assigns to it; the result is the width-to-thickness ratio and the limit of every element, and the
brace slenderness where the system limits it.
"""
import json
from decimal import Decimal as D
from pathlib import Path

import openpyxl
from _common import _plain, sqrt

ROOT = Path(__file__).resolve().parents[2]
SECTIONS = ROOT / "src/structurelab_hfs/data/sections.xlsx"
MATERIALS = ROOT / "src/structurelab_hfs/data/Materiales.xlsx"
E = D(200000)


def row(sheet, name):
    book = openpyxl.load_workbook(SECTIONS, read_only=True, data_only=True)
    rows = book[sheet].iter_rows(values_only=True)
    header = [str(h).strip() if h is not None else None for h in next(rows)]
    for values in rows:
        if values[0] is not None and str(values[0]).strip().upper() == name.upper():
            return {h: values[i] for i, h in enumerate(header) if h}
    raise KeyError(name)


def material(name):
    rows = openpyxl.load_workbook(MATERIALS, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True)
    next(rows)
    for values in rows:
        if values[0] == name:
            return {"Fy": D(repr(values[1])), "Ry": D(repr(values[3]))}
    raise KeyError(name)


def number(value):
    return D(repr(value))


def _numeric(value):
    """A number, also when the sheet stores it as text (C15X50: h/tw = '17.3')."""
    try:
        return value is not None and not isinstance(value, bool) and D(str(value).strip()).is_finite()
    except ArithmeticError:
        return False


# Table D1.1a/D1.1b: case -> (λhd, λmd) coefficients and form (root: c·√(E/RyFy); linear: c·E/(RyFy)).
TABLE = {1: ("0.30", "0.38", "root"), 2: ("0.65", "0.76", "root"), 3: ("0.053", "0.062", "linear"), 4: ("1.49", "1.49", "root"),
         7: ("0.30", "0.38", "root"), 8: ("0.47", "0.54", "root"), 12: ("0.55", "1.00", "root"), 16: ("0.038", "0.07", "linear")}


def limit(case, level, Ry, Fy, Ca=D(0)):
    root = sqrt(E / (Ry * Fy))
    if case == 11:                                       # moment frames, webs of I-shapes
        c = D("2.5") if level == "high" else D("5.4")
        return c * D(float(max(1 - Ca, D(0))) ** 2.3) * root
    if case == 13:                                       # other webs in flexure or axial and flexure
        if Ca <= D("0.113"):
            return (D("2.45") * (1 - D("1.04") * Ca) if level == "high" else D("3.76") * (1 - D("3.05") * Ca)) * root
        branch = D("2.26") * (1 - D("0.38") * Ca) if level == "high" else D("2.61") * (1 - D("0.49") * Ca)
        return max(branch * root, D("1.56") * root)
    high, moderate, form = TABLE[case]
    c = D(high if level == "high" else moderate)
    return c * (root if form == "root" else E / (Ry * Fy))


def ca(P, Ry, Fy, Ag):
    Pr = -P * 1000 if P < 0 else D(0)                    # compression only, kN -> N
    return Pr / (Ry * Fy * Ag)


def case(sheet, name, mat, system, role, P, elements, *, lengths=None, configuration=None, link_length=None):
    """elements: [(catalog column or 'leg', case, level, uses Ca)]."""
    s, m = row(sheet, name), material(mat)
    Ag, Ry, Fy = number(s["A"]), m["Ry"], m["Fy"]
    Ca = ca(D(P), Ry, Fy, Ag)
    out = []
    for column, table_case, level, with_ca in elements:
        if column == "bf/2tf_channel":
            ratio = number(s["b/t"])
        elif column.startswith("leg:"):                  # leg / t of an angle
            ratio = number(s[column[4:]]) / number(s["t"])
        elif _numeric(s.get(column)):
            ratio = D(str(s[column]).strip()) if isinstance(s[column], str) else number(s[column])
        else:                                            # ratio not written in the sheet: from its two dimensions
            top, bottom = {"b/tdes": ("b", "tdes"), "h/tdes": ("h", "tdes"), "D/t": ("OD", "tdes")}[column]
            ratio = number(s[top]) / number(s[bottom])
        if link_length is not None and column == "bf/2tf":     # F3.5b exception: e ≤ 1.6·Mp/Vp
            d, tf, tw, Z = number(s["d"]), number(s["tf"]), number(s["tw"]), number(s["Zx"]) * 1000
            Py, Pr = Fy * Ag, abs(D(P)) * 1000
            r = Pr / Py
            vp = D("0.6") * Fy * (d - 2 * tf) * tw * (1 if r <= D("0.15") else sqrt(1 - r * r))
            mp = Fy * Z * (1 if r <= D("0.15") else (1 - r) / D("0.85"))
            if D(link_length) <= D("1.6") * mp / vp:
                level = "moderate"
        lim = limit(table_case, level, Ry, Fy, Ca if with_ca else D(0))
        out.append({"case": table_case, "level": level, "ratio": ratio, "limit": lim, "satisfied": ratio <= lim})
    result = {"section": name, "material": mat, "system": system, "role": role, "P": P, "elements": out}
    if lengths is not None:                              # (Lx_3, Ly_2) in mm, K = 1
        rx, ry = number(s["rx"]), number(s["ry"])
        slender = max(D(lengths[0]) / rx, D(lengths[1]) / ry)
        bound = 4 * sqrt(E / Fy) if system == "OCBF" else D(200)       # F1-1, F2.5b(a)
        result["slenderness"] = {"ratio": slender, "limit": bound, "satisfied": slender <= bound}
    result.update(lengths=lengths, configuration=configuration, link_length=link_length)
    return result


CASES = {
    "W14X257-SMF-column": dict(sheet="W_IPE_HEA_HEB", name="W14X257", mat="ASTM A572 Gr 50", system="SMF", role="column", P=-3000,
                               elements=[("bf/2tf", 7, "high", False), ("h/tw", 11, "high", True)]),
    "W14X90-IMF-beam": dict(sheet="W_IPE_HEA_HEB", name="W14X90", mat="ASTM A572 Gr 50", system="IMF", role="beam", P=0,
                            elements=[("bf/2tf", 7, "moderate", False), ("h/tw", 11, "moderate", True)]),
    "W14X90-SCBF-beam": dict(sheet="W_IPE_HEA_HEB", name="W14X90", mat="ASTM A572 Gr 50", system="SCBF", role="beam", P=-1500,
                             configuration="X",
                             elements=[("bf/2tf", 7, "high", False), ("h/tw", 13, "high", True)]),
    "C15X50-OCBF-brace-V": dict(sheet="C", name="C15X50", mat="ASTM A36", system="OCBF", role="brace", P=-300,
                                elements=[("bf/2tf_channel", 1, "moderate", False), ("h/tw", 4, "moderate", False)],
                                lengths=(3000, 3000), configuration="V"),
    "2L4X3X1/4X3/8LLBB-OCBF-brace": dict(sheet="2L", name="2L4X3X1/4X3/8LLBB", mat="ASTM A36", system="OCBF", role="brace",
                                         P=-100, elements=[("leg:d", 1, "moderate", False), ("leg:b", 1, "moderate", False)],
                                         configuration="X"),
    "PTE75X75X6MM-SCBF-brace": dict(sheet="PTE_RECT", name="PTE75X75X6mm", mat="ASTM A500 Gr C (SREC)", system="SCBF", role="brace",
                                    P=-200, elements=[("b/tdes", 2, "high", False), ("h/tdes", 2, "high", False)],
                                    lengths=(4000, 4000), configuration="X"),
    "PTER4X6-SCBF-brace": dict(sheet="PTE_RED", name='PTER4"X6.00mm', mat="ASTM A500 Gr C (SRED)", system="SCBF", role="brace",
                               P=-150, elements=[("D/t", 3, "high", False)], lengths=(3000, 3000), configuration="X"),
    "PTE75X75X6MM-IMF-column": dict(sheet="PTE_RECT", name="PTE75X75X6mm", mat="ASTM A500 Gr C (SREC)", system="IMF", role="column",
                                    P=-500, elements=[("b/tdes", 12, "moderate", False), ("h/tdes", 13, "moderate", True)]),
    "W14X90-EBF-short-link": dict(sheet="W_IPE_HEA_HEB", name="W14X90", mat="ASTM A572 Gr 50", system="EBF", role="link", P=0,
                                  elements=[("bf/2tf", 7, "high", False), ("h/tw", 13, "high", True)], link_length=500),
    "W14X90-EBF-long-link": dict(sheet="W_IPE_HEA_HEB", name="W14X90", mat="ASTM A572 Gr 50", system="EBF", role="link", P=0,
                                 elements=[("bf/2tf", 7, "high", False), ("h/tw", 13, "high", True)], link_length=3000),
}


if __name__ == "__main__":
    target = ROOT / "tests/fixtures/aisc_341/reference.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {"source": "ANSI/AISC 341-22 (a341-22w.pdf) D1.1, Tables D1.1a and D1.1b, A3.2, F1-1, F2.5b(a), F3-2 to F3-9; "
                         "catalogs src/structurelab_hfs/data/sections.xlsx and Materiales.xlsx",
               "generator": "tests/oracles/aisc_341_d1.py (Decimal; independent of structurelab_hfs)",
               "cases": _plain({cid: case(**spec) for cid, spec in CASES.items()})}
    target.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print(target)
