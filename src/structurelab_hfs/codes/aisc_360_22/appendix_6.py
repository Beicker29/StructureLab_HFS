"""ANSI/AISC 360-22 Appendix 6, member stability bracing, LRFD: required strength and stiffness of the bracing.

Pure formulas in N and mm (moments in N*mm, rotational stiffness in N*mm/rad). Each function returns its equations.
"""
PHI = 0.75                      # 6.2 and 6.3, LRFD


def column_panel(*, Pr: float, Lbr: float) -> dict:
    """6.2.1: Vbr = 0.005*Pr (A-6-1) and beta_br = (1/phi)*(2*Pr/Lbr) (A-6-2a)."""
    return {"strength": 0.005 * Pr, "stiffness": 2.0 * Pr / (PHI * Lbr), "equations": ("A-6-1", "A-6-2a")}


def column_point(*, Pr: float, Lbr: float) -> dict:
    """6.2.2: Pbr = 0.01*Pr (A-6-3) and beta_br = (1/phi)*(8*Pr/Lbr) (A-6-4a)."""
    return {"strength": 0.01 * Pr, "stiffness": 8.0 * Pr / (PHI * Lbr), "equations": ("A-6-3", "A-6-4a")}


def beam_panel(*, Mr: float, Cd: float, ho: float, Lbr: float) -> dict:
    """6.3.1a: Vbr = 0.01*Mr*Cd/ho (A-6-5) and beta_br = (1/phi)*(4*Mr*Cd/(Lbr*ho)) (A-6-6a)."""
    return {"strength": 0.01 * Mr * Cd / ho, "stiffness": 4.0 * Mr * Cd / (PHI * Lbr * ho), "equations": ("A-6-5", "A-6-6a")}


def beam_point(*, Mr: float, Cd: float, ho: float, Lbr: float) -> dict:
    """6.3.1b: Pbr = 0.02*Mr*Cd/ho (A-6-7) and beta_br = (1/phi)*(10*Mr*Cd/(Lbr*ho)) (A-6-8a)."""
    return {"strength": 0.02 * Mr * Cd / ho, "stiffness": 10.0 * Mr * Cd / (PHI * Lbr * ho), "equations": ("A-6-7", "A-6-8a")}


def torsional_point(*, Mr: float, Mr_Cb: float, L: float, n: int, E: float, Iyeff: float, Lbr: float, ho: float) -> dict:
    """6.3.2a: Mbr = 3.6*L/(n*E*Iyeff)*(Mr/Cb)^2*Lbr/(500*ho) >= 0.02*Mr (A-6-9) and the brace system stiffness
    beta_T = (1/phi)*3.6*L/(n*E*Iyeff)*(Mr/Cb)^2 (A-6-11a)."""
    factor = 3.6 * L / (n * E * Iyeff) * Mr_Cb ** 2
    by_formula = factor * Lbr / (500.0 * ho)
    return {"strength": max(by_formula, 0.02 * Mr), "strength_formula": by_formula, "strength_minimum": 0.02 * Mr,
            "beta_T": factor / PHI, "equations": ("A-6-9", "A-6-11a")}


def web_distortional_stiffness(*, E: float, ho: float, tw: float, tst: float = 0.0, bs: float = 0.0) -> float:
    """beta_sec = 3.3*E/ho*(1.5*ho*tw^3/12 + tst*bs^3/12) (A-6-12); without stiffeners, tst = bs = 0."""
    return 3.3 * E / ho * (1.5 * ho * tw ** 3 / 12.0 + tst * bs ** 3 / 12.0)


def torsional_brace_stiffness(*, beta_T: float, beta_sec: float) -> float | None:
    """beta_br = beta_T/(1 - beta_T/beta_sec) (A-6-10); None when beta_sec <= beta_T (User Note: the web distortion makes the
    torsional bracing ineffective)."""
    if beta_sec <= beta_T:
        return None
    return beta_T / (1.0 - beta_T / beta_sec)


def effective_iy(*, Iyc: float, Iyt: float, c: float, t: float) -> float:
    """Iyeff = Iyc + (t/c)*Iyt (6.3.2a); for doubly symmetric members it is Iy."""
    return Iyc + t / c * Iyt
