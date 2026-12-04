"""AISC 341-22 member requirements from the classification (first stage, docs/aisc-341.md).

- Width-to-thickness of moderately and highly ductile members (D1.1b, Tables D1.1a and D1.1b), as each system designates
  its members (E2.5a, E3.5a, E4.5a, E4.5d, E6.5a, F1.5a, F2.5a, F3.5a, F3.5b, F4.5a, F5.5a, G2.5a, G3.5a, G4.5, H2.5a, H3.5).
- Brace slenderness: OCBF in V or inverted V (F1.5b, Eq. F1-1) and SCBF and C-SCBF (F2.5b(a), H2.5b).
- K-braced frames, not permitted in OCBF, SCBF and BRBF (F1.4b, F2.4c, F4.4b).
- Stability bracing of beams (D1.2): maximum spacing of the braces, Lb = min(Ly_2, Lz_1) of the ultimate lengths (DS341-10),
  for the steel I-shaped and channel beams that each system has braced (E2.4a, E3.4b, F2.4b, F4.4a, F5.4c, G2.4a, G3.4b).
  The strength and stiffness of the braces (Appendix 6 with Mr = Ry·Fy·Z, and D1.2c) are in domain.bracing.

Rows in the format of domain.requirements: they are binding, so one not met is never a PASS (user's decision of
2026-12-03). Only the ultimate condition is checked: seismic load combinations are ultimate.
"""
from ..codes.aisc_341_22 import members as eq
from ..models import SteelCase
from ..sections.identity import double_angle_label
from ..sections.models import Section

CUMPLE, NO_CUMPLE, NO_APLICA, FALTA, SIN_DATO = "cumple", "no_cumple", "no_aplica", "falta_implementacion", "sin_dato"
HIGH, MODERATE = "high", "moderate"
_LEVEL_WORDS = {HIGH: ("ductilidad alta", "λhd"), MODERATE: ("ductilidad moderada", "λmd")}

# System -> member role -> (ductility, clause of AISC 341-22 that designates it).
_EBF = {"column": (HIGH, "F3.5a"), "beam": (MODERATE, "F3.5a"), "link": (HIGH, "F3.5b")}
DESIGNATIONS = {
    "IMF": {"beam": (MODERATE, "E2.5a"), "column": (MODERATE, "E2.5a")},
    "SMF": {"beam": (HIGH, "E3.5a"), "column": (HIGH, "E3.5a")},
    "STMF": {"column": (HIGH, "E4.5a"), "truss_chord": (HIGH, "E4.5d"), "truss_web": (HIGH, "E4.5d")},
    "SCCS": {"column": (HIGH, "E6.5a")},
    "OCBF": {"brace": (MODERATE, "F1.5a")},
    "SCBF": {"column": (HIGH, "F2.5a"), "beam": (HIGH, "F2.5a"), "brace": (HIGH, "F2.5a")},
    "EBF": _EBF,
    "BRBF": {"column": (HIGH, "F4.5a"), "beam": (MODERATE, "F4.5a")},
    "SPSW": {"column": (HIGH, "F5.5a"), "beam": (HIGH, "F5.5a")},
    "C-IMF": {"beam": (MODERATE, "G2.5a"), "column": (MODERATE, "G2.5a")},
    "C-SMF": {"beam": (HIGH, "G3.5a"), "column": (HIGH, "G3.5a")},
    "C-PRMF": {"column": (MODERATE, "G4.5a"), "beam": (MODERATE, "G4.5b")},
    "C-SCBF": {"column": (HIGH, "H2.5a"), "brace": (HIGH, "H2.5a"), "beam": (MODERATE, "H2.5a")},
    "C-EBF": {role: (level, f"H3.5, {clause}") for role, (level, clause) in _EBF.items()},
}
MOMENT_FRAMES = {"OMF", "IMF", "SMF", "STMF", "C-OMF", "C-IMF", "C-SMF", "C-PRMF"}   # case 11 for webs of I-shapes
PENDING_SYSTEMS = {"C-OSW", "C-SSW", "C-PSW/CE", "C-PSW/CF", "CC-PSW/CF"}            # composite walls: next stages
K_FORBIDDEN = {"OCBF": "F1.4b", "SCBF": "F2.4c", "BRBF": "F4.4b"}
# System -> (ductility of the beam bracing, clause that requires it, braces adjacent to plastic hinges by D1.2c).
BEAM_BRACING = {
    "IMF": (MODERATE, "E2.4a", True), "SMF": (HIGH, "E3.4b", True), "SPSW": (MODERATE, "F5.4c", False),
    "C-IMF": (MODERATE, "G2.4a", True), "C-SMF": (HIGH, "G3.4b", True),
}
V_BRACED_BEAMS = {"SCBF": "F2.4b", "BRBF": "F4.4a"}          # beams intersected by braces in V or inverted V
HINGE_LINKS = {"EBF": "F3.4b", "C-EBF": "H3.6, F3.4b"}       # bracing of both link flanges at its ends, D1.2c
BRACED_SHAPES = {"W", "I_BUILT_UP", "CHANNEL"}


