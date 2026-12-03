"""Design of one member for one LRFD load combination: one check per required strength, their interaction, status.

Axes and signs of ETABS (docs/axes.md). P < 0: compression (Chapter E); P > 0: tension (Chapter D); Mx_3, My_2: flexure
(Chapter F), resolved on the principal axes w, z of single angles when F10 needs them; Vy_2, Vx_3: shear (Chapter G). Axial
force and flexure acting together, or flexure about two axes, add the interaction check (Chapter H).
case.composite sends each demand to Chapter I, which uses Chapters E, F and G where it refers to them.
Section stiffnesses (domain/stiffness.py) are reported whatever the demands.
"""
from .domain.composite.anchor import composite_anchor
from .domain.composite.common import uses_appendix_2
from .domain.composite.interaction import (
    composite_appendix_2_interaction,
    composite_i5,
    composite_method2,
    interaction_method,
)
from .domain.composite.members import (
    composite_compression,
    composite_flexure,
    composite_shear,
    composite_tension,
    second_order_demands,
)
from .domain.composite.wall import composite_wall_interaction
from .domain.compression import compression_strength
from .domain.coverage import (
    composite_obligations,
    discharge,
    flexure_obligations,
    interaction_obligations,
    required_obligations,
    shear_obligations,
)
from .domain.fire import fire_summary, is_elevated, uncovered_demands
from .domain.flexure import flexure_demands, flexure_strength
from .domain.interaction import (
    COMBINED,
    amplified_cb_case,
    combined_strength,
    tension_cb_factor,
)
from .domain.interaction_diagram import interaction_diagrams
from .domain.requirements import member_requirements, missing, unmet
from .domain.serviceability import deflection_checks
from .domain.shear import shear_strength
from .domain.speedcore import (
    c_wall_compression,
    c_wall_flexure,
    c_wall_interaction,
    c_wall_shear,
    c_wall_tension,
    coupling_beam_axial,
    coupling_beam_flexure,
    coupling_beam_shear,
    wall_fire,
)
from .domain.stiffness import member_stiffness
from .domain.tension import tension_strength
from .domain.validation import section_inconsistencies, validate_case, validate_section
from .errors import (
    IncompleteSectionDataError,
    RuleNotImplementedError,
    SectionNotFoundError,
)
from .models import Check, DesignResult, Obligation, Status, SteelCase, worst_status
from .sections.geometry import (
    build_box_section,
    build_c_wall_section,
    build_coupling_beam_section,
    build_custom_section,
    build_wall_section,
)
from .sections.models import Section
from .sections.repository import SectionRepository


