"""The neutral document model of the report of one member."""
import re
from datetime import UTC, datetime
from typing import Any, NamedTuple

from ..domain.quantities import COST_ITEMS
from ..execution import overall_status
from ..models import Check, DesignResult, SteelCase
from .glossary import (
    EQUATION_OF,
    FIXED_LITERALS,
    FLEXURE_STATES,
    LIMIT_STATES,
    MEMBER_ROLES,
    MODE_NAMES,
    PARAMETERS,
    SECTION_PROPERTIES,
    SEISMIC_LEVELS,
    STATUS_TEXT,
    STIFFNESS_NAMES,
    SYSTEMS,
    fmt,
    parameter_label,
)

# Mode keys shown in the mode table; other scalar keys of a mode are listed as intermediate values.
_MODE_KEYS = {"limit_state", "provision", "axis", "Fe_equation", "Fe_mpa", "Fn_mpa", "Fn_equation",
              "Fy_over_Fe", "area_mm2", "Pn_equation", "area_basis", "effective_area", "Pn_kN", "available_kN",
              "e7_exempt"}
_SECTION_UNITS = {"area": "mm²", "ix": "mm⁴", "iy": "mm⁴", "iw": "mm⁴", "iz": "mm⁴", "j": "mm⁴", "cw": "mm⁶",
                  "sx": "mm³", "sy": "mm³", "zx": "mm³", "zy": "mm³", "sw_a": "mm³", "sw_b": "mm³", "sw_c": "mm³",
                  "sz_a": "mm³", "sz_b": "mm³", "sz_c": "mm³", "H": "–", "tan_alpha": "–"}
_ELEMENTS = {"flange": "ala", "web": "alma", "wall_b": "pared b", "wall_h": "pared h", "wall": "pared",
             "long_leg": "ala larga", "short_leg": "ala corta", "flange_legs": "alas horizontales",
             "web_legs": "alas verticales", "walls": "paredes paralelas al cortante", "bar": "barra",
             "flange_plus2": "ala de la cara +2", "flange_minus2": "ala de la cara −2"}


_AXIS_WORDS = {"x_3": "x (eje 3)", "y_2": "y (eje 2)"}
CHECK_TITLES = {"axial": None, "flexure_x_3": "Flexión respecto de x (eje 3)", "flexure_y_2": "Flexión respecto de y (eje 2)",
                "flexure_w": "Flexión respecto del eje principal w", "flexure_z": "Flexión respecto del eje principal z",
                "shear_y_2": "Cortante a lo largo de y, eje 2 (Vy_2)", "shear_x_3": "Cortante a lo largo de x, eje 3 (Vx_3)",
                "interaction": "Interacción de fuerzas combinadas", "anchor": "Anclaje de componente",
                "fire": "Incendio (Guía 38)"}


def _check_title(check) -> str:
    if check.id == "axial" and check.chapter == "I":
        return f"{'Tracción' if check.obligations and check.obligations[0].id == 'TY' else 'Compresión'} (Capítulo I)"
    if check.id == "axial":
        return "Compresión (Capítulo E)" if check.chapter == "E" else "Tracción (Capítulo D)"
    return f"{CHECK_TITLES[check.id]} (Capítulo {check.chapter})"


def _capacity_label(check) -> str:
    if check.chapter == "I":
        return {"kN": "φ·Rn", "kN·m": "φb·Mn"}[check.unit]
    return {"E": "φc·Pn", "D": "φt·Pn", "F": "φb·Mn", "G": "φv·Vn", "H": "1.0"}[check.chapter]


_DEMAND_SYMBOL = {"D": "P", "E": "|P|", "F": "|M|", "G": "|V|", "H": "H", "I": "Demanda"}


def _literal(key: str, mode: dict) -> str:
    """Literal of the reference document for one value of a limit state: fixed definition, else its provision and equation."""
    if key in FIXED_LITERALS:
        return FIXED_LITERALS[key]
    provision = str(mode.get("provision") or "–")
    equation = mode.get(EQUATION_OF.get(key, ""))
    return f"{provision}, Ec. {equation}" if equation else provision


_ELR_HEADERS = ["Parámetro", "Símbolo", "Valor", "Unidad", "Referencia normativa"]
# Results of a limit state, at the end of its table; raw N·mm and N values (Mn, Vn) are printed in kN·m and kN.
_RESULT_ORDER = ("Fe_mpa", "Fn_mpa", "stress_mpa", "area_mm2", "Pn_kN", "Mn_kNm", "Vn_kN", "phi_t", "phi_v",
                 "available_kN", "design_kNm")
_NOT_PARAMETERS = {"limit_state", "provision", "axis", "applies", "reason", "e7_exempt", "area_basis", "effective_area",
                   "equation", "Mn", "Vn"}


def _elr_table(mode: dict, skip: frozenset = frozenset(), literals: dict | None = None) -> dict:
    """Every value of one limit state: parameter, symbol, value, unit and the literal or equation of its document
    (literals: the literal of a value that its chapter defines elsewhere, e.g. the resistance factor of E1)."""
    keys = [k for k in mode if k not in skip and k not in _NOT_PARAMETERS and not k.endswith("_equation")]
    keys = [k for k in keys if k not in _RESULT_ORDER] + [k for k in _RESULT_ORDER if k in keys]
    rows = []
    for key in keys:
        value = mode[key]
        if isinstance(value, bool) or not isinstance(value, (int, float, str)) or (isinstance(value, str) and key not in PARAMETERS):
            continue
        name, symbol, unit = PARAMETERS.get(key, (key, "", "–"))
        literal = (literals or {}).get(key) or _literal(key, mode)
        if key == "area_mm2" and mode.get("area_basis"):
            symbol = str(mode["area_basis"])
            if symbol == "Ae" and mode.get("Ae_equation"):        # Ae = An·U of D3
                literal = f"D3, Ec. {mode['Ae_equation']}"
        rows.append([name, symbol or "–", value, unit, literal])
    return {"kind": "table", "headers": _ELR_HEADERS, "rows": rows}


NO_APLICA = "No aplica"
FALTA = "Falta implementación"
_ABSENT_TEXT = {"no_aplica": NO_APLICA, "falta_implementacion": FALTA, "sin_dato": "Sin dato"}
_STIFFNESS_UNITS = {"EA": (1e3, "kN"), "GA": (1e3, "kN"), "EI": (1e9, "kN·m²"), "GJ": (1e9, "kN·m²"), "ECw": (1e15, "kN·m⁴"),
                    "": (1.0, "–")}
_REQUIREMENT_TEXT = {
    "cumple": "CUMPLE",
    "no_cumple": "NO CUMPLE",
    "no_aplica": NO_APLICA,
    "falta_implementacion": FALTA,
    "sin_dato": "Sin dato",
}
_COMPLEMENTARY = ("anchor", "fire")


def _nested(blocks: list[dict]) -> list[dict]:
    """Headings of one check, one level below its numbered title."""
    return [{**b, "kind": "h3"} if b["kind"] == "h2" else b for b in blocks]


def _caption(text: str) -> dict:
    """A title without a number inside a review (classification, strength, obligations)."""
    return {"kind": "caption", "text": text}


def _check_parts(case: SteelCase, check, notes: list, limitations: list) -> tuple[list, list, list]:
    """One review as (blocks before its limit states, [(direction, [(ELR title, blocks)])], blocks after them)."""
    r = check.result
    if r is None:
        alerts: list[dict[str, Any]] = [{"kind": "alert", "text": f"{error.get('code')}: {error.get('message')}",
                                         "detail": str(error["details"]) if error.get("details") else None} for error in check.errors]
        return alerts + [{"kind": "p", "text": "Comprobación INCOMPLETA: no se informa ninguna resistencia supuesta."}], [], []
    fire = r.get("fire")
    pre: list[dict[str, Any]] = [{"kind": "kv", "items": [(
        "Propiedades a temperatura elevada (Apéndice 4, 4.2.3b)",
        f"T = {fmt(fire['T_C'])} °C; Fy(T) = {fmt(fire['Fy_T_mpa'])} MPa; E(T) = {fmt(fire['E_T_mpa'])} MPa")]}] if fire else []
    builder = {"E": _compression_parts, "D": _tension_parts, "G": _shear_parts, "I": _composite_parts}.get(check.chapter, _flexure_parts)
    groups: list = []
    post: list = []
    if check.chapter == "H":
        own = _interaction_blocks(case, check, r)
    else:
        own, groups, post = builder(case, check, r)
    post = list(post) + [_caption(f"Obligaciones del Capítulo {check.chapter} (comprobación independiente)"),
                         {"kind": "table", "headers": ["Obligación", "Disposición", "Atendida por"],
                          "rows": [[o.id, o.provision, o.satisfied_by or "NO ATENDIDA"] for o in check.obligations]}]
    post += [{"kind": "alert", "text": f"{e.get('code')}: {e.get('id', '')} {e.get('message', '')}".strip(), "detail": None}
             for e in check.errors]
    notes += [n for n in r["notes"] if n not in notes]
    limitations += [x for x in r["limitations"] if x not in limitations]
    return pre + own, groups, post


def _numbered_check(case: SteelCase, check, notes: list, limitations: list, number: str, *, directions: bool,
                    start: int = 1) -> tuple[list[dict], int]:
    """The review under its numbered title: directions at the next level and each ELR below (or the ELRs right below,
    when the title already names the direction). Returns the blocks and the number of the next ELR."""
    pre, groups, post = _check_parts(case, check, notes, limitations)
    blocks = list(pre)
    if directions:
        for d, (direction, elrs) in enumerate(groups, start=1):
            blocks.append({"kind": "h3", "text": f"{number}.{d} {direction}"})
            for n, (title, body) in enumerate(elrs, start=1):
                blocks += [{"kind": "h4", "text": f"{number}.{d}.{n} ELR #{n}: {title}"}, *body]
    else:
        n = start - 1
        for _, elrs in groups:
            for title, body in elrs:
                n += 1
                blocks += [{"kind": "h4", "text": f"{number}.{n} ELR #{n}: {title}"}, *body]
        start = n + 1
    return blocks + post, start


def _check_blocks(case: SteelCase, check, notes: list, limitations: list) -> list[dict]:
    """A review without numbers (chapter 11): its limit states one after the other."""
    pre, groups, post = _check_parts(case, check, notes, limitations)
    blocks = list(pre)
    for direction, elrs in groups:
        for n, (title, body) in enumerate(elrs, start=1):
            blocks += [{"kind": "h2", "text": f"ELR #{n}: {title}" + (f" ({direction.lower()})" if direction else "")}, *body]
    return blocks + post


