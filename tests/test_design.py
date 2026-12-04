"""Weight, surface area and cost of a member (not AISC 360) and the design search over one catalog sheet."""
import json
import re
import subprocess
import sys
from pathlib import Path

import openpyxl
import pytest
from conftest import CATALOG, CLASSIFICATION
from frozen_examples import frozen, frozen_payload

from structurelab_hfs.design import run_design
from structurelab_hfs.engine import SteelDesignEngine
from structurelab_hfs.errors import ValidationError
from structurelab_hfs.execution import execute_payload, overall_status
from structurelab_hfs.models import Status
from structurelab_hfs.reporting.document import report_blocks
from structurelab_hfs.reporting.text import render_text
from structurelab_hfs.sections.repository import SectionRepository

COST = {"currency": "COP", "steel_per_kg": 6500, "surface_treatment_per_m2": 9000, "anticorrosive_per_m2": 18000,
        "finish_per_m2": 14000}
BEAM = {**CLASSIFICATION, "section_name": "W18X35", "material": "ASTM A572 Gr 50", "flexure": {"tension_flange_holes": False},
        "lengths": {"Lx_3": 8000, "Ly_2": 2000, "Lz_1": 2000}, "Mx_3": 200}


def catalog_row(sheet: str, shape: str) -> dict:
    """The row of the workbook itself, read without the package (independent of the loader)."""
    rows = openpyxl.load_workbook(CATALOG, read_only=True, data_only=True)[sheet].iter_rows(values_only=True)
    headers = [str(h).strip() if h is not None else None for h in next(rows)]
    return next(dict(zip(headers, row)) for row in rows if row[0] == shape)


def test_catalog_reads_weight_perimeter_and_availability(sections):
    row = catalog_row("W_IPE_HEA_HEB", "W18X35")
    assert sections["W18X35"].weight == row["W"] and sections["W18X35"].perimeter == row["PB"]
    assert row["disponibilidad"] == "No disponible" and sections["W18X35"].available is False
    assert all(s.perimeter is None for s in sections.values() if s.source.sheet.startswith("PTE"))   # the PTE sheets have no PB


def test_quantities_and_cost_by_hand(engine):
    row = catalog_row("W_IPE_HEA_HEB", "W18X35")
    (_, _, result), = execute_payload({**BEAM, "quantities": {"fabricated_length": 8000}, "cost": COST}, engine)
    q = result.quantities
    weight, area = row["W"] * 8.0, row["PB"] * 8000 / 1e6         # kg, m²
    assert q["weight_kg"] == pytest.approx(weight) and q["area_m2"] == pytest.approx(area)
    assert q["costs"]["steel"] == pytest.approx(weight * 6500)
    assert q["total"] == pytest.approx(weight * 6500 + area * (9000 + 18000 + 14000))
    assert result.status == Status.PASS                           # the cost never changes the status


def test_without_quantities_only_the_per_metre_values(engine):
    (_, _, result), = execute_payload(BEAM, engine)
    assert result.quantities["weight_per_m"] == 52 and "weight_kg" not in result.quantities
    text = render_text(report_blocks([(None, *execute_payload(BEAM, engine)[0][1:])]))
    assert "## 13. Peso, área superficial y costo del perfil" in text and "Costo no declarado" in text
    assert "Costo del perfil:" not in text


def test_report_has_the_cost_on_the_first_page_and_in_chapter_13(engine):
    executions = execute_payload({**BEAM, "quantities": {"fabricated_length": 8000}, "cost": COST}, engine)
    text = render_text(report_blocks(executions))
    first_page = text.split("## 1.")[0]
    assert "Costo del perfil: 3,189,440.00 COP" in first_page and "Peso=416.000 kg" in first_page
    chapter = text[text.index("## 13. Peso, área superficial y costo del perfil"):text.index("## 14. Índices DCR")]
    assert chapter.rstrip().endswith("Costo total del perfil                                        3,189,440.00")   # before the DCR


