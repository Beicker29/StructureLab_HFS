"""AISC 341-22 member formulas: limiting width-to-thickness ratios of Tables D1.1a and D1.1b, brace slenderness (F1-1,
F2.5b) and the link strengths of F3 that set its length limit. Pure formulas, LRFD (αs = 1.0); no selection here."""
import math

from ..aisc_360_22._checks import positive

ALPHA_S = 1.0                       # LRFD-ASD force level adjustment factor, LRFD (Table D1.1 note [b], F3)
SCBF_BRACE_SLENDERNESS = 200.0      # F2.5b(a): Lc/r ≤ 200
LINK_LENGTH_FACTOR = 1.6            # F3.5b exceptions and F3-10: e ≤ 1.6·Mp/Vp

# Case -> (coefficient for λhd, coefficient for λmd, form): "root" is c·√(E/(Ry·Fy)), "linear" is c·E/(Ry·Fy).
# Cases 1 to 6 are Table D1.1a (diagonal braces); 7 to 18, Table D1.1b (all members except diagonal braces).
# Cases 11 and 13 depend on Ca (ductility_limit); cases 9 and 10 (H-piles) are not used by the program.
_TABLE = {
    1: (0.30, 0.38, "root"), 2: (0.65, 0.76, "root"), 3: (0.053, 0.062, "linear"), 4: (1.49, 1.49, "root"),
    5: (1.4, 2.26, "root"), 6: (0.076, 0.15, "linear"),
    7: (0.30, 0.38, "root"), 8: (0.47, 0.54, "root"), 12: (0.55, 1.00, "root"), 14: (0.55, 0.64, "root"),
    15: (0.64, 1.67, "root"), 16: (0.038, 0.07, "linear"), 17: (1.4, 2.26, "root"), 18: (0.076, 0.15, "linear"),
}


def axial_ratio(*, Pr, Ry, Fy, Ag) -> float:
    """Ca = αs·Pr / (Ry·Fy·Ag), note [b] of Table D1.1b."""
    positive(Ry=Ry, Fy=Fy, Ag=Ag)
    return ALPHA_S * Pr / (Ry * Fy * Ag)


def ductility_limit(case: int, level: str, *, E, Ry, Fy, Ca=0.0) -> dict:
    """λhd (level 'high') or λmd ('moderate') of one case of Table D1.1a or D1.1b."""
    positive(E=E, Ry=Ry, Fy=Fy)
    if level not in {"high", "moderate"}:
        raise ValueError(f"level must be 'high' or 'moderate', got {level!r}")
    root = math.sqrt(E / (Ry * Fy))
    table = "D1.1a" if case <= 6 else "D1.1b"
    if case == 11:
        coefficient = 2.5 if level == "high" else 5.4
        value = coefficient * max(1 - Ca, 0.0) ** 2.3 * root      # Ca ≥ 1: Pr beyond Ry·Fy·Ag, no width-thickness ratio fits
    elif case == 13:
        if Ca <= 0.113:
            value = (2.45 * (1 - 1.04 * Ca) if level == "high" else 3.76 * (1 - 3.05 * Ca)) * root
        else:
            value = max((2.26 * (1 - 0.38 * Ca) if level == "high" else 2.61 * (1 - 0.49 * Ca)) * root, 1.56 * root)
    else:
        high, moderate, form = _TABLE[case]
        value = (high if level == "high" else moderate) * (root if form == "root" else E / (Ry * Fy))
    return {"limit": value, "table": table, "case": case, "Ca": Ca if case in {11, 13} else None}


def ocbf_brace_slenderness(*, E, Fy) -> float:
    """F1-1: Lc/r ≤ 4·√(E/Fy) for OCBF braces in V or inverted-V configurations."""
    positive(E=E, Fy=Fy)
    return 4.0 * math.sqrt(E / Fy)


def link_web_area(*, d, tf, tw, box: bool) -> float:
    """Alw = (d − 2tf)·tw for I-shaped links (F3-4), 2(d − 2tf)·tw for box links (F3-5)."""
    positive(d=d, tf=tf, tw=tw)
    return (2.0 if box else 1.0) * (d - 2 * tf) * tw


def link_plastic_shear(*, Fy, Alw, Pr, Py) -> float:
    """Vp, F3-2 (αs·Pr/Py ≤ 0.15) or F3-3."""
    positive(Fy=Fy, Alw=Alw, Py=Py)
    ratio = ALPHA_S * abs(Pr) / Py
    return 0.6 * Fy * Alw * (1.0 if ratio <= 0.15 else math.sqrt(1 - ratio ** 2))


def link_plastic_moment(*, Fy, Z, Pr, Py) -> float:
    """Mp, F3-8 (αs·Pr/Py ≤ 0.15) or F3-9."""
    positive(Fy=Fy, Z=Z, Py=Py)
    ratio = ALPHA_S * abs(Pr) / Py
    return Fy * Z * (1.0 if ratio <= 0.15 else (1 - ratio) / 0.85)


def beam_bracing_spacing(level: str, *, ry, E, Ry, Fy) -> dict:
    """Maximum spacing of the stability bracing of beams: 0.17·ry·E/(Ry·Fy) for moderately ductile members (D1-2) and
    0.086·ry·E/(Ry·Fy) for highly ductile members (D1.2b)."""
    positive(ry=ry, E=E, Ry=Ry, Fy=Fy)
    coefficient, provision = (0.086, "D1.2b") if level == "high" else (0.17, "D1.2a.1(c), Ec. D1-2")
    return {"limit": coefficient * ry * E / (Ry * Fy), "coefficient": coefficient, "provision": provision}


def expected_flexural_strength(*, Ry, Fy, Z) -> float:
    """Mr = Ry·Fy·Z/αs (D1-1, D1-6): the required flexural strength of the beam for its bracing (Appendix 6, Cd = 1)."""
    positive(Ry=Ry, Fy=Fy, Z=Z)
    return Ry * Fy * Z / ALPHA_S


def hinge_lateral_brace_strength(*, Ry, Fy, Z, ho) -> float:
    """Pr = 0.06·Ry·Fy·Z/(αs·ho) (D1-4): each flange brace adjacent to a plastic hinge."""
    positive(ho=ho)
    return 0.06 * expected_flexural_strength(Ry=Ry, Fy=Fy, Z=Z) / ho


def hinge_torsional_brace_strength(*, Ry, Fy, Z) -> float:
    """Mr = 0.06·Ry·Fy·Z/αs (D1-5): torsional brace adjacent to a plastic hinge."""
    return 0.06 * expected_flexural_strength(Ry=Ry, Fy=Fy, Z=Z)
