"""Appendix 6 bracing and AISC 341-22 D1.2 against the independent oracle (tests/oracles/appendix_6.py) and the Seismic
Design Manual, 4th Ed., Examples 4.3.3 and 4.3.4."""
import json
from pathlib import Path

import pytest

from structurelab_hfs.codes.aisc_341_22 import members as seismic_eq
from structurelab_hfs.codes.aisc_360_22 import appendix_6 as eq
from structurelab_hfs.execution import execute_payload
from structurelab_hfs.reporting.document import report_blocks
from structurelab_hfs.reporting.text import render_text

REFERENCE = json.loads((Path(__file__).parent / "fixtures/appendix_6/reference.json").read_text(encoding="utf-8"))["cases"]
GRAVITY = {"member_role": "beam", "seismic_level": "nsrs", "system": "GRAVITY"}
TOL = 1e-4                                      # the longest unbraced length comes from a bisection in both


def payload(spec: dict) -> dict:
    """The oracle member as the importer leaves it: one case per station, with its element and combination."""
    cases = [{"name": f"{name} · x = {x}", "P": float(p), "Mx_3": float(m),
              "station": {"element": "1", "combination": name, "x": float(x)}}
             for name, points in spec["diagrams"].items() for x, p, m in points if p or m]
    classification = ({"member_role": "beam", "seismic_level": "special", "system": "SMF"} if spec.get("Ry") else GRAVITY)
    return {"classification": classification, "section_name": spec["name"], "material": "ASTM A572 Gr 50",
            "flexure": {"tension_flange_holes": False, "Cb": 1.0},
            "lengths": {"Lx_3": float(spec["Lx_3"]), "Ly_2": float(spec["Ly_2"]), "Lz_1": float(spec["Lz_1"])},
            "quantities": {"fabricated_length": float(spec["L"])}, "cases": cases}


def bracing_of(engine, spec):
    return execute_payload(payload(spec), engine)[0][2].bracing


@pytest.mark.parametrize("key", sorted(REFERENCE))
def test_bracing_matches_the_oracle(engine, key):
    expected = REFERENCE[key]
    bracing = bracing_of(engine, expected["spec"])
    assert bracing["status"] == "calculado"
    for direction in bracing["directions"]:
        oracle = expected["directions"][direction["id"]]
        if oracle is None:
            assert direction["status"] == "no_aplica"
            continue
        for kind, want in oracle.items():
            got = direction["types"][kind]
            if want is None:
                assert got["status"] == "no_aplica", (key, direction["id"], kind)
                continue
            assert got["status"] == "calculado", (key, direction["id"], kind, got)
            if "beta_T" in want:                                       # torsional point bracing
                row = got["strength"]
                for field in ("strength", "beta_T", "beta_sec", "Mr_kNm", "Mr_Cb_kNm"):
                    assert row[field] == pytest.approx(float(want[field]), rel=TOL), (key, field)
                assert row["n"] == want["n"] and row["combination"] == want["combination"]
                assert (row["stiffness"] is None) == (want["stiffness"] is None)
                if want["stiffness"] is not None:
                    assert row["stiffness"] == pytest.approx(float(want["stiffness"]), rel=TOL)
                continue
            for part in ("strength", "stiffness"):
                row, ref = got[part], want[part]
                assert row["section"] == ref["section"] and row["combination"] == ref["combination"], (key, kind, part)
                assert row["x_mm"] == pytest.approx(float(ref["x_mm"])), (key, kind, part)
                assert row[part] == pytest.approx(float(ref[part]), rel=TOL), (key, direction["id"], kind, part)
                if ref["Cd"] is not None:
                    assert row["Cd"] == float(ref["Cd"])


def test_d1_2_spacing_and_hinge_bracing_against_the_oracle(engine):
    expected = REFERENCE["smf-beam-W24X76"]
    executions = execute_payload(payload(expected["spec"]), engine)
    row = next(r for r in executions[0][2].requirements["seismic"] if r["description"].startswith("Separación"))
    assert row["limit_value"] == pytest.approx(float(expected["d1_2"]["Lb_max_mm"]), rel=1e-9)
    assert row["value"] == 2032 and row["status"] == "cumple" and "D1.2b, E3.4b" in row["provision"]
    hinge = executions[0][2].bracing["hinge"]
    assert hinge["clause"] == "E3.4b"
    assert hinge["Pr_kN"] == pytest.approx(float(expected["d1_2"]["hinge_Pr_kN"]), rel=1e-9)
    assert hinge["Mr_torsional_kNm"] == pytest.approx(float(expected["d1_2"]["hinge_Mr_kNm"]), rel=1e-9)


def test_seismic_design_manual_4_3_3_lateral_bracing():
    """W24X76, A992 (Ry = 1.1), Lb = 6.67 ft: Lb max = 7.26 ft, Mr = 11,000 kip-in, Pbr = 9.48 kips, beta_br = 79.0 kip/in."""
    spacing = seismic_eq.beam_bracing_spacing("high", ry=1.92, E=29000.0, Ry=1.1, Fy=50.0)
    assert spacing["limit"] / 12 == pytest.approx(7.26, rel=0.01)
    mr = seismic_eq.expected_flexural_strength(Ry=1.1, Fy=50.0, Z=200.0)
    point = eq.beam_point(Mr=mr, Cd=1.0, ho=23.2, Lbr=6.67 * 12)
    assert mr == pytest.approx(11000, rel=0.01)
    assert point["strength"] == pytest.approx(9.48, rel=0.01) and point["stiffness"] == pytest.approx(79.0, rel=0.01)