def beam_bracing_designation(case: SteelCase) -> tuple[str, str, bool] | None:
    """(ductility, clause, D1.2c at the plastic hinges) when the system requires D1.2 for this steel beam, else None."""
    c = case.classification
    if c is None or c.seismic_level == "nsrs" or c.member_role != "beam":
        return None
    if c.system in BEAM_BRACING:
        return BEAM_BRACING[c.system]
    if c.system in V_BRACED_BEAMS and c.brace_configuration in {"V", "inverted_V"}:
        return MODERATE, V_BRACED_BEAMS[c.system], False
    return None


def hinge_bracing_clause(case: SteelCase) -> str | None:
    """The clause that asks for D1.2c bracing at the plastic hinges of this member (moment-frame beams, EBF links)."""
    c = case.classification
    if c is None or c.seismic_level == "nsrs":
        return None
    if c.member_role == "link":
        return HINGE_LINKS.get(c.system)
    designation = beam_bracing_designation(case)
    return designation[1] if designation and designation[2] else None


def _limit(description, value, limit, provision, satisfied, limit_value=None):
    return {"description": description, "value": value, "limit": limit, "provision": provision,
            "status": CUMPLE if satisfied else NO_CUMPLE, "binding": True, "qualifier": "", "limit_value": limit_value}


def _absent(description, provision, status, reason):
    return {"description": description, "value": None, "limit": None, "provision": provision, "status": status,
            "binding": False, "reason": reason}


def _link_exception(case: SteelCase, section: Section, box: bool) -> dict | None:
    """F3.5b: e ≤ 1.6·Mp/Vp lets the flanges of I-shaped links (webs of box links) be moderately ductile."""
    e = case.classification.link_length if case.classification else None
    Fy, Z, Ag = case.material.Fy, section.zx, section.area
    d = section.h_out if box else section.d
    tf = section.tdes if box else section.tf
    tw = section.tdes if box else section.tw
    if not (e and Z and Ag and d and tf and tw):
        return None
    Py, Pr = Fy * Ag, abs(case.P) * 1000
    alw = eq.link_web_area(d=d, tf=tf, tw=tw, box=box)
    mp = eq.link_plastic_moment(Fy=Fy, Z=Z, Pr=Pr, Py=Py)
    vp = eq.link_plastic_shear(Fy=Fy, Alw=alw, Pr=Pr, Py=Py)
    bound = eq.LINK_LENGTH_FACTOR * mp / vp
    return {"e": e, "bound": bound, "short": e <= bound}


def _i_elements(case: SteelCase, section: Section, role: str, system: str) -> list[tuple]:
    """Flanges and web of I-shapes (rolled and built-up) and channels."""
    family = section.type.upper()
    brace = role == "brace"
    web_case = 4 if brace else (11 if system in MOMENT_FRAMES else 13)
    flange_case = 1 if brace else 7
    if family == "W":
        flanges = [("Ala", "bf/2tf", section.bf_2tf_ratio)]
    elif family == "CHANNEL":
        flanges = [("Ala", "b/t", section.b_t_ratio)]
    else:
        flanges = [("Ala de la cara +2", "bf/2tf", section.bf / (2 * section.tf) if section.bf and section.tf else None),
                   ("Ala de la cara −2", "bf/2tf",
                    section.bf_minus2 / (2 * section.tf_minus2) if section.bf_minus2 and section.tf_minus2 else None)]
    override = None
    if role == "link" and family != "CHANNEL":
        exception = _link_exception(case, section, box=False)
        override = MODERATE if exception and exception["short"] else None
    return ([(name, symbol, ratio, flange_case, override) for name, symbol, ratio in flanges]
            + [("Alma", "h/tw", section.h_tw_ratio, web_case, None)])