def test_the_cost_of_a_catalog_shape_without_perimeter_is_an_error(engine):
    payload = frozen_payload("rectangular_hss.json")                  # quantities.fabricated_length 3000: the D1 note, no cost
    q = execute_payload(payload, engine)[0][2].quantities
    assert q["length_mm"] == 3000 and q["weight_kg"] == pytest.approx(q["weight_per_m"] * 3) and q["area_m2"] is None
    with pytest.raises(ValidationError) as error:
        execute_payload(payload | {"cost": COST}, engine)
    assert error.value.code == "QUANTITIES_DATA_MISSING" and "PB" in str(error.value)


def test_catalog_shape_does_not_take_declared_weight(engine):
    with pytest.raises(ValidationError) as error:
        execute_payload({**BEAM, "quantities": {"fabricated_length": 8000, "weight_per_m": 50}}, engine)
    assert error.value.code == "QUANTITIES_FROM_CATALOG"


def test_built_up_section_declares_its_weight_and_perimeter(engine):
    payload = frozen_payload("built_up_i_pl1200.json") | {"quantities": {"fabricated_length": 6000}, "cost": COST}
    with pytest.raises(ValidationError) as error:
        execute_payload(payload, engine)
    assert error.value.code == "QUANTITIES_DATA_MISSING"
    payload["quantities"] |= {"weight_per_m": 120.0, "perimeter": 2400.0}
    q = execute_payload(payload, engine)[0][2].quantities
    assert q["weight_kg"] == pytest.approx(720.0) and q["area_m2"] == pytest.approx(14.4) and q["source"] == "declarado en quantities"
    assert q["total"] == pytest.approx(720.0 * 6500 + 14.4 * 41000)


def test_cost_needs_the_length(engine):
    with pytest.raises(Exception, match="cost requiere quantities.fabricated_length"):
        execute_payload({**BEAM, "cost": COST}, engine)


def test_design_gives_the_cheapest_passing_shapes(engine):
    payload = frozen_payload("diseno_viga_w.json")
    outcome = run_design(payload, engine)
    options = outcome["options"]
    assert outcome["found"] == outcome["requested"] == 3
    assert [o["total"] for o in options] == sorted(o["total"] for o in options)
    assert all(overall_status([r for _, _, r in o["executions"]]) is Status.PASS for o in options)
    base = {k: v for k, v in payload.items() if k != "design"}
    cheaper = [s for s in engine.repository.sheet("W_IPE_HEA_HEB")
               if s.weight * 8 * 6500 + s.perimeter * 8000 / 1e6 * 41000 < options[0]["total"]]
    assert cheaper and all(overall_status([r for _, _, r in execute_payload({**base, "section_name": s.name}, engine)])
                           is not Status.PASS for s in cheaper)       # brute force: nothing cheaper passes


def test_available_shapes_come_first(catalog):
    available = {"W18X40", "W24X55"}
    repository = SectionRepository()
    repository.load([s.model_copy(update={"available": s.name in available}) for s in catalog])
    options = run_design(frozen_payload("diseno_viga_w.json"), SteelDesignEngine(repository))["options"]
    assert [(o["section"], o["available"]) for o in options] == [("W18X40", True), ("W24X55", True), ("W18X35", False)]


def test_design_of_a_sheet_without_perimeter_is_an_error(engine):
    payload = frozen_payload("diseno_viga_w.json") | {"design": {"family": "PTE_RECT", "options": 2}}
    with pytest.raises(ValidationError) as error:
        run_design(payload, engine)
    assert error.value.code == "QUANTITIES_DATA_MISSING"


@pytest.mark.parametrize("change", [{"section_name": "W14X90"}, {"design": {"family": "NO_EXISTE", "options": 1}},
                                    {"cost": None}])
def test_invalid_designs(engine, change):
    payload = {k: v for k, v in (frozen_payload("diseno_viga_w.json") | change).items() if v is not None}
    with pytest.raises(ValidationError):
        run_design(payload, engine)


@pytest.mark.parametrize("name", ["diseno_columna_w.json", "diseno_canal.json", "diseno_angulo.json", "diseno_cercha_2l.json",
                                  "diseno_columna_smf.json"])
def test_design_examples_find_their_options(engine, name):
    outcome = run_design(frozen_payload(name), engine)
    assert outcome["found"] == outcome["requested"]