class _Governing(NamedTuple):
    tag: str | None
    case: SteelCase
    result: DesignResult
    check: Check


_CONDITIONS = (("construction", "construcción"), ("ultimate", "últimas"), ("overstrength", "sobrerresistencia"),
               ("fire", "incendio"))
_CONDITION_TITLE = {"construcción": "Condiciones de construcción", "últimas": "Condiciones últimas",
                    "sobrerresistencia": "Condiciones últimas con sobrerresistencia", "incendio": "Condiciones de incendio"}
_CHECK_ORDER = ("flexure_x_3", "flexure_w", "flexure_y_2", "flexure_z", "shear_x_3", "shear_y_2", "interaction", "anchor", "fire")
_REQUIREMENT_RANK = {"sin_dato": 0, "no_cumple": 1, "falta_implementacion": 2, "cumple": 3, "no_aplica": 4}


def _governing(executions: list, check_id: str, *, condition: str, tension: bool | None = None) -> _Governing | None:
    """The load case of one review with the largest DCR; one that could not be calculated, or that fails, is never hidden."""
    found = []
    for tag, case, result in executions:
        check = result.check(check_id)
        if check and case.condition == condition and (tension is None or (case.P > 0) == tension):
            found.append(_Governing(tag, case, result, check))
    return max(found, key=lambda g: (g.check.ratio is None, g.check.status.value == "FAIL", g.check.ratio or 0.0), default=None)


def _all_governing(executions: list) -> list[tuple[str, _Governing]]:
    """Every review of the member, by condition."""
    out = []
    for condition, label in _CONDITIONS:
        found = [
            _governing(executions, "axial", condition=condition, tension=False),
            _governing(executions, "axial", condition=condition, tension=True),
        ]
        found += [_governing(executions, check_id, condition=condition) for check_id in _CHECK_ORDER]
        out += [(label, g) for g in found if g]
    return out


def _case_name(tag: str | None) -> str:
    return tag or "única"


def _axial_review(number, title, tension, executions, data, absent, notes, limitations) -> list[dict]:
    """The governing case of the axial force, in ultimate and in fire conditions."""
    blocks: list[dict[str, Any]] = [{"kind": "h1", "text": f"{number}. {title}"}]
    found = [
        (g, suffix)
        for g, suffix in (
            (_governing(executions, "axial", condition="ultimate", tension=tension), ""),
            (_governing(executions, "axial", condition="overstrength", tension=tension), ", con sobrerresistencia"),
            (_governing(executions, "axial", condition="fire", tension=tension), ", condiciones de incendio"),
        )
        if g
    ]
    if not found:
        return blocks + [{"kind": "p", "text": f"{NO_APLICA}: {absent}"}]
    for index, (governing, suffix) in enumerate(found, start=1):
        blocks.append(
            {
                "kind": "h2",
                "text": f"{number}.{index} {_check_title(governing.check)}{suffix}; case gobernante: {_case_name(governing.tag)}",
            }
        )
        given = data(governing.case)
        blocks += ([_caption("Datos de la revisión")] + given) if given else []
        blocks += _numbered_check(governing.case, governing.check, notes, limitations, f"{number}.{index}", directions=True)[0]
    return blocks


def _condition_chapter(number, title, axes, data, executions, notes, limitations) -> list[dict]:
    """Construction, ultimate and fire conditions, each one about the X and Y axes."""
    blocks: list[dict[str, Any]] = [{"kind": "h1", "text": f"{number}. {title}"}]
    for index, (condition, label) in enumerate(_CONDITIONS, start=1):
        blocks.append({"kind": "h2", "text": f"{number}.{index} {_CONDITION_TITLE[label]}"})
        for axis_index, (axis_label, check_ids, demand) in enumerate(axes, start=1):
            blocks.append({"kind": "h3", "text": f"{number}.{index}.{axis_index} {axis_label}"})
            found = [g for g in (_governing(executions, i, condition=condition) for i in check_ids) if g]
            if not found:
                blocks.append({"kind": "p", "text": f"{NO_APLICA}: ningún case en {_CONDITION_TITLE[label].lower()} tiene {demand}."})
            elr = 1
            for governing in found:
                blocks.append({"kind": "p", "text": f"{_check_title(governing.check)}; case gobernante: {_case_name(governing.tag)}."})
                given = data(governing)
                blocks += ([_caption("Datos de la revisión")] + given) if given else []
                more, elr = _numbered_check(governing.case, governing.check, notes, limitations,
                                            f"{number}.{index}.{axis_index}", directions=False, start=elr)
                blocks += more
    return blocks


