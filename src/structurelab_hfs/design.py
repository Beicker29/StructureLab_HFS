"""Design: propose the N cheapest shapes of one catalog sheet that pass every load case; no formulas of its own.

The payload is a verification payload without section_name and with design = {family, options}. Each shape of the sheet
(the family, e.g. W_IPE_HEA_HEB) gets the cost of the member from its W and PB with quantities and cost; the shapes are
tried from the cheapest, the usually available ones first (catalog column disponibilidad), and each one is verified by
execute_payload exactly as a verification. The not usually available shapes fill the list only when the available ones
are not enough. No filesystem access.
"""
from pydantic import Field

from .domain.quantities import member_quantities
from .engine import SteelDesignEngine
from .errors import ValidationError
from .execution import execute_payload, overall_status, prepare_cases
from .models import InputModel, NonBlankString, PositiveCount, Status

BUILT_FROM_INPUT = ("box", "wall", "c_wall", "coupling_beam")


class DesignRequest(InputModel):
    family: NonBlankString = Field(..., description="Catalog sheet to search, e.g. W_IPE_HEA_HEB, C, L, 2L, PTE_RECT, PTE_RED")
    options: PositiveCount = Field(..., description="Number N of alternatives: one calculation report each")


def _request(payload) -> tuple[DesignRequest, dict]:
    if not isinstance(payload, dict) or not isinstance(payload.get("design"), dict):
        raise ValidationError("Un diseño lleva design = {family, options}.", code="INVALID_DESIGN")
    request = DesignRequest(**payload["design"])
    base = {k: v for k, v in payload.items() if k != "design"}
    listed = base.get("cases")
    cases: list = listed if isinstance(listed, list) else [base]
    if "section_name" in base or any(isinstance(c, dict) and "section_name" in c for c in cases):
        raise ValidationError("Un diseño no lleva section_name: el perfil sale de la búsqueda.", code="INVALID_DESIGN")
    if "custom_section" in base or any(k in (base.get("composite") or {}) for k in BUILT_FROM_INPUT):
        raise ValidationError("El diseño busca en el catálogo: no admite custom_section ni secciones compuestas construidas "
                              "con la entrada.", code="INVALID_DESIGN")
    for data in [base, *(c for c in cases if isinstance(c, dict) and c is not base)]:
        if isinstance(data.get("tension"), dict) and "An" in data["tension"]:
            raise ValidationError("En un diseño An depende del perfil: declare tension.An_Ag (relación An/Ag).", code="INVALID_DESIGN")
        if isinstance(data.get("serviceability"), dict) and "reference_section" not in data["serviceability"]:
            raise ValidationError("En un diseño las deflexiones dependen del perfil: declare serviceability.reference_section, el "
                                  "perfil con el que se calcularon (se escalan por Ix_ref/Ix).", code="INVALID_DESIGN")
    if "quantities" not in base or "cost" not in base:
        raise ValidationError("Un diseño requiere quantities.fabricated_length y cost: el costo ordena las alternativas.",
                              code="INVALID_DESIGN")
    return request, base


def run_design(payload: dict, engine: SteelDesignEngine) -> dict:
    """{design, requested, found, evaluated, options}; each option has its rank, section, availability, cost and executions."""
    request, base = _request(payload)
    shapes = engine.repository.sheet(request.family)
    if not shapes:
        raise ValidationError(f"La hoja {request.family} no existe en el catálogo o no tiene perfiles.",
                              code="INVALID_DESIGN", details={"family": request.family})
    _, case = prepare_cases({**base, "section_name": shapes[0].name})[0]     # validates the input once, before the search
    priced = [(not shape.available, member_quantities(case.model_copy(update={"section_name": shape.name}), shape)["total"],
               shape.source.row if shape.source else 0, shape) for shape in shapes]
    priced.sort(key=lambda item: item[:3])
    options: list[dict] = []
    evaluated = 0
    for unavailable, total, _, shape in priced:
        if len(options) == request.options:
            break
        evaluated += 1
        executions = execute_payload({**base, "section_name": shape.name}, engine)
        if overall_status([r for _, _, r in executions]) is Status.PASS:
            options.append({"rank": len(options) + 1, "section": shape.name, "available": not unavailable, "total": total,
                            "executions": executions})
    return {"design": request.model_dump(), "requested": request.options, "found": len(options), "evaluated": evaluated,
            "candidates": len(shapes), "options": options}