def test_seismic_design_manual_4_3_4_torsional_bracing():
    """Same beam, L = 30 ft, n = 4, Iy = 82.5 in4, stiffener 1-1/4 x 4.28 in: beta_T = 21,800, beta_sec = 34,700 and
    beta_br = 58,600 kip-in/rad; braces at the hinges for 0.06·Ry·Fy·Z = 660 kip-in (D1-5)."""
    out = eq.torsional_point(Mr=11000.0, Mr_Cb=11000.0, L=360.0, n=4, E=29000.0, Iyeff=82.5, Lbr=80.0, ho=23.2)
    beta_sec = eq.web_distortional_stiffness(E=29000.0, ho=23.2, tw=0.440, tst=1.25, bs=4.28)
    assert out["beta_T"] == pytest.approx(21800, rel=0.01) and beta_sec == pytest.approx(34700, rel=0.01)
    assert eq.torsional_brace_stiffness(beta_T=out["beta_T"], beta_sec=beta_sec) == pytest.approx(58600, rel=0.01)
    assert seismic_eq.hinge_torsional_brace_strength(Ry=1.1, Fy=50.0, Z=200.0) == pytest.approx(660, rel=0.01)
    assert eq.torsional_brace_stiffness(beta_T=2.0, beta_sec=1.0) is None             # web distortion: not effective


def test_no_braces_without_shorter_lengths_and_no_bracing_without_the_fabricated_length(engine):
    spec = {**REFERENCE["beam-W18X35"]["spec"], "Ly_2": "8000", "Lz_1": "8000"}
    assert all(d["status"] == "no_aplica" for d in bracing_of(engine, spec)["directions"])
    data = payload(REFERENCE["beam-W18X35"]["spec"])
    del data["quantities"]
    bracing = execute_payload(data, engine)[0][2].bracing
    assert bracing["status"] == "sin_dato" and "fabricated_length" in bracing["reason"]


def test_bracing_never_changes_the_status(engine):
    spec = REFERENCE["beam-W18X35"]["spec"]
    executions = execute_payload(payload(spec), engine)
    without = execute_payload({**payload(spec), "quantities": {"fabricated_length": 2000.0}}, engine)
    assert [r.status for *_, r in executions] == [r.status for *_, r in without]


def test_the_report_has_the_bracing_chapter(engine):
    executions = execute_payload(payload(REFERENCE["smf-beam-W24X76"]["spec"]), engine)
    text = render_text(report_blocks(executions))
    for words in ("## 11. Arriostramientos (AISC 360-22, Apéndice 6)",
                  "### 11.2 Arriostramiento lateral en la dirección 3", "Arriostramiento puntual", "A-6-8a (φ = 0.75)",
                  "Mr = Ry·Fy·Z", "Arriostres junto a las rótulas plásticas (AISC 341-22 D1.2c)", "AISC 341-22 D1.2c, Ec. D1-4",
                  "Responsabilidad del analista (D1.2a(a), DS341-11)", "## 12. Revisión de capacidad a momento torsional"):
        assert words in text, words
    assert text.index("## 13. Peso, área superficial y costo del perfil") < text.index("## 14. Índices DCR")


@pytest.mark.parametrize("classification, words", [
    ({"member_role": "beam", "seismic_level": "intermediate", "system": "IMF"}, "ductilidad moderada"),
    ({"member_role": "beam", "seismic_level": "special", "system": "SCBF", "brace_configuration": "inverted_V"},
     "ductilidad moderada"),
    ({"member_role": "beam", "seismic_level": "special", "system": "SMF"}, "ductilidad alta"),
])
def test_d1_2_applies_to_the_braced_beams_of_each_system(engine, classification, words):
    data = payload(REFERENCE["beam-W18X35"]["spec"]) | {"classification": classification}
    rows = execute_payload(data, engine)[0][2].requirements["seismic"]
    row = next(r for r in rows if r["description"].startswith("Separación"))
    assert words in row["description"] and row["value"] == 2000
    moderate = words == "ductilidad moderada"
    assert row["limit_value"] == pytest.approx((0.17 if moderate else 0.086) * 31.0 * 200000 / (1.1 * 345), rel=0.01)


def test_d1_2_is_not_asked_of_columns_or_scbf_beams_outside_v_bracing(engine):
    for classification in ({"member_role": "column", "seismic_level": "special", "system": "SMF"},
                           {"member_role": "beam", "seismic_level": "special", "system": "SCBF", "brace_configuration": "X"}):
        data = payload(REFERENCE["beam-W18X35"]["spec"]) | {"classification": classification}
        rows = execute_payload(data, engine)[0][2].requirements["seismic"]
        assert not any(r["description"].startswith("Separación") for r in rows)


def test_d1_2_is_pending_for_shapes_other_than_i_and_channels(engine):
    data = {**payload(REFERENCE["beam-W18X35"]["spec"]), "section_name": "PTE200X200X7MM", "material": "ASTM A500 Gr C (SREC)",
            "classification": {"member_role": "beam", "seismic_level": "special", "system": "SMF"}}
    row = next(r for r in execute_payload(data, engine)[0][2].requirements["seismic"] if r["description"].startswith("Separación"))
    assert row["status"] == "falta_implementacion"
