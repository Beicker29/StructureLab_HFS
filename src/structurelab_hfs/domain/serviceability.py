"""Deflections that the user declares against the limits L/n. Chapter L gives no numeric limits, so they do not decide the status.

With serviceability.reference_section the deflections were computed with that catalog shape: each shape scales them by
Ix_ref/Ix (linear elastic flexure about axis 3, the user's decision of 2026-12-01). A design needs it, because the
analysis is the user's and the program does not repeat it for every candidate.
"""
from collections.abc import Callable

from ..errors import ValidationError
from ..models import Serviceability
from ..sections.models import Section

NAMES = (("live_short", "Carga viva a corto plazo"), ("dead_short", "Carga muerta a corto plazo"),
         ("total_long", "Carga viva + muerta a largo plazo"))


def stiffness_factor(basis: Serviceability, section: Section, catalog: Callable[[str], Section]) -> dict | None:
    """Ix_ref/Ix of this shape, or None when the deflections are of the shape itself."""
    if basis.reference_section is None:
        return None
    reference = catalog(basis.reference_section)
    if not reference.ix:
        raise ValidationError("El perfil de referencia de las deflexiones no tiene Ix en el catálogo.",
                              code="SERVICEABILITY_DATA_MISSING", details={"reference": reference.name})
    factor = reference.ix / section.ix if section.ix else None        # the shape under review without Ix: not evaluated
    return {"reference": reference.name, "Ix_ref_mm4": reference.ix, "Ix_mm4": section.ix, "factor": factor}


def deflection_checks(basis: Serviceability | None, section: Section, catalog: Callable[[str], Section]) -> list[dict]:
    if basis is None:
        return []
    scale = stiffness_factor(basis, section, catalog)
    factor = scale["factor"] if scale else 1.0
    rows = []
    for key, name in NAMES:
        declared, divisor = getattr(basis.deflections, key), getattr(basis.limit_divisors, key)
        value, limit = (declared * factor if factor is not None else None), basis.effective_span / divisor
        rows.append({"id": key, "description": name, "declared_mm": declared, "factor": factor, "value_mm": value,
                     "divisor": divisor, "limit_mm": limit, "satisfied": value <= limit if value is not None else None,
                     "scaling": scale})
    return rows