class SteelDesignEngine:
    def __init__(self, repository: SectionRepository):
        self.repository = repository

    def _catalog(self, name: str) -> Section:
        section = self.repository.get(name)
        if section is None:
            raise SectionNotFoundError(f"No se encontró la sección {name} en el catálogo.", details={"section": name})
        return validate_section(section)

    def section_for(self, case: SteelCase) -> Section:
        if case.custom_section is not None:
            return validate_section(build_custom_section(case))
        if case.composite is not None and case.composite.kind == "wall":
            return validate_section(build_wall_section(case))
        if case.composite is not None and case.composite.box is not None:
            return validate_section(build_box_section(case))
        if case.composite is not None and case.composite.kind == "c_wall":
            return validate_section(build_c_wall_section(case))
        if case.composite is not None and case.composite.kind == "coupling_beam":
            return validate_section(build_coupling_beam_section(case))
        return self._catalog(case.section_name)

    def _check(self, check_id, chapter, demand, unit, obligations, compute, section, inconsistent) -> Check:
        common = dict(id=check_id, chapter=chapter, demand=demand, unit=unit, obligations=obligations)
        if inconsistent:
            return Check(**common, status=Status.INCOMPLETE, errors=[{
                "code": "CATALOG_DATA_INCONSISTENT", "message": "Datos del catálogo incoherentes con su definición; "
                "revise el perfil antes de calcular.", "details": {"section": section.name, "issues": inconsistent}}])
        try:
            result = compute()
        except (RuleNotImplementedError, IncompleteSectionDataError) as exc:
            return Check(**common, status=Status.INCOMPLETE, errors=[exc.to_dict()])
        unmet = discharge(obligations, section, result)
        violated = [r for r in result["requirements"] if not r["satisfied"]]
        capacity = {"kN": result.get("available_kN"), "kN·m": result.get("available_kNm"), "–": 1.0}[unit]
        if unit == "–":
            common["demand"] = demand = result["ratio"]
        ratio = demand / capacity
        if violated or (not unmet and ratio > 1.0):
            status = Status.FAIL
        else:
            status = Status.INCOMPLETE if unmet else Status.PASS
        errors = ([{"code": "UNMET_OBLIGATION", "id": o.id, "provision": o.provision} for o in unmet]
                  + [{"code": "REQUIREMENT_NOT_MET", **r} for r in violated])
        return Check(**common, status=status, capacity=capacity, ratio=ratio, result=result, errors=errors)

    def _flexure_case(self, case: SteelCase, section: Section) -> tuple[SteelCase, dict | None]:
        """H1.2: Cb amplified by axial tension when the user asks for it."""
        if not (case.P > 0 and case.flexure and case.flexure.tension_cb_amplification):
            return case, None
        if is_elevated(case):                # Decision DA4-6: Appendix 4 does not define Pey(T); without amplification it is conservative
            return case, {"applies": False, "reason": "en incendio no se amplifica Cb (decisión DA4-6)."}
        try:
            factor = tension_cb_factor(case, section)
        except IncompleteSectionDataError as exc:
            return case, {"applies": False, "reason": str(exc)}
        return (amplified_cb_case(case, factor) if factor["applies"] else case), factor

    def run(self, case: SteelCase) -> DesignResult:
        case = validate_case(case)
        section = self.section_for(case)
        inconsistent = section_inconsistencies(section)
        if case.condition == "construction":
            # I3.1b: before the concrete works, the steel section alone resists (Chapters F, G and H), whatever the member.
            steel = case.model_copy(update={"composite": None, "tau_b": None})
            checks = self._steel_checks(steel, section, inconsistent)
            return DesignResult(section=section.name, family=section.type, status=self._status(checks), condition=case.condition,
                                checks=checks, requirements={"materials": [], "geometry": [], "seismic": []},
                                serviceability=deflection_checks(case.serviceability, section, self._catalog),
                                section_data=section.model_dump(mode="json", exclude_none=True))
        if case.condition == "fire":
            return self._result(case, section, self._fire_checks(case, section, inconsistent), inconsistent)
        if case.composite and case.composite.second_order:
            try:
                case, info = second_order_demands(case, section)
            except (RuleNotImplementedError, IncompleteSectionDataError) as exc:
                failed = Check(id="axial", chapter="I", demand=0.0, unit="kN", status=Status.INCOMPLETE, errors=[exc.to_dict()])
                return self._result(case, section, [failed], inconsistent)
            composite_checks = self._composite_checks(case, section, inconsistent)
            note = (f"Apéndice 8.1: B1 = {info['B1']:.3f}, B2 = {info['B2']:.3f}; P = {info['P_kN']:.1f} kN, "
                    f"Mr = {info['Mr_kNm']:.1f} kN·m (A-8-1, A-8-2).")
            for check in composite_checks:
                if check.result:
                    check.result["notes"].append(note)
                    check.result["second_order"] = info
            return self._result(case, section, composite_checks, inconsistent)
        if case.composite:
            return self._result(case, section, self._composite_checks(case, section, inconsistent), inconsistent)
        return self._result(case, section, self._steel_checks(case, section, inconsistent), inconsistent)

    def _steel_checks(self, case: SteelCase, section: Section, inconsistent) -> list[Check]:
        checks = []
        if case.P:
            chapter = "E" if case.P < 0 else "D"
            compute = ((lambda: compression_strength(case, section, catalog=self._catalog)) if chapter == "E"
                       else (lambda: tension_strength(case, section)))
            checks.append(self._check("axial", chapter, abs(case.P), "kN", required_obligations(case, section),
                                      compute, section, inconsistent))
        flexure_case, cb_factor = self._flexure_case(case, section)
        try:
            demands = flexure_demands(case, section)
        except (RuleNotImplementedError, IncompleteSectionDataError) as exc:
            demands = []
            checks += [Check(id=f"flexure_{axis}", chapter="F", demand=abs(moment), unit="kN·m", status=Status.INCOMPLETE,
                             errors=[exc.to_dict()]) for axis, moment in (("x_3", case.Mx_3), ("y_2", case.My_2)) if moment]
        for axis, moment in demands:
            if moment:
                check = self._check(
                    f"flexure_{axis}", "F", moment, "kN·m", flexure_obligations(case, section, axis),
                    lambda axis=axis: flexure_strength(flexure_case, section, axis, catalog=self._catalog),
                    section, inconsistent)
                if cb_factor and check.result:
                    check.result["notes"].append(_cb_note(cb_factor))
                    check.result["inputs"]["H1_2_Cb_factor"] = cb_factor.get("factor")
                checks.append(check)
        for axis, shear in (("y_2", case.Vy_2), ("x_3", case.Vx_3)):
            if shear:
                checks.append(self._check(f"shear_{axis}", "G", abs(shear), "kN", shear_obligations(section, axis),
                                          lambda axis=axis: shear_strength(case, section, axis),
                                          section, inconsistent))
        combined = [c for c in checks if c.id in COMBINED]
        if len(combined) > 1:
            checks.append(self._check("interaction", "H", 0.0, "–", interaction_obligations(case, section),
                                      lambda: combined_strength(case, section, combined), section, []))
        return checks

    def _composite_checks(self, case: SteelCase, section: Section, inconsistent) -> list[Check]:
        """Chapter I: negative flexure of a beam is Chapter F (I3.2b); steel-only shear is Chapter G (I4.1(a), I4.3)."""
        checks = []
        kind = case.composite.kind
        if kind in {"c_wall", "coupling_beam"}:
            return self._guide_member_checks(case, section, inconsistent)
        if case.P:
            compute = ((lambda: composite_compression(case, section, lambda: compression_strength(
                case, section, catalog=self._catalog))) if case.P < 0 else (lambda: composite_tension(case, section)))
            checks.append(self._check("axial", "I", abs(case.P), "kN", composite_obligations(case, "axial"), compute,
                                      section, inconsistent))
        flexure_case, _ = self._flexure_case(case, section)
        for axis, moment in (("x_3", case.Mx_3), ("y_2", case.My_2)):
            if moment:
                steel = lambda axis=axis: flexure_strength(flexure_case, section, axis, catalog=self._catalog)  # noqa: E731
                negative = kind == "beam" and case.Mx_3 < 0 and axis == "x_3"     # the slab is on the +2 face
                obligations = flexure_obligations(case, section, axis) if negative else composite_obligations(case, "flexure")
                checks.append(self._check(
                    f"flexure_{axis}", "F" if negative else "I", abs(moment), "kN·m", obligations,
                    lambda axis=axis, steel=steel: composite_flexure(flexure_case, section, axis, steel),
                    section, inconsistent))
        for axis, shear in (("y_2", case.Vy_2), ("x_3", case.Vx_3)):
            if shear:
                steel = lambda axis=axis: shear_strength(case, section, axis)  # noqa: E731
                chapter_i = kind in {"filled", "wall"}
                obligations = composite_obligations(case, "shear") if chapter_i else shear_obligations(section, axis)
                checks.append(self._check(
                    f"shear_{axis}", "I" if chapter_i else "G", abs(shear), "kN", obligations,
                    lambda axis=axis, steel=steel: composite_shear(case, section, axis, steel), section, inconsistent))
        combined = [c for c in checks if c.id in COMBINED]
        if len(combined) > 1:
            method, replaced = interaction_method(case, section, combined)
            requested = case.composite.interaction
            if method == "H1":
                check = self._check("interaction", "H", 0.0, "–", interaction_obligations(case, section),
                                    lambda: combined_strength(case, section, combined), section, [])
                if replaced and check.result:
                    check.result["notes"].append(f"Se pidió {case.composite.interaction}, pero el relleno tiene barras (Asr ≠ 0): "
                                                 "se usa H1.1 (DI-22).")
                if uses_appendix_2(case, section) and check.result:
                    check.result["notes"].append(
                        "Alta resistencia sin compresión: el Apéndice 2, 2.1.4, solo trata compresión con flexión; se usa H1.1 "
                        "con la resistencia a flexión del Apéndice 2 (DI-22)."
                    )
                checks.append(check)
            else:
                mode, provision, method_strength = {
                    "I5": ("I5", "I5(b)", composite_i5), "M2": ("M2", "Commentary I5", composite_method2),
                    "M2S": ("M2", "Commentary I5", composite_method2), "wall": ("I5c", "I5(c)", composite_wall_interaction),
                    "A2": ("A2", "Apéndice 2, 2.1.4", composite_appendix_2_interaction)}[method]
                obligations = [Obligation(id=mode, provision=provision, reason="Interacción de fuerza axial y flexión.")]
                check = self._check(
                    "interaction", "I", 0.0, "–", obligations, lambda: method_strength(case, section, combined), section, []
                )
                if method == "A2" and requested and check.result:
                    check.result["notes"].append(
                        f"Se pidió {requested}, pero rige el Apéndice 2 por los materiales de alta resistencia (DI-22)."
                    )
                checks.append(check)
        if case.composite.anchor and case.composite.anchor.Qrv + case.composite.anchor.Qrt > 0:
            obligations = [Obligation(id="V" if case.composite.anchor.type == "channel" else "Q", provision="I8.3",
                                      reason="Resistencia de un anclaje de componente.")]
            checks.append(self._check("anchor", "I", 0.0, "–", obligations, lambda: composite_anchor(case, section),
                                      section, []))
        return checks

    def _fire_checks(self, case: SteelCase, section: Section, inconsistent) -> list[Check]:
        """Appendix 4, 4.2.4d. Each chapter applies the temperature; the demands of a composite member without a rule there stay
        INCOMPLETE."""
        if case.composite is None:
            return self._steel_checks(case, section, inconsistent)
        uncovered = uncovered_demands(case)
        checks = self._composite_checks(case.model_copy(update=dict.fromkeys(uncovered, 0.0)), section, inconsistent)
        for name in uncovered:
            check_id, unit, demand = _FIRE_CHECKS[name]
            error = {
                "code": "FIRE_NOT_COVERED",
                "provision": "Apéndice 4, 4.2.4d",
                "message": f"Sin método a más de 200 °C para {name} en composite.kind = {case.composite.kind} (Apéndice 4, "
                "4.2.4d; decisión DA4-1).",
            }
            checks.append(Check(id=check_id, chapter="I", demand=abs(getattr(case, name)), unit=unit, status=Status.INCOMPLETE,
                                obligations=composite_obligations(case, demand), errors=[error]))
        if case.composite.fire is not None:
            obligations = [
                Obligation(id="FIRE", provision="AISC Design Guide 38, Cap. 6", reason="Revisiones opcionales del muro bajo incendio.")
            ]
            checks.append(self._check("fire", "I", 0.0, "–", obligations, lambda: wall_fire(case, section), section, []))
        return checks

    def _guide_member_checks(self, case: SteelCase, section: Section, inconsistent) -> list[Check]:
        """C-shaped walls and coupling beams, by the plastic distribution that Design Guide 38 writes out."""
        checks = []
        wall = case.composite.kind == "c_wall"
        flexure, shear = (c_wall_flexure, c_wall_shear) if wall else (coupling_beam_flexure, coupling_beam_shear)
        if case.P:
            compute = (lambda: c_wall_compression(case, section)) if case.P < 0 else (lambda: c_wall_tension(case, section))
            if not wall:
                compute = lambda: coupling_beam_axial(case, section)  # noqa: E731
            checks.append(self._check("axial", "I", abs(case.P), "kN", composite_obligations(case, "axial"), compute,
                                      section, inconsistent))
        for axis, moment in (("x_3", case.Mx_3), ("y_2", case.My_2)):
            if moment:
                checks.append(self._check(f"flexure_{axis}", "I", abs(moment), "kN·m", composite_obligations(case, "flexure"),
                                          lambda axis=axis: flexure(case, section, axis), section, inconsistent))
        for axis, value in (("y_2", case.Vy_2), ("x_3", case.Vx_3)):
            if value:
                checks.append(self._check(f"shear_{axis}", "I", abs(value), "kN", composite_obligations(case, "shear"),
                                          lambda axis=axis: shear(case, section, axis), section, inconsistent))
        combined = [c for c in checks if c.id in COMBINED]
        if wall and len(combined) > 1:
            obligations = [Obligation(id="I5c", provision="I5(c)", reason="Interacción de fuerza axial y flexión.")]
            checks.append(self._check("interaction", "I", 0.0, "–", obligations, lambda: c_wall_interaction(case, section, combined),
                                      section, []))
        return checks

    @staticmethod
    def _status(checks: list[Check]) -> Status:
        return worst_status(c.status for c in checks)

    def _result(self, case: SteelCase, section: Section, checks: list[Check], inconsistent) -> DesignResult:
        status = self._status(checks)
        requirements = member_requirements(case, section, checks)
        if status == Status.PASS and unmet(requirements):
            status = Status.FAIL                      # PASS only with every requirement met
        elif status == Status.PASS and missing(requirements):
            status = Status.INCOMPLETE
        stiffness = ({"error": "Datos del catálogo incoherentes con su definición; revise el perfil."} if inconsistent
                     else member_stiffness(case, section, catalog=self._catalog))
        return DesignResult(
            section=section.name,
            family=section.type,
            status=status,
            condition=case.condition,
            checks=checks,
            stiffness=stiffness,
            requirements=requirements,
            serviceability=deflection_checks(case.serviceability, section, self._catalog),
            interaction_diagrams=interaction_diagrams(case, section, checks),
            fire=fire_summary(case),
            section_data=section.model_dump(mode="json", exclude_none=True),
        )


_FIRE_CHECKS = {
    "P": ("axial", "kN", "axial"),
    "Mx_3": ("flexure_x_3", "kN·m", "flexure"),
    "My_2": ("flexure_y_2", "kN·m", "flexure"),
    "Vy_2": ("shear_y_2", "kN", "shear"),
    "Vx_3": ("shear_x_3", "kN", "shear"),
}


def _cb_note(factor: dict) -> str:
    if not factor["applies"]:
        return f"H1.2 no aplicado: {factor['reason']}"
    return (f"H1.2: Cb = {factor['Cb_user']:g} · √(1 + Pr/Pey) = {factor['Cb']:.3f} "
            f"(Pey = {factor['Pey_N'] / 1000:.1f} kN, H1-2).")