def _double_angle_elements(section: Section, brace: bool) -> list[tuple]:
    """Legs of double angles: back to back (vertical) and outstanding (horizontal), with separators or in contact."""
    label = double_angle_label(section.name)
    long_leg, short_leg, t = section.d, section.b, section.t
    vertical = short_leg if label["configuration"] == "SLBB" else long_leg
    horizontal = long_leg if label["configuration"] == "SLBB" else short_leg
    if not (vertical and horizontal and t):
        return []
    if brace:
        if label["in_contact"]:
            return [("Ala saliente (ángulos en contacto)", "b/t", horizontal / t, 1, None)]
        return [("Ala espalda con espalda", "b/t", vertical / t, 1, None), ("Ala saliente", "b/t", horizontal / t, 1, None)]
    rows = [("Ala horizontal del ángulo doble", "b/t", horizontal / t, 8, None)]
    if not label["in_contact"]:
        rows.insert(0, ("Ala espalda con espalda (con separadores)", "b/t", vertical / t, 7, None))
    return rows


def _rectangular_hss_elements(case: SteelCase, section: Section, role: str, filled: bool) -> list[tuple]:
    """Walls of rectangular HSS: the walls of width B are the flanges and those of height H the webs (bending about x,
    eje 3); filled and box links have their own cases."""
    b, h = section.b_tdes_ratio, section.h_tdes_ratio
    if filled:
        case_no = 5 if role == "brace" else 17
        return [("Pared de ancho B (relleno)", "b/t", b, case_no, None), ("Pared de altura H (relleno)", "h/t", h, case_no, None)]
    if role == "brace":
        return [("Pared de ancho B", "b/t", b, 2, None), ("Pared de altura H", "h/t", h, 2, None)]
    if role == "link":
        exception = _link_exception(case, section, box=True)
        override = MODERATE if exception and exception["short"] else None
        return [("Ala del enlace cajón", "b/t", b, 14, None), ("Alma del enlace cajón", "h/t", h, 15, override)]
    return [("Ala (pared de ancho B)", "b/t", b, 12, None), ("Alma (pared de altura H)", "h/t", h, 13, None)]


def _elements(case: SteelCase, section: Section, role: str, system: str) -> list[tuple] | str:
    """(element, symbol, ratio, case of Table D1.1, ductility override or None); or why no element applies."""
    family = section.type.upper()
    composite = case.composite.kind if case.composite else None
    brace = role == "brace"
    if composite in {"encased", "wall", "c_wall", "coupling_beam"}:
        return f"{composite}: sus requisitos de ductilidad (D1.4b, H5, H7) no están en esta etapa."
    if family in {"W", "I_BUILT_UP", "CHANNEL"}:
        return _i_elements(case, section, role, system)
    if family == "SINGLE_ANGLE":
        legs = sorted((section.d or 0, section.b or 0), reverse=True)
        return [(name, "b/t", leg / section.t if section.t else None, 1 if brace else 7, None)
                for name, leg in (("Ala larga", legs[0]), ("Ala corta", legs[1]))]
    if family == "DOUBLE_ANGLE":
        return _double_angle_elements(section, brace)
    if family == "RECTANGULAR_HSS":
        return _rectangular_hss_elements(case, section, role, composite == "filled")
    if family == "CIRCULAR_HSS":
        case_no = (6 if brace else 18) if composite == "filled" else (3 if brace else 16)
        return [("Pared" + (" (relleno)" if composite == "filled" else ""), "D/t", section.d_t_ratio, case_no, None)]
    return "la sección no tiene elementos a compresión de la Tabla D1.1 (barra maciza)."


