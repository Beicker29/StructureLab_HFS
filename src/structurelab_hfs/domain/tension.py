"""Chapter D for one member: tensile yielding (D2-1) and tensile rupture (D2-2, D3-1).

An (B4.3b) and U (Table D3.1) are user data. Both limit states are always
evaluated; the governing one is the lowest design strength phi_t*Pn, not the
lowest Pn, because their resistance factors differ (D2). LRFD only. Formulas live in codes/aisc_360_22/tension.py.
"""
import math
from typing import cast

from ..codes.aisc_360_22 import tension as eq
from ..errors import RuleNotImplementedError, incomplete_error
from ..models import SteelCase, TensionBasis
from ..sections.models import Section
from .fire import steel_at_temperature, with_fire

_LIMITATIONS = (
    "An (B4.3b) y U (Tabla D3.1) son datos del usuario; el programa no verifica la disposición de agujeros ni la conexión.",
    "La rotura por bloque de cortante (J4.3) y la resistencia de los elementos de conexión (J4.1) quedan fuera de este cálculo.",
    "Miembros con pasador (D5) y barras de ojo (D6) no están cubiertos.",
)


_incomplete = incomplete_error("TENSION_DATA_INCOMPLETE")


def least_radius(section: Section) -> float | None:
    """Least radius of gyration of the section (rz for single angles)."""
    radii = [r for r in (section.rx, section.ry, section.rz if section.type.upper() == "SINGLE_ANGLE" else None) if r]
    return min(radii) if radii else None


def member_length(case: SteelCase) -> float | None:
    """The member length as fabricated, quantities.fabricated_length: the L of the D1 User Note (also weight and surface area)."""
    return case.quantities.fabricated_length if case.quantities is not None else None


def net_area(case: SteelCase, section: Section) -> float:
    """An of B4.3b: the user's value, or (An/Ag)·Ag of this shape when the input gives the ratio (designs)."""
    tension = cast(TensionBasis, case.tension)
    return tension.An if tension.An is not None else cast(float, tension.An_Ag) * section.area


def tension_strength(case: SteelCase, section: Section) -> dict:
    """Nominal and available tensile strength of one member (Chapter D)."""
    if case.tension is None:
        _incomplete("La tracción requiere tension: An (B4.3b) y U (Tabla D3.1).", section, ["tension.An", "tension.U"])
    if case.material.Fu is None:
        _incomplete("La rotura en tracción (D2-2) requiere Fu.", section, ["material.Fu"])
    ag, an, u = section.area, net_area(case, section), case.tension.U
    if not (isinstance(ag, (int, float)) and math.isfinite(ag) and ag > 0):
        _incomplete("La tracción requiere el área bruta Ag.", section, ["section.area"])
    if an > ag:
        raise RuleNotImplementedError("El área neta An no puede superar el área bruta Ag (B4.3b).",
                                      code="TENSION_DOMAIN_BLOCKED",
                                      details={"section": section.name, "An_mm2": an, "Ag_mm2": ag})

    hot = steel_at_temperature(case)
    Fy, Fu = (hot["Fy_T_mpa"], hot["Fu_T_mpa"]) if hot else (case.material.Fy, case.material.Fu)
    suffix = "; Apéndice 4, 4.2.4d(a)" if hot else ""
    yielding = eq.yielding_strength(Fy=Fy, Ag=ag)
    net = eq.effective_net_area(An=an, U=u)
    rupture = eq.rupture_strength(Fu=cast(float, Fu), Ae=net["Ae_mm2"])   # checked above; above 400 deg C, Fy(T)
    modes = {
        "TY": {"limit_state": "tensile_yielding", "provision": "D2(a)" + suffix, "area_basis": "Ag", "area_mm2": ag,
               "stress_mpa": Fy, "Pn_equation": yielding["equation"], "Pn_kN": yielding["Pn_N"] / 1000.0,
               "phi_t": eq.PHI_T["yielding"], "available_kN": eq.available_strength(yielding["Pn_N"], "yielding")},
        "TR": {"limit_state": "tensile_rupture", "provision": "D2(b) + D3" + suffix, "area_basis": "Ae", "area_mm2": net["Ae_mm2"],
               "An_mm2": an, "U": u, "Ae_equation": net["equation"], "stress_mpa": Fu,
               "Pn_equation": rupture["equation"], "Pn_kN": rupture["Pn_N"] / 1000.0,
               "phi_t": eq.PHI_T["rupture"], "available_kN": eq.available_strength(rupture["Pn_N"], "rupture")},
    }
    governing = min(modes, key=lambda k: modes[k]["available_kN"])

    notes = []
    radius, length = least_radius(section), member_length(case)
    if length and radius:
        ratio = length / radius
        notes.append(f"Nota de D1: L/r = {ratio:.1f} (longitud del miembro / radio de giro mínimo); se recomienda ≤ 300"
                     + (" — supera la recomendación (no es un límite de resistencia)." if ratio > 300 else "."))
    else:
        notes.append("Nota de D1 (L/r ≤ 300 recomendado) no evaluada: falta quantities.fabricated_length (longitud del miembro).")
    if section.type.upper() == "DOUBLE_ANGLE":
        notes.append("D4: las placas de unión y la separación de conectores de miembros armados no se verifican "
                     "(se recomienda esbeltez de cada componente entre conectores ≤ 300).")
    return with_fire({
        "chapter": "D", "code": "ANSI/AISC 360-22",
        "section": section.name, "family": section.type.upper(),
        "inputs": {"Fy_mpa": case.material.Fy, "Fu_mpa": case.material.Fu, "Ag_mm2": ag, "An_mm2": an, "U": u},
        "provisions": ["D2", "D3"],
        "modes": modes,
        "governing_mode": governing,
        "governing_equation": modes[governing]["Pn_equation"],
        "Pn_kN": modes[governing]["Pn_kN"],
        "available_kN": modes[governing]["available_kN"],
        "requirements": [],
        "notes": notes,
        "limitations": list(_LIMITATIONS),
    }, hot, "4.2.4d(a)")