def report_blocks(executions: list, option: str | None = None, source: str | None = None) -> list[dict]:
    """Neutral document model of the report of one member: executions are its (name, case, result), one per load case (Spanish).

    option names a design alternative (e.g. "Opción 1 de 3"); a verification has none. source tells where the load cases
    come from when they are not written in the input (e.g. an element of an ETABS table).
    """
    tag, case, result = next((e for e in executions if e[1].condition != "construction"), executions[0])
    results = [r for _, _, r in executions]
    governing = _all_governing(executions)
    chapters = sorted({g.check.chapter for _, g in governing})
    action = " + ".join(dict.fromkeys(_check_title(g.check).split(" (")[0].lower() for _, g in governing))
    ratios = [r.ratio for r in results if r.ratio is not None]
    ratio = max(ratios) if ratios else None
    simple_method = "; Apéndice 4, 4.2.4d" if any(r.fire and r.fire["simple_method"] for r in results) else ""
    blocks: list[dict[str, Any]] = [
        {
            "kind": "title",
            "member": result.section,
            "case": None,
            "status": overall_status(results).value,
            "action": action,
            "meta": [
                ("Norma", f"ANSI/AISC 360-22, Capítulo{'s' if len(chapters) > 1 else ''} {', '.join(chapters)}{simple_method}"),
                ("Método", "LRFD"),
                ("Cases de carga", str(len(executions))),
                ("Fecha", f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC"),
                ("Programa", "StructureLab_HFS"),
                *_classification_meta(case),
                *([("Diseño", option)] if option else []),
                *([("Solicitaciones", source)] if source else []),
            ],
            "ratio": ratio,
        }
    ]
    cards = []
    for label, g in governing:
        c = g.check
        prefix = "" if label == "últimas" else f"{label.capitalize()}, "
        dcr = f"DCR={c.ratio:.3f}" if c.ratio is not None else "DCR no calculado"
        if c.unit == "–":
            name = "Interacción" if c.id == "interaction" else CHECK_TITLES[c.id]
            cards.append((f"{prefix}{name} ({c.result['governing_equation'] if c.result else c.chapter}):", [dcr]))
        else:
            strength = [f"{_capacity_label(c)}={fmt(c.capacity)} {c.unit}"] if c.capacity is not None else []
            cards.append((f"{prefix}{_check_title(c).split(' (')[0]}:", strength + [dcr]))
    cards += _quantity_card(result.quantities)
    if cards:
        blocks.append({"kind": "summary", "items": cards})
    notes: list[str] = []
    limitations: list[str] = []
    blocks += _material_blocks(case, result)
    blocks += _temperature_blocks(executions)
    blocks += _geometry_blocks(case, result, tag, executions)
    blocks += _demand_blocks(executions)
    blocks += _requirement_blocks(executions)
    blocks += _seismic_blocks(executions)
    blocks += _service_blocks(result, governing)
    blocks += _axial_review(7, "Revisión de capacidad a carga de compresión", False, executions, _compression_data,
                            "ningún case tiene carga de compresión (P < 0).", notes, limitations)
    blocks += _axial_review(8, "Revisión de capacidad a carga de tracción", True, executions, _tension_data,
                            "ningún case tiene carga de tracción (P > 0).", notes, limitations)
    blocks += _condition_chapter(9, "Revisión de capacidad a fuerza cortante", (
        ("A lo largo de x, eje 3 (Vx_3)", ("shear_x_3",), "Vx_3"), ("A lo largo de y, eje 2 (Vy_2)", ("shear_y_2",), "Vy_2")),
        lambda g: _shear_data(g.case), executions, notes, limitations)
    blocks += _condition_chapter(
        10,
        "Revisión de capacidad a momento flector",
        (
            ("Respecto de x, eje 3 (Mx_3; en ángulos simples, eje principal w)", ("flexure_x_3", "flexure_w"), "Mx_3"),
            ("Respecto de y, eje 2 (My_2; en ángulos simples, eje principal z)", ("flexure_y_2", "flexure_z"), "My_2"),
        ),
        lambda g: _flexure_data(g.case, g.check),
        executions,
        notes,
        limitations,
    )
    blocks += _bracing_blocks(next((r.bracing for _, _, r in executions if r.bracing), None))
    blocks += [{"kind": "h1", "text": "12. Revisión de capacidad a momento torsional"},
               {"kind": "p", "text": f"{FALTA}: la entrada no admite momento torsional y la sección H3 no está programada."}]
    blocks += _quantity_blocks(result.quantities)
    blocks += _dcr_blocks(executions, governing, ratio, notes, limitations)
    return [_with_references(block) for block in blocks]


_BRACE_TYPES = {"panel": "Arriostramiento de panel", "point": "Arriostramiento puntual"}
_BRACE_SECTIONS = {"6.2": "6.2, columna", "6.3": "6.3, viga", "6.4": "6.4, viga-columna", "6.3.2a": "6.3.2a, torsional"}


def _ap6(equation: str) -> str:
    return f"AISC 360-22 Ap. 6, Ec. {equation}"


def _brace_rows(row: dict, kind: str) -> list[list]:
    """The governing brace of one bracing type: where, with which demands, and the required strength and stiffness."""
    panel = kind == "panel"
    rows: list[list] = [["Combinación gobernante", "–", row["combination"], "–", "Tablas de ETABS"],
                        ["Posición del arriostre desde la estación 0" if not panel else "Fin del panel desde la estación 0",
                         "x", row["x_mm"], "mm", "AISC 360-22 Ap. 6.1 (DA6-1)"],
                        ["Tramo considerado", "–", f"{fmt(row['start_mm'])}–{fmt(row['end_mm'])} mm", "–",
                         "AISC 360-22 Ap. 6.2, 6.3 (DA6-3)"]]
    if row.get("Pr_kN"):
        rows.append(["Resistencia axial requerida en compresión", "Pr", row["Pr_kN"], "kN", "AISC 360-22 Ap. 6.2 (tablas de ETABS)"])
    if row.get("Mr_kNm"):
        rows.append(["Resistencia a flexión requerida", "Mr", row["Mr_kNm"], "kN·m", "AISC 360-22 Ap. 6.3"])
    if row.get("Cd"):
        rows.append(["Factor de doble curvatura", "Cd", row["Cd"], "–", "AISC 360-22 Ap. 6.3.1a"])
    rows.append(["Longitud no arriostrada", "Lbr", row["Lbr_mm"], "mm", "AISC 360-22 Ap. 6 (longitudes últimas)"])
    if row.get("Lbr_axial_mm") and row["Lbr_axial_mm"] > row["Lbr_mm"] + 1e-6:
        rows.append(["Lbr usada para Pr (máxima longitud que desarrolla Pr)", "Lbr", row["Lbr_axial_mm"], "mm",
                     "AISC 360-22 Ap. 6.2.2"])
    if row.get("Lbr_flexure_mm") and row["Lbr_flexure_mm"] > row["Lbr_mm"] + 1e-6:
        rows.append(["Lbr usada para Mr (máxima longitud que desarrolla Mr, Cb = 1)", "Lbr", row["Lbr_flexure_mm"], "mm",
                     "AISC 360-22 Ap. 6.3.1b"])
    equations = row["equations"]
    if row["section"] == "6.3.2a":
        rows += [["Mr/Cb mayor de los tramos adyacentes", "Mr/Cb", row["Mr_Cb_kNm"], "kN·m", "AISC 360-22 Ap. 6.3.2a"],
                 ["Puntos arriostrados en la luz", "n", row["n"], "–", "AISC 360-22 Ap. 6.3.2a (n = L/Lz_1 − 1)"],
                 ["Longitud de la luz", "L", row["L_mm"], "mm", "quantities.fabricated_length"],
                 ["Momento de inercia efectivo fuera del plano", "Iyeff", row["Iyeff_mm4"], "mm⁴", "AISC 360-22 Ap. 6.3.2a"],
                 ["Resistencia a flexión requerida del arriostre", "Mbr", row["strength"], "kN·m", _ap6("A-6-9")],
                 ["Rigidez requerida del sistema de arriostramiento", "βT", row["beta_T"], "kN·m/rad", _ap6("A-6-11a")],
                 ["Rigidez a la distorsión del alma", "βsec", row["beta_sec"], "kN·m/rad", _ap6("A-6-12")]]
        if row["effective"]:
            rows.append(["Rigidez a flexión requerida del arriostre", "βbr", row["stiffness"], "kN·m/rad", _ap6("A-6-10")])
        else:
            rows.append(["Rigidez a flexión requerida del arriostre", "βbr", "βsec ≤ βT: arriostramiento torsional no efectivo",
                         "–", "AISC 360-22 Ap. 6, Ec. A-6-10, User Note"])
        return rows
    strength_name = "Resistencia a cortante requerida del sistema" if panel else "Resistencia requerida del arriostre"
    stiffness_name = "Rigidez a cortante requerida del sistema" if panel else "Rigidez requerida del arriostre"
    strength_eq = " + ".join(e for e in equations if e in {"A-6-1", "A-6-3", "A-6-5", "A-6-7"})
    stiffness_eq = " + ".join(e for e in equations if e not in {"A-6-1", "A-6-3", "A-6-5", "A-6-7"})
    rows += [[strength_name, "Vbr" if panel else "Pbr", row["strength"], "kN", _ap6(strength_eq)],
             [stiffness_name, "βbr", row["stiffness"], "kN/mm", _ap6(stiffness_eq) + " (φ = 0.75)"]]
    return rows


def _brace_type_blocks(number: str, kind: str, entry: dict, torsional: bool) -> list[dict]:
    title = "Arriostramiento torsional puntual" if torsional else _BRACE_TYPES[kind]
    blocks: list[dict[str, Any]] = [{"kind": "h4", "text": f"{number} {title}"}]
    if entry["status"] != "calculado":
        return blocks + [{"kind": "p", "text": f"{_ABSENT_TEXT.get(entry['status'], NO_APLICA)}: {entry['reason']}"}]
    strength, stiffness = entry["strength"], entry["stiffness"]
    pairs = [("Resistencia", strength)] if strength is stiffness else [("Resistencia gobernante", strength),
                                                                       ("Rigidez gobernante", stiffness)]
    for caption, row in pairs:
        section = _BRACE_SECTIONS[row["section"]]
        blocks += [_caption(f"{caption}: Apéndice 6, sección {section}"),
                   {"kind": "table", "headers": _ELR_HEADERS, "rows": _brace_rows(row, kind)}]
    return blocks


def _bracing_blocks(bracing: dict | None) -> list[dict]:
    """Chapter 11: Appendix 6 of AISC 360-22, the required strength and stiffness of the braces of the member."""
    blocks: list[dict[str, Any]] = [{"kind": "h1", "text": "11. Arriostramientos (AISC 360-22, Apéndice 6)"}]
    if not bracing or bracing["status"] != "calculado":
        reason = bracing["reason"] if bracing else "sin datos del miembro."
        return blocks + [{"kind": "p", "text": f"{_ABSENT_TEXT.get(bracing['status'] if bracing else '', NO_APLICA)}: {reason}"}]
    lengths = bracing["lengths"]
    blocks.append({"kind": "p", "text": (
        f"Longitud fabricada L = {fmt(bracing['L_mm'])} mm; longitudes últimas Lx_3 = {fmt(lengths['Lx_3'])}, Ly_2 = "
        f"{fmt(lengths['Ly_2'])} y Lz_1 = {fmt(lengths['Lz_1'])} mm. Hay arriostres en una dirección cuando su longitud es menor que "
        "L, uno cada Lbr desde la estación 0 (DA6-1). Pr y Mr salen de las estaciones de ETABS de los tramos de cada arriostre, "
        "en las combinaciones últimas y de sobrerresistencia (DA6-3); solo compresión: 6.2, solo flexión: 6.3, ambas: 6.4 "
        "(DA6-2). Valores para diseñar los arriostres y sus conexiones: no cambian el estado del miembro.")})
    if bracing.get("seismic_Mr_kNm"):
        blocks.append({"kind": "p", "text": (
            f"Viga arriostrada por AISC 341-22 D1.2: Mr = Ry·Fy·Z = {fmt(bracing['seismic_Mr_kNm'])} kN·m (Ec. D1-1), con Cd = 1 y "
            "Cb = 1, en lugar del Mr del análisis.")})
    for index, direction in enumerate(bracing["directions"], start=1):
        blocks.append({"kind": "h2", "text": f"11.{index} {direction['title']}"})
        if direction["status"] != "calculado":
            blocks.append({"kind": "p", "text": f"{NO_APLICA}: {direction['reason']}"})
            continue
        positions = ", ".join(fmt(x) for x in direction["positions_mm"])
        blocks.append({"kind": "p", "text": f"Lbr = {direction['axis']} = {fmt(direction['Lbr_mm'])} mm; arriostres en x = "
                                            f"{positions} mm."})
        for sub_index, (kind, entry) in enumerate(direction["types"].items(), start=1):
            blocks += _brace_type_blocks(f"11.{index}.{sub_index}", kind, entry, direction["id"] == "torsional")
    hinge = bracing.get("hinge")
    if hinge:
        blocks.append({"kind": "h2", "text": f"11.{len(bracing['directions']) + 1} Arriostres junto a las rótulas plásticas "
                                             "(AISC 341-22 D1.2c)"})
        if hinge["status"] != "calculado":
            blocks.append({"kind": "p", "text": f"Sin dato: {hinge['reason']}"})
        else:
            blocks += [{"kind": "p", "text": f"Exigidos por AISC 341-22 {hinge['clause']}; su ubicación sale de la conexión "
                                             "(ANSI/AISC 358) y es del analista. La rigidez es la del Apéndice 6 con Mr = Ry·Fy·Z."},
                       {"kind": "table", "headers": _ELR_HEADERS, "rows": [
                           ["Resistencia a flexión esperada", "Mr", hinge["Mr_kNm"], "kN·m", "AISC 341-22 D1.2c, Ec. D1-6"],
                           ["Distancia entre centroides de las alas", "ho", hinge["ho_mm"], "mm", "Catálogo"],
                           ["Resistencia requerida del arriostre lateral de cada ala", "Pr", hinge["Pr_kN"], "kN",
                            "AISC 341-22 D1.2c, Ec. D1-4"],
                           ["Resistencia requerida del arriostre torsional", "Mr", hinge["Mr_torsional_kNm"], "kN·m",
                            "AISC 341-22 D1.2c, Ec. D1-5"]]}]
    return blocks


def _classification_meta(case: SteelCase) -> list[tuple[str, str]]:
    """What the member is and its seismic system; reported only (AISC 341 criteria are not programmed)."""
    c = case.classification
    if c is None:
        return []
    return [("Clasificación", f"{MEMBER_ROLES[c.member_role].capitalize()}; {c.system}, {SYSTEMS[c.system]}; "
                              f"nivel sísmico {SEISMIC_LEVELS[c.seismic_level]}")]


def _quantity_card(q: dict | None) -> list[tuple[str, list[str]]]:
    """First page: the cost of the member, with its weight and surface area, next to the DCRs."""
    if not q or q.get("weight_kg") is None or q.get("area_m2") is None:
        return []
    amounts = [f"Peso={fmt(q['weight_kg'])} kg", f"Área superficial={fmt(q['area_m2'])} m²"]
    if q.get("total") is None:
        return [("Peso y área del perfil:", amounts + ["costo no declarado"])]
    return [("Costo del perfil:", [f"{_money(q['total'])} {q['currency']}"] + amounts)]


def _money(value: float) -> str:
    """Costs with thousands separators and two decimals, whatever the currency."""
    return f"{value:,.2f}"


def _quantity_blocks(q: dict | None) -> list[dict]:
    """12: weight, surface area and cost of the member; office data, not AISC 360-22, that never change the status."""
    blocks: list[dict[str, Any]] = [
        {"kind": "h1", "text": "13. Peso, área superficial y costo del perfil"},
        {"kind": "p", "text": "Datos de oficina, no de la norma: no cambian el estado. Área superficial = PB·L, sin los extremos."},
    ]
    if q is None:
        return blocks + [{"kind": "p", "text": f"{NO_APLICA}: sin datos del perfil."}]
    if q["steel_only"]:
        blocks.append({"kind": "p", "text": "Solo el perfil de acero: no incluye concreto, barras ni conectores."})
    blocks += [{"kind": "alert", "text": f"Advertencia: {warning}"} for warning in q.get("warnings", [])]

    def value(number, missing):
        return number if number is not None else missing

    absent = "no disponible en el catálogo" if q["source"].startswith("catálogo") else "no declarado (quantities)"
    no_length = "no declarada (quantities.fabricated_length)"
    rows = [
        ["Peso por metro (W)", value(q["weight_per_m"], absent), "kg/m", q["source"]],
        ["Perímetro a pintar (PB)", value(q["perimeter_mm"], absent), "mm", q["source"]],
        ["Área superficial por metro (PB/1000)", value(q["surface_per_m"], absent), "m²/m", "calculado"],
        ["Longitud del miembro (L)", value(q.get("length_mm"), no_length), "mm", "quantities.fabricated_length"],
        ["Peso del perfil (W·L/1000)", value(q.get("weight_kg"), "–"), "kg", "calculado"],
        ["Área superficial (PB·L/10⁶)", value(q.get("area_m2"), "–"), "m²", "calculado"],
    ]
    blocks += [{"kind": "h2", "text": "13.1 Peso y área superficial"},
               {"kind": "table", "headers": ["Concepto", "Valor", "Unidad", "Origen"], "rows": rows},
               {"kind": "h2", "text": "13.2 Costo"}]
    if q.get("total") is None:
        reason = "declare quantities.fabricated_length y cost" if q.get("length_mm") is None else "declare cost"
        return blocks + [{"kind": "p", "text": f"Costo no declarado: {reason}."}]
    currency = q["currency"]
    amounts = {"kg": q["weight_kg"], "m²": q["area_m2"]}
    cost_rows: list[list[Any]] = [
        [title, f"{fmt(amounts[unit])} {unit}", f"{_money(q['unit_costs'][price])} {currency}/{unit}", _money(q["costs"][key])]
        for key, title, price, unit in COST_ITEMS]
    cost_rows.append(["Costo total del perfil", "", "", _money(q["total"])])
    return blocks + [{"kind": "table", "headers": ["Concepto", "Cantidad", "Costo unitario", f"Costo ({currency})"],
                      "rows": cost_rows, "highlight": len(cost_rows) - 1}]


_REFERENCE_HEADERS = {
    "Referencia normativa": "Referencia normativa",
    "Literal": "Referencia literal",
    "Disposición": "Referencia literal",
    "Literal u observación": "Referencia literal u observación",
}
_GUIDES = (
    ("Guía 38", "AISC Design Guide 38"),
    ("Guía 6", "AISC Design Guide 6"),
    ("DG38", "AISC Design Guide 38"),
    ("DG6", "AISC Design Guide 6"),
)
_STANDARD_TOKEN = re.compile(
    r"(?<![\w.-])(Commentary\b|Apéndice\b|Capítulo [A-N]\b|Nota de\b|Tabla\b|"
    r"[A-N]\d+(?:\.\d+)*(?:[a-z](?![a-z]))?(?:\([a-z0-9]+\))*(?![\w-]))"
)


def _reference(text: str) -> str:
    """Each literal with its document: AISC 360-22 unless the literal names another one."""
    parts = []
    for part in text.split("; "):
        for short, full in _GUIDES:
            part = part.replace(short, full)
        if "AISC" not in part:
            part = _STANDARD_TOKEN.sub(lambda m: f"AISC 360-22 {m[1]}", part, count=1)
        parts.append(part)
    return "; ".join(parts)


def _with_references(block: dict) -> dict:
    if block["kind"] != "table":
        return block
    columns = [i for i, header in enumerate(block["headers"]) if header in _REFERENCE_HEADERS]
    if not columns:
        return block
    rows = [[_reference(cell) if i in columns and isinstance(cell, str) else cell for i, cell in enumerate(row)] for row in block["rows"]]
    return {**block, "headers": [_REFERENCE_HEADERS.get(h, h) for h in block["headers"]], "rows": rows}


def _property_table(rows: list) -> dict:
    return {"kind": "table", "headers": ["Propiedad", "Valor", "Unidad", "Literal"], "rows": rows}


def _material_blocks(case: SteelCase, result: DesignResult) -> list[dict]:
    mat, st = case.material, result.stiffness
    composite = case.composite
    blocks: list[dict[str, Any]] = [
        {"kind": "h1", "text": "1. Propiedades mecánicas de los materiales"},
        {"kind": "h2", "text": "1.1 Acero estructural"},
    ]
    origin = "Catálogo Materiales.xlsx" if mat.name else "Dato del usuario"
    rows: list[list[Any]] = [["Material", mat.name, "–", origin]] if mat.name else []
    rows += [["Esfuerzo de fluencia mínimo especificado (Fy)", mat.Fy, "MPa", origin],
             ["Resistencia a tracción mínima especificada (Fu)", mat.Fu if mat.Fu else "no indicado", "MPa", origin],
             ["Módulo de elasticidad del acero (Es)", st.get("Es_mpa", mat.E), "MPa", "I2.1b" if composite else "E3"]]
    if st.get("Gs_mpa"):
        rows.append(["Módulo de cortante del acero (Gs)", st["Gs_mpa"], "MPa", "I1.5(e)" if composite else "E4"])
    blocks.append(_property_table(rows))
    blocks.append({"kind": "h2", "text": "1.2 Concreto estructural"})
    if composite:
        concrete = composite.concrete
        rows = [["Resistencia a compresión especificada (f'c)", concrete.fc, "MPa", "Dato del usuario; límites en I1.3(a)"],
                ["Peso unitario del concreto (wc)", concrete.wc, "kg/m³", "Dato del usuario; rango en I2.1b"],
                ["Concreto liviano", concrete.lightweight, "–", "Dato del usuario; I1.3(a)"]]
        if st.get("Ec_mpa"):
            rows += [["Módulo de elasticidad del concreto (Ec)", st["Ec_mpa"], "MPa", "I2.1b"],
                     ["Módulo de cortante del concreto (Gc = 0.4·Ec)", st["Gc_mpa"], "MPa", "I1.5(e)"]]
        blocks.append(_property_table(rows))
    else:
        blocks.append({"kind": "p", "text": f"{NO_APLICA}: miembro sin concreto."})
    blocks.append({"kind": "h2", "text": "1.3 Acero de refuerzo"})
    bars = composite and (composite.encased or composite.filled)
    if bars:
        literal = "I1.3(c)"
        blocks.append(_property_table([
            ["Esfuerzo de fluencia de las barras (Fysr)", bars.Fysr, "MPa", f"Dato del usuario; límite en {literal}"],
            ["Número de barras longitudinales", len(bars.bars), "–", "Dato del usuario"],
            ["Área total de barras longitudinales (Asr)", sum(b.area for b in bars.bars), "mm²", "Dato del usuario"],
            ["Diámetro del refuerzo transversal (db)", bars.transverse.db, "mm", "Dato del usuario"],
            ["Separación del refuerzo transversal (s)", bars.transverse.spacing, "mm", "Dato del usuario"]]))
    else:
        blocks.append({"kind": "p", "text": f"{NO_APLICA}: miembro sin barras de refuerzo."})
    return blocks


def _temperature_blocks(executions: list) -> list[dict]:
    """1.4: the temperatures of each fire case, data of the user, with their retention factors (Appendix 4, 4.2.3b)."""
    blocks: list[dict[str, Any]] = [{"kind": "h2", "text": "1.4 Propiedades a temperatura elevada"}]
    fires = [(tag, r.fire) for tag, _, r in executions if r.fire]
    if not fires:
        return blocks + [{"kind": "p", "text": f"{NO_APLICA}: ningún case de incendio."}]
    steel, concrete, bars = [], [], []
    for tag, fire in fires:
        s = fire["steel"]
        steel.append(
            [
                _case_name(tag),
                fire["T_C"],
                s["kE"],
                s["kp"],
                s["ky"],
                s["Fy_T_mpa"],
                s["Fu_T_mpa"] if s["Fu_T_mpa"] else "no indicado",
                s["E_T_mpa"],
                s["G_T_mpa"],
                "Tabla A-4.2.1",
            ]
            if s
            else [_case_name(tag), fire["T_C"]] + ["sin efecto"] * 7 + ["Apéndice 4, 4.2.4d"]
        )
        concrete += [[_case_name(tag), c["zone"], c["T_C"], c["kc"], c["kEc"], c["fc_T_mpa"], "Tabla A-4.2.2"] for c in fire["concrete"]]
        if fire["bars"]:
            bars.append([_case_name(tag), fire["bars"]["T_C"], fire["bars"]["kE"], fire["bars"]["ky"], "Tabla A-4.2.1"])
    blocks.append(
        {
            "kind": "p",
            "text": "Temperaturas del análisis térmico del usuario (Apéndice 4, 4.2.2). Con T del acero ≤ 200 °C las "
            "resistencias no consideran la temperatura (4.2.4d).",
        }
    )
    blocks.append(
        {
            "kind": "table",
            "headers": ["Case", "T del acero (°C)", "kE", "kp", "ky", "Fy(T) (MPa)", "Fu(T) (MPa)", "E(T) (MPa)", "G(T) (MPa)", "Literal"],
            "rows": steel,
        }
    )
    if concrete:
        blocks.append(
            {"kind": "table", "headers": ["Case", "Zona", "T del concreto (°C)", "kc", "kEc", "f'c(T) (MPa)", "Literal"], "rows": concrete}
        )
    if bars:
        blocks.append({"kind": "table", "headers": ["Case", "T de las barras (°C)", "kE", "ky", "Literal"], "rows": bars})
    return blocks


def _stiffness_table(rows: list[dict]) -> dict:
    out = []
    for row in rows:
        if row["status"] == "calculada":
            scale, unit = _STIFFNESS_UNITS[row["dimension"]]
            out.append([f"{STIFFNESS_NAMES[row['symbol']]} ({row['symbol']})", row["value"] / scale, unit, row["source"]])
        else:
            out.append([f"{STIFFNESS_NAMES[row['symbol']]} ({row['symbol']})", _ABSENT_TEXT[row["status"]], "–", row["reason"]])
    return {"kind": "table", "headers": ["Rigidez", "Valor", "Unidad", "Literal u observación"], "rows": out}


def _lengths_table(executions: list) -> dict | None:
    rows: dict = {}
    for _, case, _ in executions:
        if case.lengths:
            name = "construcción" if case.condition == "construction" else "últimas, sobrerresistencia e incendio"
            rows[(name, case.lengths.Lx_3, case.lengths.Ly_2, case.lengths.Lz_1)] = None
    return {"kind": "table", "headers": ["Condición", "Lx_3: no arriostrada respecto de x, eje 3 (mm)",
                                         "Ly_2: no arriostrada respecto de y, eje 2 (mm)",
                                         "Lz_1: no arriostrada para torsión, eje 1 (mm)"],
            "rows": [list(k) for k in rows]} if rows else None


def _geometry_blocks(case: SteelCase, result: DesignResult, tag: str | None, executions: list) -> list[dict]:
    source = result.section_data.get("source") or {}
    origin = (f"catálogo {source.get('sheet')} fila {source.get('row')} (sha256 {source.get('sha256', '')[:12]})"
              if source else "sección definida en la entrada")
    items = [("Perfil", f"{result.section} ({result.family})"), ("Origen", origin)]
    st = result.stiffness
    if case.composite:
        items.append(("Miembro compuesto", case.composite.kind))
    blocks: list[dict[str, Any]] = [
        {"kind": "h1", "text": "2. Propiedades geométricas"},
        {"kind": "h2", "text": "2.1 Geometría"},
        {"kind": "kv", "items": items},
        {
            "kind": "table",
            "headers": ["Propiedad", "Valor", "Unidad", "Fuente"],
            "rows": [
                [
                    "{} ({})".format(*SECTION_PROPERTIES[k]),
                    v,
                    _SECTION_UNITS.get(k, "–" if k.endswith("ratio") else "mm"),
                    "Catálogo" if source else "Entrada",
                ]
                for k, v in result.section_data.items()
                if k not in {"name", "type", "source", "weight", "perimeter", "available"}   # quantities: chapter 12
            ],
        },
    ]
    if case.composite and st.get("geometry"):
        provision = {"filled": "I2.2b", "encased": "I2.1b", "wall": "I1.5(e)", "c_wall": "I1.5(e)"}.get(case.composite.kind, "–")
        blocks.append({"kind": "table", "headers": ["Propiedad", "Valor", "Unidad", "Literal"], "rows": [
            [parameter_label(k), v, PARAMETERS[k][2], provision] for k, v in st["geometry"].items()]})
    lengths = _lengths_table(executions)
    if lengths:
        blocks.append(lengths)
    blocks.append({"kind": "h2", "text": "2.2 Rigideces elásticas"})
    if "error" in st:
        blocks.append({"kind": "alert", "text": f"No calculadas: {st['error']}", "detail": None})
    else:
        if case.composite:
            blocks.append(
                {
                    "kind": "p",
                    "text": "AISC Design Guide 6, sección 2.8 (deriva y servicio): no es norma y no interviene "
                    f"en la resistencia. P = |P| del case {_case_name(tag)} si es compresión; en otro caso P = 0.",
                }
            )
        blocks.append(_stiffness_table(st["elastic"]))
    blocks.append({"kind": "h2", "text": "2.3 Rigideces efectivas"})
    if "error" in st:
        blocks.append({"kind": "alert", "text": f"No calculadas: {st['error']}", "detail": None})
    else:
        blocks.append({"kind": "p", "text": "I1.5, rigideces nominales para el cálculo de resistencias requeridas." if case.composite
                                            else "En miembros no compuestos, las rigideces efectivas son iguales a las elásticas (2.2)."})
        blocks.append(_stiffness_table(st["effective"]))
    blocks.append({"kind": "h2", "text": "2.4 Rigideces para método directo: rigideces efectivas (análisis de estabilidad, DAM)"})
    if "error" in st:
        blocks.append({"kind": "alert", "text": f"No calculadas: {st['error']}", "detail": None})
    else:
        blocks.append(
            {
                "kind": "p",
                "text": "Rigideces reducidas para un análisis por el método directo (C2.3 e I1.5). El programa no hace ese análisis: "
                "deben usarse en el modelo. "
                + (
                    "En miembros compuestos, τb es el valor indicado por el usuario."
                    if case.composite
                    else "En miembros no compuestos, τb es siempre 1.0."
                ),
            }
        )
        if not case.composite or case.P > 0:
            blocks.append(
                {
                    "kind": "p",
                    "text": "C2.3(c): se permite τb = 1.0 aunque Pr/Pns > 0.5, si se aplica una carga ficticia de 0.001·Yi en todos los "
                    "niveles y en todas las combinaciones. El programa no evalúa Pr/Pns ni aplica esa carga: es parte del modelo.",
                }
            )
        blocks.append(_stiffness_table(st["direct_analysis"]))
    return blocks


def _requirement_table(rows: list[dict]) -> dict:
    out = []
    for row in rows:
        if row["status"] in {"cumple", "no_cumple"}:
            text = _REQUIREMENT_TEXT[row["status"]] + ("" if row["binding"] else f" ({row['qualifier']})")
            out.append(
                [row["description"], "–" if row["value"] is None else row["value"], row["limit"] or "ver requisito", row["provision"], text]
            )
        else:
            out.append([row["description"], "–", row["reason"], row["provision"], _REQUIREMENT_TEXT[row["status"]]])
    return {"kind": "table", "headers": ["Requisito", "Valor", "Límite u observación", "Literal", "Resultado"], "rows": out}


def _merged_requirements(executions: list, group: str) -> list[dict]:
    """Each requirement once, as its least favorable load case leaves it; construction cases have the steel section alone."""
    rows: dict = {}
    for _, case, result in executions:
        for row in result.requirements.get(group, []) if case.condition != "construction" else []:
            key = (row["description"], row["provision"])
            if key not in rows or _REQUIREMENT_RANK[row["status"]] < _REQUIREMENT_RANK[rows[key]["status"]]:
                rows[key] = row
    return list(rows.values())


def _requirement_blocks(executions: list) -> list[dict]:
    return [
        {"kind": "h1", "text": "4. Revisión de requerimientos técnicos"},
        {"kind": "h2", "text": "4.1 Propiedades mecánicas de los materiales"},
        _requirement_table(_merged_requirements(executions, "materials")),
        {"kind": "h2", "text": "4.2 Propiedades geométricas"},
        _requirement_table(_merged_requirements(executions, "geometry")),
    ]


def _seismic_blocks(executions: list) -> list[dict]:
    """Chapter 5, AISC 341-22: the declared classification, the width-to-thickness ratios of D1.1 and the other member
    requirements, each row as its least favorable ultimate or overstrength load case leaves it."""
    case = next((c for _, c, _ in executions if c.classification is not None), None)
    rows = _merged_requirements(executions, "seismic")
    ratios = [r for r in rows if "Tabla D1.1" in r["provision"]]
    others = [r for r in rows if "Tabla D1.1" not in r["provision"]]
    blocks: list[dict[str, Any]] = [{"kind": "h1", "text": "5. Revisión sísmica (AISC 341-22)"},
                                    {"kind": "h2", "text": "5.1 Clasificación del miembro"}]
    if case is None or case.classification.seismic_level == "nsrs":
        reason = ("la entrada no declara classification" if case is None else
                  f"{_classification_meta(case)[0][1]}. El miembro está fuera del sistema de resistencia sísmica")
        return blocks + [{"kind": "p", "text": f"{NO_APLICA}: {reason}."},
                         {"kind": "h2", "text": "5.2 Relaciones ancho-espesor (D1.1, Tablas D1.1a y D1.1b)"},
                         {"kind": "p", "text": f"{NO_APLICA}: no se aplica AISC 341-22."},
                         {"kind": "h2", "text": "5.3 Otros requisitos de los miembros"},
                         {"kind": "p", "text": f"{NO_APLICA}: no se aplica AISC 341-22."}]
    else:
        ((_, words),) = _classification_meta(case)
        blocks.append({"kind": "p", "text": f"{words}. Los requisitos salen del sistema y del tipo de miembro declarados; "
                                            "uno incumplido impide el PASS. Se revisan en las combinaciones últimas y de "
                                            "sobrerresistencia (DS341-9)."})
    blocks.append({"kind": "h2", "text": "5.2 Relaciones ancho-espesor (D1.1, Tablas D1.1a y D1.1b)"})
    if ratios:
        blocks += [{"kind": "p", "text": "λhd y λmd con Ry del material (Tabla A3.2); en las almas, Ca = Pr/(Ry·Fy·Ag) con la "
                                         "compresión de cada combinación (DS341-3)."}, _requirement_table(ratios)]
    else:
        blocks.append({"kind": "p", "text": f"{NO_APLICA}: el sistema no designa este miembro de ductilidad alta ni moderada."})
    blocks.append({"kind": "h2", "text": "5.3 Otros requisitos de los miembros"})
    blocks.append(_requirement_table(others) if others else
                  {"kind": "p", "text": f"{NO_APLICA}: sin otros requisitos de AISC 341-22 para este miembro."})
    if any("D1.2" in r["provision"] for r in others):
        blocks.append({"kind": "p", "text": "Responsabilidad del analista (D1.2a(a), DS341-11): arriostrar lateralmente las dos "
                                            "alas de la viga, o la sección con arriostramiento torsional puntual, en los puntos "
                                            "que marcan Ly_2 (arriostres laterales) y Lz_1 (arriostres torsionales). La resistencia "
                                            "y la rigidez requeridas de esos arriostres están en el capítulo 11."})
    return blocks


def _demand_table(executions: list, condition: str, label: str) -> list[dict]:
    cases = [(tag, case, result) for tag, case, result in executions if case.condition == condition]
    if not cases:
        return [{"kind": "p", "text": f"{NO_APLICA}: ningún case de {label}."}]
    rows = [[_case_name(tag), case.P, case.Mx_3, case.My_2, case.Vy_2, case.Vx_3] for tag, case, _ in cases]
    blocks: list[dict[str, Any]] = [
        {"kind": "table", "headers": ["Case", "P (kN)", "Mx_3 (kN·m)", "My_2 (kN·m)", "Vy_2 (kN)", "Vx_3 (kN)"], "rows": rows}
    ]
    if condition == "fire":
        blocks.insert(0, {"kind": "p", "text": "Del análisis del usuario con la combinación A-4-1 (Apéndice 4, 4.1.4). Temperaturas: 1.4."})
    return blocks


def _demand_blocks(executions: list) -> list[dict]:
    blocks: list[dict[str, Any]] = [
        {"kind": "h1", "text": "3. Solicitaciones"},
        {
            "kind": "p",
            "text": "Ejes y signos de ETABS: eje 1 a lo largo del miembro, eje 2 = y, eje 3 = x (1 = 2 × 3). P > 0: tracción; "
            "P < 0: compresión. Mx_3 > 0 comprime la cara +2 y My_2 > 0 la cara +3; en ángulos simples se llevan a los ejes "
            "principales w y z cuando F10 lo exige. Vy_2 acompaña a Mx_3 y Vx_3 a My_2. El momento torsional (T): "
            + f"{FALTA.lower()}, la entrada no lo admite.",
        },
    ]
    for number, condition, title, label in (
        (1, "ultimate", "Cargas últimas", "cargas últimas"),
        (2, "overstrength", "Cargas últimas con sobrerresistencia (AISC 341-22)", "sobrerresistencia"),
        (3, "construction", "Cargas de construcción", "construcción"),
        (4, "fire", "Cargas en condición de incendio", "incendio"),
    ):
        blocks.append({"kind": "h2", "text": f"3.{number} {title}"})
        blocks += _demand_table(executions, condition, label)
    blocks.append({"kind": "h2", "text": "3.5 Deflexiones"})
    basis = executions[0][1].serviceability
    if basis:
        d = basis.deflections
        of = f" (con {basis.reference_section})" if basis.reference_section else ""
        rows = [["Luz real", basis.actual_span, "mm", "Dato del usuario"],
                ["Luz efectiva (deflexiones), L", basis.effective_span, "mm", "Dato del usuario"],
                [f"Deflexión por carga viva a corto plazo{of}", d.live_short, "mm", "Dato del usuario"],
                [f"Deflexión por carga muerta a corto plazo{of}", d.dead_short, "mm", "Dato del usuario"],
                [f"Deflexión por carga viva + muerta a largo plazo{of}", d.total_long, "mm", "Dato del usuario"]]
        if basis.reference_section:
            rows.append(["Perfil de referencia de las deflexiones", basis.reference_section, "–",
                         "Dato del usuario; se escalan por Ix_ref/Ix"])
        blocks.append(_property_table(rows))
    else:
        blocks.append({"kind": "p", "text": f"{NO_APLICA}: la entrada no indica deflexiones (serviceability)."})
    return blocks


def _service_blocks(result: DesignResult, governing: list) -> list[dict]:
    blocks: list[dict[str, Any]] = [
        {"kind": "h1", "text": "6. Revisión de condiciones de funcionalidad y/o servicio"},
        {"kind": "h2", "text": "6.1 Revisión de deflexiones"},
    ]
    if result.serviceability:
        blocks.append(
            {
                "kind": "p",
                "text": "Capítulo L: la norma no fija límites numéricos; L/n son criterios del usuario, con L la luz efectiva. "
                "Exceder un límite se reporta y no cambia el estado.",
            }
        )
        scale = result.serviceability[0]["scaling"]
        if scale and scale["factor"] is not None:
            blocks.append({"kind": "p", "text": (
                f"Deflexiones del análisis con {scale['reference']}, escaladas por la rigidez: δ = δ_ref·Ix_ref/Ix = "
                f"δ_ref·{fmt(scale['Ix_ref_mm4'])}/{fmt(scale['Ix_mm4'])} = δ_ref·{fmt(scale['factor'])} "
                "(flexión elástica respecto del eje 3; decisión del usuario).")})
        blocks.append(
            {
                "kind": "table",
                "headers": ["Deflexión", "Valor (mm)", "n", "Límite, L/n (mm)", "Literal", "Resultado"],
                "rows": [
                    [
                        r["description"],
                        r["value_mm"] if r["value_mm"] is not None else "sin Ix del perfil",
                        r["divisor"],
                        r["limit_mm"],
                        "Capítulo L; límite del usuario",
                        {True: "CUMPLE", False: "NO CUMPLE (no cambia el estado)", None: "NO EVALUADA"}[r["satisfied"]],
                    ]
                    for r in result.serviceability
                ],
            }
        )
    else:
        blocks.append({"kind": "p", "text": f"{NO_APLICA}: la entrada no indica deflexiones (serviceability)."})
    blocks.append({"kind": "h2", "text": "6.2 Condición de construcción"})
    rows = [g for label, g in governing if label == "construcción"]
    if not rows:
        return blocks + [{"kind": "p", "text": f"{NO_APLICA}: ningún case de construcción."}]
    blocks.append(
        {
            "kind": "p",
            "text": "Resistencia de la sección de acero sola (I3.1b en vigas compuestas), con las longitudes de construcción. El "
            "detalle está en 8.1 y 9.1.",
        }
    )
    blocks.append({"kind": "table", "headers": ["Revisión", "Case", "Demanda", "Resistencia", "DCR", "Estado"], "rows": [
        [_check_title(g.check), _case_name(g.tag), f"{fmt(g.check.demand)} {g.check.unit}",
         f"{fmt(g.check.capacity)} {g.check.unit}" if g.check.capacity is not None else "no calculada",
         g.check.ratio if g.check.ratio is not None else "no calculado", STATUS_TEXT[g.check.status.value]] for g in rows]})
    return blocks


def _compression_data(case: SteelCase) -> list[dict]:
    f, ln = case.factors, case.lengths
    items = []
    if f.xa_3 or f.ya_2:
        items.append(("Arriostramiento desplazado", f"xa_3 = {fmt(f.xa_3)} mm; ya_2 = {fmt(f.ya_2)} mm"))
    if case.single_angle_e5:
        b = case.single_angle_e5
        items.append(("Base E5", f"configuración E5({b.configuration}); ala conectada {b.connected_leg}; "
                                 f"L = {fmt(b.L)} mm; condiciones (1) {fmt(b.loaded_at_ends_through_same_leg)}, "
                                 f"(2) {fmt(b.welded_or_two_bolts_min)}, (3) {fmt(b.no_intermediate_transverse_loads)}"))
    if case.double_angle_e6:
        e6 = case.double_angle_e6
        items.append(("Base E6", f"conectores {e6.connectors}; a = {fmt(e6.a)} mm; conexión de extremo "
                                 f"soldada o pretensada: {fmt(e6.end_connection_welded_or_pretensioned)}"))
    blocks: list[dict[str, Any]] = [{"kind": "kv", "items": items}] if items else []
    if ln is not None:
        blocks.append({"kind": "table", "headers": ["Longitud no arriostrada (L)", "Valor (mm)", "Factor de longitud efectiva (K)",
                                                    "Longitud efectiva, Lc = K·L (mm)", "Literal"], "rows": [
            ["Lx_3: para pandeo por flexión respecto de x, eje 3", ln.Lx_3, f.Kx_3, f.Kx_3 * ln.Lx_3, "E2"],
            ["Ly_2: para pandeo por flexión respecto de y, eje 2", ln.Ly_2, f.Ky_2, f.Ky_2 * ln.Ly_2, "E2"],
            ["Lz_1: para pandeo torsional respecto del eje 1", ln.Lz_1, f.Kz_1, f.Kz_1 * ln.Lz_1, "E4"]]})
    return blocks


def _tension_data(case: SteelCase) -> list[dict]:
    t = case.tension
    if not t:
        return []
    rows = [
        ["Área neta (An)", t.An, "mm²", "Dato del usuario; B4.3b"] if t.An is not None else
        ["Relación área neta/área bruta (An/Ag)", t.An_Ag, "–", "Dato del usuario; An = (An/Ag)·Ag, B4.3b"],
        ["Factor de rezago de cortante (U)", t.U, "–", "Dato del usuario; D3, Tabla D3.1"],
    ]
    if case.quantities is not None:
        rows.append(["Longitud del miembro (L)", case.quantities.fabricated_length, "mm", "quantities.fabricated_length; Nota de D1"])
    return [_property_table(rows)]


def _shear_data(case: SteelCase) -> list[dict]:
    if not (case.shear and case.shear.Lv):
        return []
    return [_property_table([["Distancia del cortante máximo al cortante nulo (Lv)", case.shear.Lv, "mm", "Dato del usuario; G5"]])]


def _cb_source(fl) -> str:
    """Where Cb comes from: F1-1 with the moments of ETABS, the user, or the lower bound."""
    if fl is None or ("Cb" not in fl.model_fields_set and fl.Cb_F1_1 is None):
        return "F1: 1,0 por defecto, límite inferior de F1-1"
    m = fl.Cb_F1_1
    if m is None:
        return "Dato del usuario; F1"
    return (f"F1-1 con |Mx_3| de ETABS, tramo {m.segment_start:.3f}–{m.segment_end:.3f} m: Mmax = {fmt(m.Mmax)}, "
            f"MA = {fmt(m.MA)}, MB = {fmt(m.MB)}, MC = {fmt(m.MC)} kN·m")


def _flexure_data(case: SteelCase, check) -> list[dict]:
    fl = case.flexure
    holes = "no declarado" if not fl or fl.tension_flange_holes is None else fmt(fl.tension_flange_holes)
    lb = ((check.result or {}).get("inputs") or {}).get("Lb_mm")
    rule = "min(Ly_2, Lz_1)" if check.id in {"flexure_x_3", "flexure_w"} else "min(Lx_3, Lz_1)"
    rows = [["Longitud no arriostrada lateralmente (Lb)", lb if lb else NO_APLICA, "mm", f"{rule}, de las longitudes de la condición"],
            ["Factor de modificación por pandeo lateral-torsional (Cb)", fl.Cb if fl else 1.0, "–", _cb_source(fl)],
            ["Agujeros en el ala traccionada", holes, "–", "F13.1"]]
    if fl and fl.Afn:
        rows.append(["Área neta del ala traccionada (Afn)", fl.Afn, "mm²", "Dato del usuario; F13.1"])
    if fl and fl.lateral_torsional_restraint:
        rows.append(["Restricción lateral-torsional del ángulo", fl.lateral_torsional_restraint, "–", "F10.2"])
    if fl and fl.tension_cb_amplification:
        rows.append(["Amplificación de Cb por tracción", "solicitada", "–", "H1.2"])
    if case.heel:
        rows.append(["Talón del ángulo (dorso en ángulos dobles), lado del eje 2", case.heel.axis_2, "–", "Dato del usuario; F9, F10"])
        if case.heel.axis_3:
            rows.append(["Talón del ángulo, lado del eje 3", case.heel.axis_3, "–", "Dato del usuario; F10"])
    return [_property_table(rows)]


def _diagram_blocks(result: DesignResult) -> list[dict]:
    blocks: list[dict[str, Any]] = []
    for d in result.interaction_diagrams:
        name = f"Diagrama de interacción respecto de {_AXIS_WORDS[d['axis']]}"
        if "reason" in d:
            blocks += [{"kind": "h3", "text": name}, {"kind": "p", "text": f"{NO_APLICA}: {d['reason']}"}]
            continue
        rows = [[p["point"], p["P_kN"], p["M_kNm"], p["lambda_P_kN"], p["design_P_kN"], p["design_M_kNm"]] for p in d["points"]]
        order = sorted(d["points"], key=lambda p: -p["P_kN"])
        demand = (d["Mr_kNm"], d["Pr_kN"]) if d["Pr_kN"] is not None else None
        blocks += [
            {"kind": "h3", "text": f"{name}: {d['table']}"},
            {
                "kind": "p",
                "text": "Distribución plástica, I1.2a. Es informativo y no decide el estado: el índice lo da la revisión "
                f"anterior. {d['note']} "
                f"λ = {fmt(d['lambda'])}; φc = {d['phi_c']:.2f}; φb = {d['phi_b']:.2f}.",
            },
            {
                "kind": "table",
                "headers": [
                    "Punto",
                    "Fuerza axial nominal, P (kN)",
                    "Momento nominal, M (kN·m)",
                    "Con longitud, λ·P (kN)",
                    "De diseño, φc·λ·P (kN)",
                    "De diseño, φb·M (kN·m)",
                ],
                "rows": rows,
            },
            {
                "kind": "chart",
                "title": f"Fuerza axial y momento respecto de {d['axis']}",
                "x_label": "Momento (kN·m)",
                "y_label": "Fuerza axial (kN)",
                "series": [
                    {"name": "Nominal", "points": [(p["M_kNm"], p["P_kN"], p["point"]) for p in order], "dash": True},
                    {
                        "name": "De diseño (con λ y φ)",
                        "points": [(p["design_M_kNm"], p["design_P_kN"], None) for p in order],
                        "dash": False,
                    },
                ],
                "demand": demand,
            },
        ]
    return blocks


def _dcr_blocks(executions: list, governing: list, ratio, notes: list, limitations: list) -> list[dict]:
    rows, ratios = [], []
    for label, g in governing:
        c = g.check
        if c.unit == "–":
            demand, capacity = "–", "1.000"
        else:
            demand, capacity = f"{fmt(c.demand)} {c.unit}", f"{fmt(c.capacity)} {c.unit}" if c.capacity is not None else "no calculada"
        rows.append(
            [
                label.capitalize(),
                _check_title(c),
                _case_name(g.tag),
                demand,
                capacity,
                c.ratio if c.ratio is not None else "no calculado",
                STATUS_TEXT[c.status.value],
            ]
        )
        ratios.append(c.ratio if c.ratio is not None else -1.0)
    table: dict[str, Any] = {
        "kind": "table",
        "headers": ["Condición", "Revisión", "Case gobernante", "Demanda", "Capacidad", "Índice demanda/capacidad (DCR)", "Estado"],
        "rows": rows,
    }
    if ratios and max(ratios) >= 0:
        table["highlight"] = ratios.index(max(ratios))
    items = [("Índice demanda/capacidad máximo (DCR)", fmt(ratio) if ratio is not None else "no calculado")]
    if ratios and max(ratios) >= 0:
        items.append(("Case del DCR máximo", rows[ratios.index(max(ratios))][2]))
    items.append(("Estado global", STATUS_TEXT[overall_status([r for _, _, r in executions]).value]))
    blocks: list[dict[str, Any]] = [
        {"kind": "h1", "text": "14. Índices DCR"},
        {"kind": "h2", "text": "14.1 Demanda/capacidad por revisión, con el case de mayor DCR"},
        table,
        {"kind": "kv", "items": items},
        {"kind": "h2", "text": "14.2 Interacción de fuerzas combinadas"},
    ]
    interactions = [(label, g) for label, g in governing if g.check.id == "interaction"]
    for label, g in interactions:
        blocks.append(
            {"kind": "h3", "text": f"{_check_title(g.check)}; {_CONDITION_TITLE[label].lower()}; case gobernante: {_case_name(g.tag)}"}
        )
        blocks += _nested(_check_blocks(g.case, g.check, notes, limitations))
        blocks += _diagram_blocks(g.result)
    if not interactions:
        blocks.append({"kind": "p", "text": f"{NO_APLICA}: ningún case combina fuerza axial y flexión ni flexión en dos ejes."})
    blocks.append({"kind": "h2", "text": "14.3 Revisiones complementarias"})
    extra = [g for _, g in governing if g.check.id in _COMPLEMENTARY]
    for g in extra:
        blocks.append({"kind": "h3", "text": f"{_check_title(g.check)}; case gobernante: {_case_name(g.tag)}"})
        blocks += _nested(_check_blocks(g.case, g.check, notes, limitations))
    if not extra:
        blocks.append({"kind": "p", "text": f"{NO_APLICA}: sin anclajes de componente ni incendio."})
    blocks.append({"kind": "h2", "text": "14.4 Notas y limitaciones"})
    return blocks + [{"kind": "note", "text": text} for text in notes + limitations + [executions[0][2].scope]]


def _verification(check) -> tuple:
    symbol = _DEMAND_SYMBOL[check.chapter] if check.chapter in "FG" else "|P|"
    return ("Verificación", f"{symbol} / {_capacity_label(check)} = {fmt(check.demand)} / {fmt(check.capacity)} "
                            f"= {fmt(check.ratio)}")


def _result(check) -> tuple:
    return ("Resultado", STATUS_TEXT[check.status.value])


def _state_name(name: str, mode: dict) -> str:
    """Words of one limit state, from its result: Pandeo por flexión, Fluencia (momento plástico)..."""
    words = (LIMIT_STATES.get(str(mode.get("limit_state"))) or MODE_NAMES.get(name) or FLEXURE_STATES.get(name)
             or str(mode.get("limit_state") or name).replace("_", " "))
    return words[:1].upper() + words[1:]


def _elr_title(name: str, mode: dict) -> str:
    code = "FB" if name.startswith("FB") else name
    return f"{_state_name(name, mode)} ({code})"


def _direction(name: str, mode: dict) -> str:
    """The direction of one axial limit state: the axis about which the member buckles, or the axial force itself."""
    axis = str(mode.get("axis"))
    if name.startswith("FB-x") or axis == "x_3":
        return "Respecto de x, eje 3"
    if name.startswith("FB-y") or axis == "y_2":
        return "Respecto de y, eje 2"
    if name in {"TB", "FTB"} or axis in {"z", "x+z", "y+z"}:
        return "Torsional, respecto del eje 1"
    if name == "FB-E5":
        return "Esbeltez equivalente del ángulo (E5)"
    if name == "LB":
        return "Pandeo local de los elementos"
    if name in {"TY", "TR"}:
        return "Axial, a lo largo del eje 1"
    return "Pandeo por flexión del miembro"


def _by_direction(modes: dict, body) -> list:
    """[(direction, [(ELR title, blocks)])] in the order of the modes."""
    groups: dict[str, list] = {}
    for name, m in modes.items():
        groups.setdefault(_direction(name, m), []).append((_elr_title(name, m), body(name, m)))
    return list(groups.items())


def _tension_parts(case: SteelCase, check, c: dict) -> tuple[list, list, list]:
    groups = [("Axial, a lo largo del eje 1", [(_elr_title(name, m), [_elr_table(m)]) for name, m in c["modes"].items()])]
    gov = c["modes"][c["governing_mode"]]
    post = [_caption("Resistencia"),
            {"kind": "kv", "items": [
                ("Estado límite gobernante", f"{c['governing_mode']} — {_state_name(c['governing_mode'], gov)}"),
                ("Resistencia de diseño (D2)", f"min(φt·Pn) = {fmt(c['available_kN'])} kN ({c['governing_mode']})"),
                _verification(check), _result(check)]},
            {"kind": "note", "text": "Cada estado límite tiene su propio factor (D2), por lo que gobierna la menor "
                                     "resistencia de diseño φt·Pn, no la menor Pn."}]
    return [], groups, post


def _compression_body(name: str, m: dict) -> list[dict]:
    blocks: list[dict[str, Any]] = [_elr_table(m, literals={"available_kN": "E1"})]
    if m.get("e7_exempt"):
        blocks.append({"kind": "note", "text": m["e7_exempt"]})
    area = m.get("effective_area") or {}
    if area.get("plates"):
        blocks.append({"kind": "table",
                       "headers": ["Elemento", "n", "b (mm)", "t (mm)", "Ec.", "be (mm)", "(b − be)·t (mm²)"],
                       "rows": [[_ELEMENTS.get(p["element"], p["element"]), p["count"], p["b_mm"], p["t_mm"],
                                 p["equation"], p["be_mm"], p["area_loss_mm2"]] for p in area["plates"]]})
        blocks.append({"kind": "p", "text": f"Ae = Ag − Σ n·(b − be)·t = {fmt(area['Ae_mm2'])} mm² (E7-1)"})
    elif area.get("equation") in {"E7-6", "E7-7"}:
        blocks.append({"kind": "p", "text": f"Ae = {fmt(area['Ae_mm2'])} mm² ({area['equation']}; valor de "
                                            f"la ecuación {fmt(area['Ae_equation_mm2'])}, limitado a Ag: "
                                            f"{fmt(area['bounded_to_Ag'])})"})
    return blocks


def _compression_parts(case: SteelCase, check, c: dict) -> tuple[list, list, list]:
    pre: list[dict[str, Any]] = [_caption("Clasificación de elementos (B4.1a)")]
    rows = [[_ELEMENTS.get(r["element"], r["element"]), r["b4_case"], r["ratio"], r["lambda_r"],
             "esbelto" if r["slender"] else "no esbelto"] for r in c["classification"]["elements"]]
    if rows:
        pre.append({"kind": "table", "headers": ["Elemento", "Caso de la Tabla B4.1a", "Relación ancho-espesor (λ = b/t)",
                                                 "Límite de elemento no esbelto (λr)", "Clase"], "rows": rows})
    else:
        pre.append({"kind": "p", "text": c["classification"]["reference"]})
    pre.append({"kind": "p", "text": f"Sección {'con' if c['classification']['slender'] else 'sin'} elementos esbeltos."})
    gov = c["modes"][c["governing_mode"]]
    items = [("Estado límite gobernante", f"{c['governing_mode']} — {_state_name(c['governing_mode'], gov)}"),
             ("Resistencia nominal (Pn)", f"{fmt(c['Pn_kN'])} kN ({gov['provision']}, Ec. {c['governing_equation']})"),
             ("Resistencia de diseño (E1)", f"φc·Pn = {c['phi_c']:.2f} · Pn = {fmt(c['available_kN'])} kN"),
             _verification(check), _result(check)]
    for req in c["requirements"]:
        items.append((f"Requisito {req['id']} (E6.2)", f"a/ri = {fmt(req['a_over_ri'])} ≤ {fmt(req['limit'])} → "
                                                       f"{'cumple' if req['satisfied'] else 'NO cumple'}"))
    return pre, _by_direction(c["modes"], _compression_body), [_caption("Resistencia"), {"kind": "kv", "items": items}]


def _flexure_body(name: str, m: dict) -> list[dict]:
    if not m["applies"]:
        return [{"kind": "p", "text": f"{NO_APLICA}: {m['reason']} ({m['provision']})"}]
    return [_elr_table(m, literals={"design_kNm": "F1"})]


def _flexure_parts(case: SteelCase, check, c: dict) -> tuple[list, list, list]:
    pre: list[dict[str, Any]] = [_caption("Clasificación de elementos (B4.1b)")]
    rows = [[_ELEMENTS.get(r["element"], r["element"]), r["b4_case"], r["ratio"], r["lambda_p"], r["lambda_r"], r["class"]]
            for r in c["classification"]["elements"]]
    if rows:
        pre.append({"kind": "table", "headers": ["Elemento", "Caso de la Tabla B4.1b", "Relación ancho-espesor (λ)",
                                                 "Límite compacto (λp)", "Límite no compacto (λr)", "Clase"], "rows": rows})
    else:
        pre.append({"kind": "p", "text": "Barra maciza: sin elementos esbeltos (F11)."})
    groups = [(None, [(_elr_title(name, m), _flexure_body(name, m)) for name, m in c["modes"].items()])]
    gov = c["modes"][c["governing_mode"]]
    post = [_caption("Resistencia"), {"kind": "kv", "items": [
        ("Estado límite gobernante", f"{c['governing_mode']} — {_state_name(c['governing_mode'], gov)} "
                                     f"({gov['provision']}, Ec. {gov['equation']})"),
        ("Resistencia nominal a flexión (Mn)", f"{fmt(c['Mn_kNm'])} kN·m"),
        ("Resistencia de diseño (F1)", f"φb·Mn = {c['phi_b']:.2f} · Mn = {fmt(c['available_kNm'])} kN·m"),
        _verification(check), _result(check)]}]
    return pre, groups, post


def _shear_parts(case: SteelCase, check, c: dict) -> tuple[list, list, list]:
    pre: list[dict[str, Any]] = []
    rows = [[_ELEMENTS.get(r["element"], r["element"]), r["ratio"], "–" if r["kv"] is None else r["kv"], r["limit"],
             r["Cv"], f"G2, Ec. {r['Cv_equation']}"] for r in c["classification"]["elements"]]
    if rows:
        pre += [_caption("Coeficiente de cortante"),
                {"kind": "table", "headers": ["Elemento", "Relación ancho-espesor (h/t)", "Coeficiente de pandeo por cortante (kv)",
                                              "Límite de la relación h/t", "Coeficiente de cortante (Cv)", "Literal"], "rows": rows}]
    stiff = case.stiffeners if check.id == "shear_y_2" else None
    if stiff:
        rows = [["Separación libre (a)", stiff.a, "mm", "Dato del usuario; G2.1(b)(2)"],
                ["Ancho de cada placa (b)", stiff.b, "mm", "Dato del usuario; G2.4"],
                ["Espesor de las placas (tst)", stiff.t, "mm", "Dato del usuario; G2.4"],
                ["Disposición", "par" if stiff.arrangement == "pair" else "una cara", "–", "Dato del usuario; G2.4(e)"],
                ["Fluencia del rigidizador (Fyst)", stiff.material.Fy, "MPa", stiff.material.name or "Dato del usuario"],
                ["Panel revisado", {"interior": "interior", "end": "extremo"}.get((case.shear.panel if case.shear else None) or "",
                                                                                  "no indicado"), "–", "Dato del usuario; G2.2, G2.3"]]
        if stiff.end:
            rows += [["Rigidizador extremo: b, tst", f"{fmt(stiff.end.b)}, {fmt(stiff.end.t)}", "mm", "Dato del usuario; G2.3"],
                     ["Rigidizador extremo: distancia al extremo de la viga (e)", stiff.end.e, "mm", "Dato del usuario; G2.3"]]
        pre += [_caption("Rigidizadores transversales"), _property_table(rows)]
    m = c["modes"]["V"]
    groups = [(None, [(_elr_title("V", m), [_elr_table(m)])])]
    post: list[dict[str, Any]] = [_caption("Resistencia"), {"kind": "kv", "items": [
        ("Resistencia nominal a cortante (Vn)", f"{fmt(m['Vn_kN'])} kN ({m['provision']}, Ec. {m['equation']})"),
        (f"Resistencia de diseño ({m['provision']})", f"φv·Vn = {m['phi_v']:.2f} · Vn = {fmt(c['available_kN'])} kN"),
        _verification(check), _result(check)]}]
    if c["requirements"]:
        post += [_caption("Requisitos de los rigidizadores (G2.3, G2.4)"),
                 {"kind": "table", "headers": ["Requisito", "Disposición", "Valor", "Límite", "Cumple"],
                  "rows": [[r["message"], r["provision"], r["value"], r["limit"], "sí" if r["satisfied"] else "NO"]
                           for r in c["requirements"]]}]
    return pre, groups, post


def _composite_parts(case: SteelCase, check, c: dict) -> tuple[list, list, list]:
    pre: list[dict[str, Any]] = []
    rows = [[_ELEMENTS.get(r["element"], r["element"]), r["ratio"], r["lambda_p"], r["lambda_r"], r["class"]]
            for r in c["classification"]["elements"]]
    if rows:
        pre += [_caption(f"Clasificación ({c['classification']['reference']})"),
                {"kind": "table", "headers": ["Elemento", "Relación ancho-espesor (λ)", "Límite compacto (λp)",
                                              "Límite no compacto (λr)", "Clase"], "rows": rows}]
    modes = dict(c["modes"])
    other = modes.pop("A2-otro", None)

    def body(name, m):
        table = _elr_table(m)
        if table["rows"]:
            return [table]
        return [{"kind": "p", "text": f"Se verifica con la clasificación de la {m.get('equation') or 'sección'} "
                                      f"({m['provision']}): ver la tabla de clasificación."}]
    groups = _by_direction(modes, body) if check.id == "axial" else [(None, [(_elr_title(n, m), body(n, m)) for n, m in modes.items()])]
    if other is not None:
        groups[-1][1].append(("Revisión con cp y cm del otro eje, no gobierna (A2)", body("A2-otro", other)))
    post: list[dict[str, Any]] = [_caption("Resistencia"), {"kind": "kv", "items": [
        ("Estado límite gobernante", f"{c['governing_mode']} — {_state_name(c['governing_mode'], c['modes'][c['governing_mode']])}"),
        *([("Verificación", f"{fmt(check.demand)} / {fmt(check.capacity)} = {fmt(check.ratio)}")] if check.ratio is not None else []),
        _result(check)]}]
    if c["requirements"]:
        post += [_caption("Limitaciones del Capítulo I"),
                 {"kind": "table", "headers": ["Requisito", "Disposición", "Cumple"],
                  "rows": [[r["message"], r["provision"], "sí" if r["satisfied"] else "NO"] for r in c["requirements"]]}]
    return pre, groups, post


def _h2_blocks(c: dict) -> list[dict]:
    rows = [[f"{m['point']} ({m['location']})", m["Pr_Pc"], m["Mrw_Mcw"], m["Mrz_Mcz"], m["ratio"]]
            for m in c["modes"].values()]
    m = c["modes"][c["governing_mode"]]
    return [
        {"kind": "h2", "text": "Ecuación H2-1 en los puntos del ángulo"},
        {
            "kind": "table",
            "headers": ["Punto", "Pr/Pc", "Mrw/Mcw", "Mrz/Mcz", "|Suma|"],
            "rows": rows,
            "highlight": list(c["modes"]).index(c["governing_mode"]),
        },
        {
            "kind": "kv",
            "items": [
                (
                    "Fuerza axial requerida y de diseño (Pr, Pc)",
                    f"{fmt(m['Pr_kN'])} kN; {fmt(m['Pc_kN']) if m['Pc_kN'] else '–'} kN ({m['axial']})",
                ),
                (
                    "Momento en w requerido y de diseño (Mrw, Mcw)",
                    f"{fmt(m['Mrw_kNm'])}; {fmt(m['Mcw_kNm']) if m['Mcw_kNm'] else '–'} kN·m",
                ),
                (
                    "Momento en z requerido y de diseño (Mrz, Mcz)",
                    f"{fmt(m['Mrz_kNm'])}; {fmt(m['Mcz_kNm']) if m['Mcz_kNm'] else '–'} kN·m",
                ),
                ("Criterio (H2)", "Términos con el signo de su tensión: compresión positiva, tracción negativa"),
                ("Verificación", f"{c['governing_mode']}: {fmt(c['ratio'])} ≤ 1.0 → {'cumple' if c['ratio'] <= 1.0 else 'NO cumple'}"),
            ],
        },
    ]


def _interaction_blocks(case: SteelCase, check, c: dict) -> list[dict]:
    blocks: list[dict[str, Any]] = []
    if "H1" not in c["modes"]:
        return blocks + _h2_blocks(c)
    rows = []
    for name, m in c["modes"].items():
        if name == "H1":
            terms = f"Pr/Pc = {fmt(m['Pr_Pc'])}; Mrx/Mcx = {fmt(m['Mrx_Mcx'])}; Mry/Mcy = {fmt(m['Mry_Mcy'])}"
        else:
            terms = f"Pr/Pc = {fmt(m['Pr_Pc'])}; Mrx/Mcx = {fmt(m['Mrx_Mcx'])} ({m['Mcx_basis']})"
        rows.append([name, m["provision"], m["equation"], terms, m["ratio"]])
    blocks += [{"kind": "h2", "text": "Ecuaciones de interacción"},
               {"kind": "table", "headers": ["Comprobación", "Literal", "Ec.", "Términos", "Valor de la interacción"], "rows": rows,
                "highlight": list(c["modes"]).index(c["governing_mode"])}]
    h1 = c["modes"]["H1"]
    blocks.append(
        {
            "kind": "kv",
            "items": [
                (
                    "Fuerza axial requerida y de diseño (Pr, Pc)",
                    f"{fmt(h1['Pr_kN'])} kN; {fmt(h1['Pc_kN']) if h1['Pc_kN'] else '–'} kN ({h1['axial']})",
                ),
                (
                    "Momento en x requerido y de diseño (Mrx, Mcx)",
                    f"{fmt(h1['Mrx_kNm'])}; {fmt(h1['Mcx_kNm']) if h1['Mcx_kNm'] else '–'} kN·m",
                ),
                (
                    "Momento en y requerido y de diseño (Mry, Mcy)",
                    f"{fmt(h1['Mry_kNm'])}; {fmt(h1['Mcy_kNm']) if h1['Mcy_kNm'] else '–'} kN·m",
                ),
                ("Criterio (H1.1)", "Ec. H1-1a si Pr/Pc ≥ 0.2; si no, Ec. H1-1b"),
                ("Verificación", f"{c['governing_mode']}: {fmt(c['ratio'])} ≤ 1.0 → {'cumple' if c['ratio'] <= 1.0 else 'NO cumple'}"),
            ],
        }
    )
    return blocks