def _ductility_rows(case: SteelCase, section: Section, level: str, clause: str) -> list[dict]:
    c = case.classification
    assert c is not None
    words, symbol_level = _LEVEL_WORDS[level]
    material = case.material
    if material.Ry is None:
        return [_absent(f"Relaciones ancho-espesor de {words} (D1.1)", f"AISC 341-22 Tabla A3.2, {clause}", SIN_DATO,
                        "El material no declara Ry (columna Ry de Materiales.xlsx).")]
    elements = _elements(case, section, c.member_role, c.system)
    if isinstance(elements, str):
        return [_absent(f"Relaciones ancho-espesor de {words} (D1.1)", f"AISC 341-22 D1.1, {clause}", FALTA if ":" in elements
                        else NO_APLICA, elements)]
    Pr = -case.P * 1000 if case.P < 0 else 0.0          # compression only (user's decision of 2026-12-03); kN -> N
    Ca = eq.axial_ratio(Pr=Pr, Ry=material.Ry, Fy=material.Fy, Ag=section.area)
    rows = []
    for name, symbol, ratio, case_no, override in elements:
        own = override or level
        own_words, own_symbol = _LEVEL_WORDS[own]
        limit = eq.ductility_limit(case_no, own, E=material.E, Ry=material.Ry, Fy=material.Fy, Ca=Ca)
        provision = f"AISC 341-22 Tabla {limit['table']}, caso {case_no}, {clause}" + (", excepción de F3.5b" if override else "")
        description = f"{name}: {symbol}, {own_words}"
        if ratio is None:
            rows.append(_absent(description, provision, SIN_DATO, f"La sección no trae {symbol}."))
            continue
        extra = f"; Ca = {limit['Ca']:.3f}" if limit["Ca"] is not None else ""
        rows.append(_limit(description, ratio, f"≤ {own_symbol} = {limit['limit']:.3f}{extra}", provision, ratio <= limit["limit"],
                           limit["limit"]))
    return rows


def _slenderness(case: SteelCase, section: Section) -> float | None:
    """Governing Lc/r of the member: K·L/r about x (eje 3) and y (eje 2), and about z with the longer length for a single
    angle."""
    lengths, factors = case.lengths, case.factors
    if lengths is None:
        return None
    candidates = [(factors.Kx_3 * lengths.Lx_3, section.rx), (factors.Ky_2 * lengths.Ly_2, section.ry)]
    if section.type.upper() == "SINGLE_ANGLE":
        candidates.append((max(factors.Kx_3 * lengths.Lx_3, factors.Ky_2 * lengths.Ly_2), section.rz))
    values = [lc / r for lc, r in candidates if r]
    return max(values) if values else None


def _brace_rows(case: SteelCase, section: Section) -> list[dict]:
    c = case.classification
    assert c is not None
    rows = []
    configuration = c.brace_configuration
    if configuration == "K" and c.system in K_FORBIDDEN:
        rows.append(_limit("Configuración de la riostra", "K", "no se permite en K", f"AISC 341-22 {K_FORBIDDEN[c.system]}", False))
    if c.system == "OCBF" and configuration in {"V", "inverted_V"}:
        limit, text, provision = (eq.ocbf_brace_slenderness(E=case.material.E, Fy=case.material.Fy), "4·√(E/Fy)",
                                  "AISC 341-22 F1.5b, Ec. F1-1")
    elif c.system in {"SCBF", "C-SCBF"}:
        limit, text = eq.SCBF_BRACE_SLENDERNESS, "200"
        provision = "AISC 341-22 F2.5b(a)" + (" y H2.5b, r de la sección de acero" if c.system == "C-SCBF" else "")
    else:
        return rows
    ratio = _slenderness(case, section)
    if ratio is None:
        rows.append(_absent("Esbeltez de la riostra (Lc/r)", provision, SIN_DATO, "Faltan las longitudes o los radios de giro."))
    else:
        rows.append(_limit("Esbeltez de la riostra (Lc/r)", ratio, f"≤ {limit:.3f} ({text})", provision, ratio <= limit, limit))
    return rows


def _link_row(case: SteelCase, section: Section) -> list[dict]:
    """The link length against 1.6·Mp/Vp, which decides the exception of F3.5b (informative)."""
    box = section.type.upper() == "RECTANGULAR_HSS"
    exception = _link_exception(case, section, box=box)
    if exception is None:
        return [_absent("Longitud del enlace frente a 1.6·Mp/Vp", "AISC 341-22 F3.5b", SIN_DATO,
                        "Faltan datos de la sección del enlace (d, tf, tw, Z) para Mp y Vp.")]
    row = _limit("Longitud del enlace frente a 1.6·Mp/Vp (excepción de F3.5b)", exception["e"],
                 f"1.6·Mp/Vp = {exception['bound']:.1f} mm", "AISC 341-22 F3.5b, Ec. F3-2, F3-3, F3-8 y F3-9", True)
    row.update(binding=False, qualifier="enlace corto: aplica la excepción" if exception["short"] else "enlace largo: sin excepción",
               status=CUMPLE if exception["short"] else NO_CUMPLE)
    return [row]


