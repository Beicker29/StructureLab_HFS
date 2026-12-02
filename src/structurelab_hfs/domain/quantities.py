"""Weight, surface area to paint and cost of a member: office data, not AISC 360; they never change PASS or FAIL.

W (kg/m) and PB (shape perimeter for paint, mm) come from the catalog. A section built from the input (custom_section,
walls, boxes) has neither: the user declares them in quantities. Asking for the cost of a shape without W or PB is an error,
never an assumption; with the length alone (also the L of the D1 User Note) the missing values are reported as missing.
The area is PB·L: the ends of the member are not included.
"""
from ..errors import ValidationError
from ..models import SteelCase
from ..sections.models import Section

COST_ITEMS = (
    ("steel", "Acero suministrado y fabricado", "steel_per_kg", "kg"),
    ("surface_treatment", "Tratamiento superficial", "surface_treatment_per_m2", "m²"),
    ("anticorrosive", "Esquema anticorrosivo", "anticorrosive_per_m2", "m²"),
    ("finish", "Acabado", "finish_per_m2", "m²"),
)


def _unit_values(case: SteelCase, section: Section) -> tuple[float | None, float | None, str]:
    """W and PB of the catalog, or the values declared for a section built from the input."""
    declared = case.quantities
    if section.source is not None:
        if declared is not None and (declared.weight_per_m is not None or declared.perimeter is not None):
            raise ValidationError(
                "quantities.weight_per_m y quantities.perimeter son solo para secciones definidas en la entrada; "
                "un perfil del catálogo usa sus columnas W y PB.",
                code="QUANTITIES_FROM_CATALOG", details={"section": section.name})
        return section.weight, section.perimeter, "catálogo (columnas W y PB)"
    if declared is None:
        return None, None, "declarado en quantities"
    return declared.weight_per_m, declared.perimeter, "declarado en quantities"


def member_quantities(case: SteelCase, section: Section) -> dict:
    """Per-metre values always (when known); totals with quantities.fabricated_length; costs with cost."""
    weight, perimeter, source = _unit_values(case, section)
    result: dict = {"section": section.name, "source": source, "weight_per_m": weight, "perimeter_mm": perimeter,
                    "surface_per_m": perimeter / 1000 if perimeter is not None else None,
                    "steel_only": case.composite is not None}
    if case.quantities is None:
        return result
    missing = [name for name, value in (("W (peso, kg/m)", weight), ("PB (perímetro, mm)", perimeter)) if value is None]
    length = case.quantities.fabricated_length
    if missing and case.cost is None:          # the length serves the D1 User Note; nothing to price: a warning, not an error
        where = "el catálogo no trae" if section.source is not None else "no se declaró en quantities"
        result["warnings"] = [f"{section.name}: no se calculan el peso o el área superficial porque {where} "
                              f"{' ni '.join(missing)}; el resto del cálculo no cambia."]
        result["length_mm"] = length
        result["weight_kg"] = weight * length / 1000 if weight is not None else None
        result["area_m2"] = perimeter * length / 1e6 if perimeter is not None else None
        return result
    if missing:
        where = ("el catálogo no trae " if section.source is not None else "declare en quantities ") + " ni ".join(missing)
        raise ValidationError(f"No se pueden calcular el peso y el área superficial de {section.name}: {where}.",
                              code="QUANTITIES_DATA_MISSING", details={"section": section.name, "missing": missing})
    assert weight is not None and perimeter is not None
    weight_kg = weight * length / 1000
    area_m2 = perimeter * length / 1e6
    result.update(length_mm=length, weight_kg=weight_kg, area_m2=area_m2)
    if case.cost is not None:
        amounts = {"kg": weight_kg, "m²": area_m2}
        costs = {key: amounts[unit] * getattr(case.cost, price) for key, _, price, unit in COST_ITEMS}
        result.update(currency=case.cost.currency, unit_costs=case.cost.model_dump(exclude={"currency"}), costs=costs,
                      total=sum(costs.values()))
    return result