def test_cli_writes_the_summary_and_one_report_per_option(tmp_path):
    run = subprocess.run([sys.executable, "-m", "structurelab_hfs.run", str(frozen("diseno_canal.json")), "--sections", str(CATALOG)],
                         cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")
    assert run.returncode == 0, run.stderr
    names = [Path(p).name for p in run.stdout.splitlines()]
    summary = json.loads((tmp_path / run.stdout.splitlines()[0]).read_text(encoding="utf-8"))
    sections = [o["section"] for o in summary["options"]]
    assert names[0] == "diseno_canal.json" and len(names) == 1 + 2 * len(sections) == 7
    assert names[1:3] == [f"diseno_canal_opcion1_{sections[0]}.txt", f"diseno_canal_opcion1_{sections[0]}.pdf"]
    assert all(o["status"] == "PASS" and o["quantities"]["total"] == o["total"] for o in summary["options"])


def test_every_json_input_declares_its_classification(engine):
    without = {k: v for k, v in BEAM.items() if k != "classification"}
    with pytest.raises(ValidationError) as error:
        execute_payload(without, engine)
    assert error.value.code == "CLASSIFICATION_REQUIRED"
    incoherent = {**BEAM, "classification": {"member_role": "beam", "seismic_level": "ordinary", "system": "SMF"}}
    with pytest.raises(Exception, match="SMF es de nivel special"):
        execute_payload(incoherent, engine)
    for level, system in (("special", "GRAVITY"), ("nsrs", "SMF")):                 # nsrs goes only with GRAVITY
        with pytest.raises(Exception, match="es de nivel"):
            execute_payload({**BEAM, "classification": {"member_role": "beam", "seismic_level": level, "system": system}}, engine)
    gravity = {**BEAM, "classification": {"member_role": "beam", "seismic_level": "nsrs", "system": "GRAVITY"}}
    (_, _, result), = execute_payload(gravity, engine)
    assert result.status == Status.PASS and "no se aplica AISC 341-22" in result.requirements["seismic"][0]["reason"]


def test_the_report_names_the_classification(engine):
    data = {**BEAM, "classification": {"member_role": "beam", "seismic_level": "intermediate", "system": "IMF"}}
    text = render_text(report_blocks(execute_payload(data, engine)))
    assert "Clasificación: Viga; IMF, pórtico intermedio resistente a momento; nivel sísmico intermedio o moderado (DMO)" in text


def test_deflections_scale_by_the_stiffness_of_the_reference_shape(engine):
    ix_ref, ix = catalog_row("W_IPE_HEA_HEB", "W18X40")["Ix"], catalog_row("W_IPE_HEA_HEB", "W18X35")["Ix"]
    service = {"actual_span": 8000, "effective_span": 8000, "reference_section": "W18X40",
               "deflections": {"live_short": 14.0, "dead_short": 11.0, "total_long": 27.0},
               "limit_divisors": {"live_short": 360, "dead_short": 240, "total_long": 240}}
    (_, _, result), = execute_payload({**BEAM, "serviceability": service}, engine)
    live = next(r for r in result.serviceability if r["id"] == "live_short")
    assert live["value_mm"] == pytest.approx(14.0 * ix_ref / ix) and live["limit_mm"] == pytest.approx(8000 / 360)


@pytest.mark.parametrize("change, message", [
    ({"tension": {"An": 1000, "U": 0.9}}, "An_Ag"),
    ({"serviceability": {"actual_span": 8000, "effective_span": 8000, "deflections": {"live_short": 1, "dead_short": 1, "total_long": 1},
                         "limit_divisors": {"live_short": 360, "dead_short": 240, "total_long": 240}}}, "reference_section"),
])
def test_a_design_rejects_data_of_one_shape(engine, change, message):
    with pytest.raises(ValidationError, match=message):
        run_design(frozen_payload("diseno_viga_w.json") | change, engine)


def test_net_area_ratio_of_each_candidate(engine):
    outcome = run_design(frozen_payload("diseno_viga_w.json"), engine)
    for option in outcome["options"]:
        tension = next(r for t, _, r in option["executions"] if "tracción" in t).check("axial").result
        section = engine.repository.get(option["section"])
        assert tension["modes"]["TR"]["An_mm2"] == pytest.approx(0.85 * section.area)


def test_double_angle_perimeter_follows_the_separation(sections):
    """PB of a 2L from its single angle: 2·PB with a spacer; in contact, minus the two faces back to back."""
    single = catalog_row("L", "L5X3X3/8")
    assert sections["2L5X3X3/8X3/8LLBB"].perimeter == 2 * single["PB"]
    assert sections["2L5X3X3/8LLBB"].perimeter == 2 * single["PB"] - 2 * single["d"]       # long legs back to back
    assert sections["2L5X3X3/8SLBB"].perimeter == 2 * single["PB"] - 2 * single["b"]       # short legs back to back


@pytest.mark.parametrize("name", ["diseno_columna_pte_rect.json", "diseno_columna_pte_red.json"])
def test_hss_design_waits_for_the_perimeter_of_the_catalog(engine, catalog, name):
    with pytest.raises(ValidationError) as error:                     # PB of the PTE sheets: pending, filled by the user
        run_design(frozen_payload(name), engine)
    assert error.value.code == "QUANTITIES_DATA_MISSING"
    with_perimeter = [s.model_copy(update={"perimeter": 2 * ((s.b_out or 0) + (s.h_out or 0)) if s.od is None else 3.14 * s.od})
                      if s.source.sheet.startswith("PTE") else s for s in catalog]     # any perimeter: the search works
    repository = SectionRepository()
    repository.load(with_perimeter)
    outcome = run_design(frozen_payload(name), SteelDesignEngine(repository))
    assert outcome["found"] == outcome["requested"] == 3


def test_double_angle_design_takes_the_declared_separation(engine):
    payload = frozen_payload("diseno_cercha_2l.json")                         # separation 9.5 mm: the 3/8 in. spacers
    outcome = run_design(payload, engine)
    assert outcome["found"] == 3 and all(o["section"].split("X")[3:4] == ["3/8"] or "X3/8" in o["section"] for o in outcome["options"])
    contact = run_design(payload | {"design": {**payload["design"], "separation": 0}}, engine)["options"]
    assert all(not re.search(r"X(3/8|3/4|1-1/2)(LLBB|SLBB)?$", o["section"]) for o in contact)
    long_legs = run_design(payload | {"design": {**payload["design"], "back_to_back": "long"}}, engine)["options"]
    assert all(not o["section"].endswith("SLBB") for o in long_legs)


@pytest.mark.parametrize("design, message", [
    ({"family": "2L", "options": 3}, "declara design.separation"),
    ({"family": "2L", "options": 3, "separation": 12}, "no está en el catálogo"),
    ({"family": "L", "options": 3, "separation": 0}, "solo para la hoja 2L"),
])
def test_invalid_double_angle_requests(engine, design, message):
    with pytest.raises(Exception, match=message):
        run_design(frozen_payload("diseno_cercha_2l.json") | {"design": design}, engine)


def test_missing_perimeter_without_cost_is_a_warning(engine, tmp_path):
    q = execute_payload(frozen_payload("rectangular_hss.json"), engine)[0][2].quantities
    assert "no se calculan el peso o el área superficial porque el catálogo no trae PB" in q["warnings"][0]
    text = render_text(report_blocks(execute_payload(frozen_payload("rectangular_hss.json"), engine)))
    assert "! Advertencia: PTE100X100X4MM: no se calculan" in text
    run = subprocess.run([sys.executable, "-m", "structurelab_hfs.run", str(frozen("rectangular_hss.json")), "--output",
                          "--sections", str(CATALOG)], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")
    assert run.returncode == 0 and "Advertencia: PTE100X100X4MM" in run.stderr


def test_a_smf_column_design_takes_highly_ductile_shapes_only(engine):
    """AISC 341-22 D1.1: the seismic requirements are binding, so the search skips shapes that are not highly ductile."""
    outcome = run_design(frozen_payload("diseno_columna_smf.json"), engine)
    for option in outcome["options"]:
        rows = [r for _, _, res in option["executions"] for r in res.requirements["seismic"]]
        assert rows and all(r["status"] == "cumple" for r in rows if r["binding"])
        section = engine.repository.get(option["section"])
        assert section.bf_2tf_ratio <= 0.30 * (200000 / (1.1 * 345)) ** 0.5     # λhd, Tabla D1.1b caso 7, A572 Gr 50 (Ry 1.1)
