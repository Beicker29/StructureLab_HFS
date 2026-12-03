"""AISC 341-22, first stage: width-to-thickness of ductile members (Tables D1.1a, D1.1b) and brace slenderness.

Expected values: tests/fixtures/aisc_341/reference.json from tests/oracles/aisc_341_d1.py (independent of the package).
"""
import json

import pytest
from conftest import ROOT

from structurelab_hfs.execution import execute_payload
from structurelab_hfs.models import Status

REFERENCE = json.loads((ROOT / "tests/fixtures/aisc_341/reference.json").read_text(encoding="utf-8"))["cases"]
REL = 1e-9


def payload(ref: dict) -> dict:
    classification = {"member_role": ref["role"], "system": ref["system"],
                      "seismic_level": {"SMF": "special", "SCBF": "special", "EBF": "special", "IMF": "intermediate"}.get(ref["system"],
                                                                                                                         "ordinary")}
    for key in ("configuration", "link_length"):
        if ref[key] is not None:
            classification["brace_configuration" if key == "configuration" else key] = ref[key]
    data = {"classification": classification, "section_name": ref["section"], "material": ref["material"],
            "flexure": {"tension_flange_holes": False}}
    if ref["P"]:
        data["P"] = ref["P"]
    else:
        data["Vy_2"] = 10.0                               # a demand; P = 0 keeps Ca = 0
    lengths = ref["lengths"] or (3000, 3000)
    data["lengths"] = {"Lx_3": lengths[0], "Ly_2": lengths[1], "Lz_1": lengths[1]}
    if ref["P"] > 0:
        data["tension"] = {"An_Ag": 1.0, "U": 1.0}
    if ref["section"].startswith("2L"):
        data["double_angle_e6"] = {"connectors": "welded", "a": 500, "end_connection_welded_or_pretensioned": True}
    return data


@pytest.mark.parametrize("case_id", sorted(REFERENCE))
def test_limits_match_independent_calculation(engine, case_id):
    ref = REFERENCE[case_id]
    (_, _, result), = execute_payload(payload(ref), engine)
    rows = result.requirements["seismic"]
    elements = [r for r in rows if "caso" in r["provision"]]
    assert len(elements) == len(ref["elements"]), rows
    for row, expected in zip(elements, ref["elements"]):
        assert f"caso {expected['case']}," in row["provision"]
        assert row["value"] == pytest.approx(float(expected["ratio"]), rel=REL)
        assert row["limit_value"] == pytest.approx(float(expected["limit"]), rel=REL)
        assert (row["status"] == "cumple") == expected["satisfied"]
        assert ("ductilidad alta" if expected["level"] == "high" else "ductilidad moderada") in row["description"]
    if "slenderness" in ref:
        slender = next(r for r in rows if r["description"].startswith("Esbeltez de la riostra"))
        assert slender["value"] == pytest.approx(float(ref["slenderness"]["ratio"]), rel=REL)
        assert slender["limit_value"] == pytest.approx(float(ref["slenderness"]["limit"]), rel=REL)
    met = all(e["satisfied"] for e in ref["elements"]) and ref.get("slenderness", {}).get("satisfied", True)
    if not met:                                           # a binding requirement not met is never a PASS
        assert result.status is not Status.PASS


def test_a_requirement_not_met_is_a_fail(engine):
    ref = REFERENCE["W14X90-IMF-beam"]                    # bf/2tf = 10.2 > λmd
    (_, _, result), = execute_payload(payload(ref), engine)
    assert result.status is Status.FAIL and result.check("shear_y_2").status is Status.PASS


def test_k_braced_frames_are_not_permitted(engine):
    data = payload(REFERENCE["PTE75X75X6MM-SCBF-brace"])
    data["classification"]["brace_configuration"] = "K"
    (_, _, result), = execute_payload(data, engine)
    row = next(r for r in result.requirements["seismic"] if r["description"] == "Configuración de la riostra")
    assert row["status"] == "no_cumple" and "F2.4c" in row["provision"] and result.status is Status.FAIL


def test_systems_without_member_limits_say_so(engine):
    data = payload(REFERENCE["W14X90-IMF-beam"])
    data["classification"] = {"member_role": "beam", "seismic_level": "ordinary", "system": "OMF"}
    (_, _, result), = execute_payload(data, engine)
    (row,) = result.requirements["seismic"]
    assert row["status"] == "no_aplica" and result.status is Status.PASS


def test_a_material_without_ry_is_incomplete(engine):
    data = payload(REFERENCE["W14X257-SMF-column"])
    from structurelab_hfs.models import SteelCase
    case = SteelCase(**{**{k: v for k, v in data.items() if k != "material"}, "material": {"Fy": 345, "Fu": 448}})
    result = engine.run(case)
    assert result.requirements["seismic"][0]["status"] == "sin_dato" and result.status is Status.INCOMPLETE


@pytest.mark.parametrize("classification, message", [
    ({"member_role": "brace", "seismic_level": "special", "system": "SCBF"}, "brace_configuration es obligatorio"),
    ({"member_role": "truss_chord", "seismic_level": "special", "system": "STMF"}, "special_segment es obligatorio"),
    ({"member_role": "link", "seismic_level": "special", "system": "EBF"}, "link_length es obligatorio"),
    ({"member_role": "beam", "seismic_level": "special", "system": "SMF", "brace_configuration": "X"}, "solo se declara"),
    ({"member_role": "beam", "seismic_level": "ordinary", "system": "C-OCBF"}, "system"),
])
def test_classification_fields_where_the_provisions_need_them(engine, classification, message):
    data = payload(REFERENCE["W14X90-IMF-beam"]) | {"classification": classification}
    with pytest.raises(Exception, match=message):
        execute_payload(data, engine)


def test_stmf_chords_outside_the_special_segment(engine):
    data = payload(REFERENCE["W14X90-IMF-beam"]) | {"classification": {"member_role": "truss_chord", "seismic_level": "special",
                                                                        "system": "STMF", "special_segment": False}}
    (_, _, result), = execute_payload(data, engine)
    assert [r["status"] for r in result.requirements["seismic"]] == ["no_aplica"]


def test_the_report_has_the_seismic_requirements(engine):
    from structurelab_hfs.reporting.document import report_blocks
    from structurelab_hfs.reporting.text import render_text
    text = render_text(report_blocks(execute_payload(payload(REFERENCE["W14X257-SMF-column"]), engine)))
    assert "### 4.3 Requisitos sísmicos de los miembros (AISC 341-22)" in text
    assert "AISC 341-22 Tabla D1.1b, caso 7, E3.5a" in text and "Ala: bf/2tf, ductilidad alta" in text
