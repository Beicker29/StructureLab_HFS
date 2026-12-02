"""Design: propose the N cheapest shapes of one catalog sheet that pass every load case; no formulas of its own.

The payload is a verification payload without section_name and with design = {family, options}. Each shape of the sheet
(the family, e.g. W_IPE_HEA_HEB) gets the cost of the member from its W and PB with quantities and cost; the shapes are
tried from the cheapest, the usually available ones first (catalog column disponibilidad), and each one is verified by
execute_payload exactly as a verification. The not usually available shapes fill the list only when the available ones
are not enough. No filesystem access.
"""
import re
from typing import Literal

from pydantic import Field, model_validator

from .domain.quantities import member_quantities
from .engine import SteelDesignEngine
from .errors import ValidationError
from .execution import execute_payload, overall_status, prepare_cases
from .models import InputModel, NonBlankString, NonNegativeNumber, PositiveCount, Status

BUILT_FROM_INPUT = ("box", "wall", "c_wall", "coupling_beam")
# Double angles of the catalog: the gap between the angles comes in the name (inches); 0 is in contact.
SEPARATIONS_MM = {"": 0.0, "3/8": 9.525, "3/4": 19.05, "1-1/2": 38.1}
SEPARATION_TOLERANCE_MM = 0.5
DOUBLE_ANGLE = re.compile(r"^2L[\d\-/]+X[\d\-/]+X[\d\-/]+?(?:X(?P<gap>3/8|3/4|1-1/2))?(?P<back>LLBB|SLBB)?$")


class DesignRequest(InputModel):
    family: NonBlankString = Field(..., description="Catalog sheet to search, e.g. W_IPE_HEA_HEB, C, L, 2L, PTE_RECT, PTE_RED")
    options: PositiveCount = Field(..., description="Number N of alternatives: one calculation report each")
    separation: NonNegativeNumber | None = Field(
        None, description="Double angles (2L), required: gap between the angles (mm), 0 in contact, 9.5, 19.1 or 38.1")
    back_to_back: Literal["long", "short"] | None = Field(
        None, description="Unequal double angles, optional: long (LLBB) or short (SLBB) legs back to back; both compete if omitted")

    @model_validator(mode="after")
    def double_angle_data(self):
        if self.family != "2L" and (self.separation is not None or self.back_to_back is not None):
            raise ValueError("design.separation y design.back_to_back son solo para la hoja 2L.")
        if self.family == "2L" and self.separation is None:
            raise ValueError("Un diseño de 2L declara design.separation (mm): 0 en contacto, 9.5, 19.1 o 38.1.")
        if self.separation is not None and not any(abs(self.separation - mm) <= SEPARATION_TOLERANCE_MM
                                                   for mm in SEPARATIONS_MM.values()):
            raise ValueError(f"design.separation = {self.separation} mm no está en el catálogo: 0, 9.5, 19.1 o 38.1 mm.")
        return self

    def admits(self, name: str) -> bool:
        """Whether a shape of the sheet has the declared gap and, if given, the declared legs back to back."""
        if self.separation is None:
            return True
        match = DOUBLE_ANGLE.match(name)
        if match is None:
            return False
        gap = SEPARATIONS_MM[match["gap"] or ""]
        back = {"LLBB": "long", "SLBB": "short", None: None}[match["back"]]
        return abs(gap - self.separation) <= SEPARATION_TOLERANCE_MM and (self.back_to_back is None or back in (None, self.back_to_back))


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


DEMANDS = ("P", "Mx_3", "My_2", "Vy_2", "Vx_3")


def _demanding_first(base: dict) -> list[int]:
    """The order to try the cases of a candidate: the largest demands (relative to the largest of each kind) first."""
    listed = base.get("cases")
    cases: list[dict] = listed if isinstance(listed, list) else [base]
    largest = {k: max((abs(float(c.get(k, 0) or 0)) for c in cases), default=0.0) for k in DEMANDS}

    def weight(case):
        return sum(abs(float(case.get(k, 0) or 0)) / largest[k] for k in DEMANDS if largest[k] > 0)
    return sorted(range(len(cases)), key=lambda i: -weight(cases[i]))


def _passes(payload: dict, order: list[int], engine: SteelDesignEngine) -> bool:
    """A quick screen of a candidate: it stops at the first case that does not pass (the same engine, case by case)."""
    cases = prepare_cases(payload)
    return all(engine.run(cases[i][1]).status is Status.PASS for i in order)


def run_design(payload: dict, engine: SteelDesignEngine) -> dict:
    """{design, requested, found, evaluated, options}; each option has its rank, section, availability, cost and executions."""
    request, base = _request(payload)
    shapes = [shape for shape in engine.repository.sheet(request.family) if request.admits(shape.name)]
    if not shapes:
        raise ValidationError(f"La hoja {request.family} no existe en el catálogo o no tiene perfiles con los datos declarados.",
                              code="INVALID_DESIGN", details={"family": request.family})
    _, case = prepare_cases({**base, "section_name": shapes[0].name})[0]     # validates the input once, before the search
    priced = [(not shape.available, member_quantities(case.model_copy(update={"section_name": shape.name}), shape)["total"],
               shape.source.row if shape.source else 0, shape) for shape in shapes]
    priced.sort(key=lambda item: item[:3])
    options: list[dict] = []
    evaluated = 0
    order = _demanding_first(base)
    for unavailable, total, _, shape in priced:
        if len(options) == request.options:
            break
        evaluated += 1
        if not _passes({**base, "section_name": shape.name}, order, engine):
            continue
        executions = execute_payload({**base, "section_name": shape.name}, engine)      # the full verification of a candidate
        if overall_status([r for _, _, r in executions]) is Status.PASS:
            options.append({"rank": len(options) + 1, "section": shape.name, "available": not unavailable, "total": total,
                            "executions": executions})
    return {"design": request.model_dump(), "requested": request.options, "found": len(options), "evaluated": evaluated,
            "candidates": len(shapes), "options": options}