def _beam_bracing_rows(case: SteelCase, section: Section) -> list[dict]:
    """D1.2a.1(c) or D1.2b: Lb = min(Ly_2, Lz_1) of the ultimate lengths against the maximum spacing (DS341-10). Both flanges
    braced, or point torsional bracing (D1.2a(a)), is the analyst's: Ly_2 marks the lateral braces and Lz_1 the torsional ones
    (DS341-11)."""
    designation = beam_bracing_designation(case)
    if designation is None:
        return []
    level, clause = designation[0], designation[1]
    words = _LEVEL_WORDS[level][0]
    provision = f"AISC 341-22 {'D1.2b' if level == HIGH else 'D1.2a.1(c), Ec. D1-2'}, {clause}"
    description = f"Separación de los arriostres de la viga (Lb), {words}"
    if case.composite is not None and case.composite.kind == "encased":
        return [_absent(description, "AISC 341-22 D1.2a.2, D1-3", FALTA,
                        "Vigas embebidas (sección transformada y Mpbe): siguiente etapa de la hoja de ruta.")]
    if section.type.upper() not in BRACED_SHAPES:
        return [_absent(description, provision, FALTA, "D1.2 está programado para vigas I y canales de acero.")]
    if case.lengths is None or not section.ry:
        return [_absent(description, provision, SIN_DATO, "Faltan lengths (Ly_2, Lz_1) o ry del perfil.")]
    Ry, Fy = case.material.Ry, case.material.Fy
    if Ry is None:
        return [_absent(description, provision, SIN_DATO, "El material no tiene Ry (Tabla A3.2).")]
    lb = min(case.lengths.Ly_2, case.lengths.Lz_1)
    spacing = eq.beam_bracing_spacing(level, ry=section.ry, E=case.material.E, Ry=Ry, Fy=Fy)
    limit = spacing["limit"]
    return [_limit(description + " = min(Ly_2, Lz_1)", lb, f"≤ {spacing['coefficient']}·ry·E/(Ry·Fy) = {limit:.1f} mm", provision,
                   lb <= limit, limit_value=limit)]


def seismic_requirements(case: SteelCase, section: Section) -> list[dict]:
    """The rows of AISC 341-22 for this member and load case; empty without classification or outside the ultimate and
    overstrength conditions."""
    c = case.classification
    if c is None or case.condition not in ("ultimate", "overstrength"):
        return []
    if c.seismic_level == "nsrs":
        return [_absent("Requisitos de AISC 341-22", "AISC 341-22", NO_APLICA,
                        "Miembro fuera del sistema de resistencia sísmica (NSRS): no se aplica AISC 341-22.")]
    if c.system in PENDING_SYSTEMS:
        return [_absent("Requisitos de miembros de AISC 341-22", f"AISC 341-22 {c.system}", FALTA,
                        "Los muros compuestos no están en esta etapa (hoja de ruta).")]
    designation = DESIGNATIONS.get(c.system, {}).get(c.member_role)
    rows: list[dict] = []
    if designation and c.member_role in {"truss_chord", "truss_web"} and not c.special_segment:
        rows.append(_absent("Relaciones ancho-espesor (D1.1)", "AISC 341-22 E4.5d", NO_APLICA,
                            "Miembro de STMF fuera del segmento especial."))
        designation = None
    if designation:
        rows += _ductility_rows(case, section, *designation)
        if c.member_role == "link" and section.type.upper() in {"W", "I_BUILT_UP", "RECTANGULAR_HSS"}:
            rows += _link_row(case, section)
    if c.member_role == "brace":
        rows += _brace_rows(case, section)
    rows += _beam_bracing_rows(case, section)
    if not rows:
        rows.append(_absent("Relaciones ancho-espesor y esbeltez (AISC 341-22)", "AISC 341-22 D1.1", NO_APLICA,
                            f"El sistema {c.system} no exige requisitos de ductilidad a un miembro de tipo {c.member_role}."))
    return rows
