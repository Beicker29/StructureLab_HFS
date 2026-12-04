"""Load cases from the Element Forces tables of ETABS: every station of every chosen combination of every element."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import openpyxl
import pytest
from conftest import CATALOG, ROOT
from frozen_examples import frozen, relocated_template

from structurelab_hfs.design import run_design
from structurelab_hfs.errors import ValidationError
from structurelab_hfs.etabs import element_groups, expand_template
from structurelab_hfs.execution import execute_payload, overall_status
from structurelab_hfs.models import Status

TABLES = ROOT / "examples/etabs/pruebas"          # the 7 workbooks of the project, frozen
FORCES = "Element Forces - Vigas - Ultimas.xlsx"
SHEET = "Element Forces - Beams"


def template(name="viga_etabs.json"):
    path = frozen(name)
    return json.loads(path.read_text(encoding="utf-8")), path.parent


def table_rows(path=TABLES / FORCES, unique_name="351"):
    """The rows of one element in the workbook itself, read without the importer."""
    rows = list(openpyxl.load_workbook(path, read_only=True, data_only=True)[SHEET].iter_rows(values_only=True))
    return rows[1], [r for r in rows[3:] if str(r[2]) == unique_name]


def test_every_station_of_every_combination_is_a_case():
    data, folder = template()
    payload, element_of, _ = expand_template(data, folder)
    headers, rows = table_rows()
    assert len(payload["cases"]) == len(rows) == 460 and set(element_of.values()) == {"351"}
    first = rows[0]
    case = payload["cases"][0]
    assert case["name"] == f"351 · {first[3]} · x = {first[6]:.3f} m ({first[13]})"
    for column, key in (("P", "P"), ("V2", "Vy_2"), ("V3", "Vx_3"), ("M2", "My_2"), ("M3", "Mx_3")):
        assert case[key] == first[headers.index(column)]                  # ETABS axes and signs, as given
    assert "cases" in payload and "etabs" not in payload


def test_the_torsion_of_the_table_is_a_warning():
    _, _, warnings = expand_template(*template())
    assert any("torsión T" in w and "H3" in w for w in warnings)


def edited_copy(tmp_path, edit):
    """The example folder in tmp_path with the forces workbook edited."""
    folder = tmp_path / "etabs"
    shutil.copytree(TABLES, folder)
    path = folder / FORCES
    book = openpyxl.load_workbook(path)
    edit(book[SHEET])
    book.save(path)
    data, _ = template()
    data["etabs"] = {**data["etabs"], "forces": str(path), "combinations": str(folder / "Combinaciones.xlsx")}
    return data


def second_element(sheet, factor=2.0, stretch=1.0):
    """A copy of element 351 named 352, with its forces times factor and its stations times stretch."""
    rows = [list(r) for r in sheet.iter_rows(min_row=4, values_only=True) if str(r[2]) == "351"]
    for row in rows:
        row[2], row[6] = "352", row[6] * stretch
        row[7:13] = [v * factor for v in row[7:13]]
        sheet.append(row)


def test_the_cases_of_each_element(tmp_path, engine):
    data = edited_copy(tmp_path, second_element)
    data["etabs"]["unique_names"] = ["351", "352"]
    payload, element_of, warnings = expand_template(data, tmp_path)
    groups = element_groups(execute_payload(payload, engine), element_of)
    assert list(groups) == ["351", "352"] and [len(g) for g in groups.values()] == [460, 460]
    assert not any("misma longitud" in w for w in warnings)


def test_the_report_has_every_declared_element(tmp_path):
    data = edited_copy(tmp_path, second_element)
    data["etabs"]["unique_names"] = ["351", "352"]
    path = tmp_path / "plantilla.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    run = subprocess.run([sys.executable, "-m", "structurelab_hfs.run", str(path), "--report", "--sections", str(CATALOG)],
                         cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")
    assert run.returncode == 0, run.stderr
    text = (tmp_path / run.stdout.splitlines()[0]).read_text(encoding="utf-8")
    assert text.count("# Memoria de cálculo") == 2
    assert "elemento 351 (1 de 2: 351, 352" in text and "elemento 352 (2 de 2: 351, 352" in text


def test_elements_of_different_length_are_warned(tmp_path):
    data = edited_copy(tmp_path, lambda sheet: second_element(sheet, stretch=1.2))
    data["etabs"]["unique_names"] = ["351", "352"]
    _, _, warnings = expand_template(data, tmp_path)
    assert any("no tienen la misma longitud" in w and "el analista garantiza" in w for w in warnings)


@pytest.mark.parametrize("edit, code", [
    (lambda sheet: sheet.cell(3, 8, "kip"), "ETABS_TABLE_INVALID"),                     # P in kip
    (lambda sheet: [setattr(r[2], "value", "999") for r in sheet.iter_rows(min_row=4) if str(r[2].value) == "351"],
     "ETABS_ELEMENT_MISSING"),                                                          # no rows of 351
])
def test_invalid_tables(tmp_path, edit, code):
    with pytest.raises(ValidationError) as error:
        expand_template(edited_copy(tmp_path, edit), tmp_path)
    assert error.value.code == code


def test_a_combination_of_other_members_is_left_out_with_a_warning(tmp_path):
    """One combinations workbook for the whole project: the combinations without rows of the template are skipped."""
    data = edited_copy(tmp_path, lambda sheet: None)
    path = Path(data["etabs"]["combinations"])
    book = openpyxl.load_workbook(path)
    book["Combinaciones"].append(["NO EXISTE", "Última", "Sí", "Última"])
    book.save(path)
    payload, _, warnings = expand_template(data, tmp_path)
    assert len(payload["cases"]) == 460 and any("no tienen filas de los Unique Name declarados" in w for w in warnings)


def test_a_combination_that_only_some_elements_have_is_an_error(tmp_path):
    def without_one_combination(sheet):
        second_element(sheet)
        for row in list(sheet.iter_rows(min_row=4)):
            if str(row[2].value) == "352" and row[3].value == "1.4DT":
                row[3].value = "OTRA"
    data = edited_copy(tmp_path, without_one_combination)
    data["etabs"]["unique_names"] = ["351", "352"]
    with pytest.raises(ValidationError) as error:
        expand_template(data, tmp_path)
    assert error.value.code == "ETABS_COMBINATION_MISSING" and error.value.details["combinations"] == ["1.4DT"]


def test_unlisted_combinations_are_named_and_left_out(tmp_path):
    data = edited_copy(tmp_path, lambda sheet: None)
    path = Path(data["etabs"]["combinations"])
    book = openpyxl.load_workbook(path)
    sheet = book["Combinaciones"]
    sheet.cell(2, 3, "No")                                                              # the first ultimate combination
    left_out = sheet.cell(2, 1).value
    book.save(path)
    payload, _, warnings = expand_template(data, tmp_path)
    assert all(left_out not in c["name"] for c in payload["cases"]) and any(left_out in w for w in warnings)


def test_a_template_has_no_cases():
    data, folder = template()
    with pytest.raises(ValidationError):
        expand_template({**data, "cases": [{"P": 1}]}, folder)


def test_the_verification_template_passes(engine):
    payload, _, _ = expand_template(*template())
    assert overall_status([r for _, _, r in execute_payload(payload, engine)]) is Status.PASS


@pytest.mark.parametrize("name", ["diseno_viga_etabs.json", "diseno_canal_etabs.json"])
def test_each_design_option_meets_every_station(engine, name):
    payload, element_of, _ = expand_template(*template(name))
    outcome = run_design(payload, engine)
    assert outcome["found"] == 3
    for option in outcome["options"]:
        assert len(option["executions"]) == 460
        assert all(r.status is Status.PASS for _, _, r in option["executions"])


def test_cli_reports_the_element(tmp_path):
    run = subprocess.run([sys.executable, "-m", "structurelab_hfs.run", str(frozen("viga_etabs.json")), "--report", "--output",
                          "--sections", str(CATALOG)], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")
    assert run.returncode == 0, run.stderr
    report = next(p for p in run.stdout.splitlines() if p.endswith(".txt"))
    text = (tmp_path / report).read_text(encoding="utf-8")
    assert "Solicitaciones: ETABS, elemento 351 (1 de 1: 351, unificados en un mismo miembro por el analista)" in text
    assert "Advertencia: 460 filas de ETABS tienen torsión T" in run.stderr


def test_each_case_has_the_cb_of_its_segment_and_combination():
    data, folder = template()
    payload, _, _ = expand_template(data, folder)
    headers, rows = table_rows()
    first = payload["cases"][0]
    diagram = [(r[6], r[headers.index("M3")]) for r in rows if r[3] == rows[0][3] and r[5] == rows[0][5]]
    stations, moments = zip(*diagram)
    from structurelab_hfs.domain.flexure import segment_cb  # Lb = 2580 mm: one segment holds the element
    expected = segment_cb(list(stations), list(moments), 0.0, 2.58)
    assert first["flexure"]["Cb"] == pytest.approx(expected["Cb"]) and first["flexure"]["Cb_F1_1"]["segment_end"] == max(stations)
    assert 1.1 < first["flexure"]["Cb"] < 1.2                              # a near-parabolic diagram, Commentary F1: 1.14


def test_a_declared_cb_rules():
    data, folder = template()
    payload, _, _ = expand_template({**data, "flexure": {**data["flexure"], "Cb": 1.0}}, folder)
    assert all("flexure" not in case for case in payload["cases"])


def test_segments_of_lb_from_station_zero():
    data, folder = template()
    data["lengths"] = {"ultimate": {"Lx_3": 2580, "Ly_2": 1000, "Lz_1": 1200}}           # Lb = 1000 mm
    payload, _, _ = expand_template(data, folder)
    segments = {(c["flexure"]["Cb_F1_1"]["segment_start"], c["flexure"]["Cb_F1_1"]["segment_end"]) for c in payload["cases"]
                if "flexure" in c}
    assert {(0.075, 1.0), (1.0, 2.0), (2.0, 2.505)} <= segments


def test_the_report_shows_f1_1(engine):
    from structurelab_hfs.reporting.document import report_blocks
    from structurelab_hfs.reporting.text import render_text
    payload, element_of, _ = expand_template(*template())
    text = render_text(report_blocks(execute_payload(payload, engine)))
    assert "F1-1 con |Mx_3| de ETABS, tramo 0.075–2.505 m" in text


def synthetic_copy(tmp_path, name="w_shape.json", edit=None, forces=None):
    """A frozen example with the project workbooks in tmp_path; edit(book) changes the combinations workbook and
    forces(sheet, unique_name) the forces table first."""
    data = relocated_template(name, tmp_path)
    for key, change in (("combinations", edit), ("forces", forces)):
        if change:
            path = tmp_path / data["etabs"][key]
            book = openpyxl.load_workbook(path)
            if key == "forces":
                change(next(book[s] for s in book.sheetnames if s.startswith("Element Forces")), data["etabs"]["unique_names"][0])
            else:
                change(book)
            book.save(path)
    return data


def combination_row(book, name):
    """The row number of a combination in the sheet Combinaciones."""
    sheet = book["Combinaciones"]
    return next(r for r in range(2, sheet.max_row + 1) if sheet.cell(r, 1).value == name)


def test_the_condition_and_the_temperatures_come_from_the_combinations_workbook(tmp_path):
    data = synthetic_copy(tmp_path)
    payload, _, _ = expand_template(data, tmp_path)
    rows = {row[0]: row for row in openpyxl.load_workbook(tmp_path / data["etabs"]["combinations"], read_only=True)
            ["Combinaciones"].iter_rows(min_row=2, values_only=True)}
    conditions = {"Última": "ultimate", "Construcción": "construction", "Incendio": "fire"}
    assert len(payload["cases"]) == 10
    for case in payload["cases"]:                                  # one station per combination
        row = rows[case["name"].split(" · ")[1]]
        assert case["condition"] == conditions[row[3]]
        assert case.get("fire") == ({"steel_temperature": row[4]} if row[3] == "Incendio" else None)


def test_layered_temperatures_come_from_their_sheet(tmp_path):
    data = synthetic_copy(tmp_path, "composite_c_wall_incendio_capas.json")
    (case,) = expand_template(data, tmp_path)[0]["cases"]
    assert case["fire"] == {"steel_temperature": 800.0,
                            "web_layers": [{"thickness": 80.0, "T": 500.0}, {"thickness": 85.3, "T": 150.0}],
                            "flange_layers": [{"thickness": 100.0, "T": 500.0}, {"thickness": 192.3, "T": 120.0}]}


@pytest.mark.parametrize("edit, words", [
    (lambda b: b["Combinaciones"].delete_cols(4), "Condicion"),
    (lambda b: b["Combinaciones"].cell(2, 4, "Sísmica"), "Sobrerresistencia"),
    (lambda b: b["Combinaciones"].cell(2, 5, 300), "Solo una combinación con Condicion Incendio"),
    (lambda b: b.create_sheet("Temperaturas por capas").append(["Combinacion", "Perfil", "Espesor (mm)", "T (°C)"])
     or b["Temperaturas por capas"].append(["No existe", "concreto", 10, 300]), "por capas"),
])
def test_wrong_combinations_workbooks_are_errors(tmp_path, edit, words):
    data = synthetic_copy(tmp_path, edit=edit)
    with pytest.raises(ValidationError, match=words) as error:
        expand_template(data, tmp_path)
    assert error.value.code == "ETABS_COMBINATIONS_INVALID"


@pytest.mark.parametrize("field", ["P", "Mx_3", "condition", "fire", "name"])
def test_a_template_carries_no_loads(tmp_path, field):
    data = synthetic_copy(tmp_path)
    with pytest.raises(ValidationError) as error:
        expand_template({**data, field: 1}, tmp_path)
    assert error.value.code == "ETABS_TEMPLATE_INVALID" and error.value.details["fields"] == [field]


def test_the_axial_force_of_a_construction_combination_is_left_out_with_a_warning(tmp_path):
    def axial(sheet, unique_name):
        row = next(r for r in sheet.iter_rows(min_row=4)
                   if r[3].value == "Construcción — montaje" and str(r[2].value) == unique_name)
        row[7].value = -3.0
    data = synthetic_copy(tmp_path, forces=axial)
    payload, _, warnings = expand_template(data, tmp_path)
    case = next(c for c in payload["cases"] if c["condition"] == "construction")
    assert case["P"] == 0.0 and any("1 filas de combinaciones de construcción traen P" in w for w in warnings)


def test_an_overstrength_combination_is_checked_as_an_ultimate_one(tmp_path, engine):
    def overstrength(book):
        book["Combinaciones"].cell(combination_row(book, "Combinación 5 — flexocompresión biaxial y cortante"), 4,
                                  "Sobrerresistencia")
    data = synthetic_copy(tmp_path, edit=overstrength)
    data["classification"] = {"member_role": "column", "seismic_level": "special", "system": "SMF"}
    payload, _, _ = expand_template(data, tmp_path)
    results = {tag.split(" · ")[1]: (case, result) for tag, case, result in execute_payload(payload, engine)}
    case, result = results["Combinación 5 — flexocompresión biaxial y cortante"]
    hot, ambient = results["Incendio a 180 °C — sin efecto de temperatura"]      # the same forces, ultimate checks at 180 °C
    assert case.condition == result.condition == "overstrength"
    assert [(c.id, c.capacity, c.ratio) for c in result.checks] == [(c.id, c.capacity, c.ratio) for c in ambient.checks]
    assert result.requirements["seismic"] and not results["Construcción — montaje"][1].requirements["seismic"]
    from structurelab_hfs.reporting.document import report_blocks
    from structurelab_hfs.reporting.text import render_text
    text = render_text(report_blocks(execute_payload(payload, engine)))
    assert "### 10.3 Condiciones últimas con sobrerresistencia" in text and "Compresión (Capítulo E), con sobrerresistencia" in text
