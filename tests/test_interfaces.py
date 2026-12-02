"""CLI and in-memory execution of the example payloads."""
import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import CATALOG, CLASSIFICATION
from frozen_examples import frozen, frozen_verifications

from structurelab_hfs.errors import ValidationError
from structurelab_hfs.execution import execute_payload, overall_status

EXAMPLES = frozen_verifications()


def cli(*args, cwd):
    return subprocess.run([sys.executable, "-m", "structurelab_hfs.run", *map(str, args), "--sections", str(CATALOG)],
                          cwd=cwd, capture_output=True, text=True, encoding="utf-8")


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda p: p.stem)
def test_examples_run_in_memory(engine, example):
    results = execute_payload(json.loads(example.read_text(encoding="utf-8")), engine)
    assert overall_status([r for _, _, r in results]).value == "PASS"


def written_result(run, cwd):
    """The CLI prints only the paths it wrote; the JSON result is the .json among them."""
    assert run.returncode == 0, run.stderr
    paths = run.stdout.splitlines()
    return json.loads((cwd / next(p for p in paths if p.endswith(".json"))).read_text(encoding="utf-8"))


def test_cli_uses_the_catalogs_of_the_package_from_any_folder(tmp_path):
    run = subprocess.run(
        [sys.executable, "-m", "structurelab_hfs.run", str(frozen("channel.json"))],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert written_result(run, tmp_path)["status"] == "PASS"


def test_cli_prints_no_result_and_writes_the_three_files_by_default(tmp_path):
    run = cli(frozen("channel.json"), cwd=tmp_path)
    folder = tmp_path / "results" / "aisc_360_22" / "acero" / "C" / "pruebas" / "channel"
    assert sorted(p.name for p in folder.iterdir()) == ["channel.json", "channel.pdf", "channel.txt"]
    assert [Path(p).name for p in run.stdout.splitlines()] == ["channel.json", "channel.txt", "channel.pdf"]   # paths only
    output = written_result(run, tmp_path)
    compression, tension = output["cases"][:2]
    assert output["status"] == "PASS" and compression["checks"][0]["result"]["governing_mode"] == "FTB"
    assert tension["checks"][0]["chapter"] == "D" and output["governing"]["name"] == tension["name"]  # larger ratio


def test_single_case_payload_writes_one_result(tmp_path):
    source = tmp_path / "one.json"
    source.write_text(json.dumps({**CLASSIFICATION, "section_name": "W14X90", "material": "ASTM A572 Gr 50", "P": -100, "tau_b": 1.0,
                                  "lengths": {"Lx_3": 3000, "Ly_2": 3000, "Lz_1": 3000}}), encoding="utf-8")
    output = written_result(cli(source, "--output", cwd=tmp_path), tmp_path)
    assert output["checks"][0]["chapter"] == "E" and output["status"] == "PASS"
    assert sorted(p.name for p in (tmp_path / "results" / "one").iterdir()) == ["one.json"]   # only what was asked


def test_cli_optional_output_file(tmp_path):
    target = tmp_path / "missing" / "result.json"  # --output creates the folder, like --report and --pdf
    run = cli(frozen("channel.json"), "--output", target, cwd=tmp_path)
    assert run.stdout.splitlines() == [str(target)]
    source = json.loads(frozen("channel.json").read_text(encoding="utf-8"))
    assert [c["name"] for c in written_result(run, tmp_path)["cases"]] == [c["name"] for c in source["cases"]]


def test_cli_structured_errors(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({**CLASSIFICATION, "section_name": "W14X90", "P": 1}), encoding="utf-8")
    run = cli(bad, cwd=tmp_path)
    assert run.returncode == 1 and not run.stdout
    assert json.loads(run.stderr)["error"]["code"] == "VALIDATION_ERROR"
    duplicate = tmp_path / "duplicate.json"
    duplicate.write_text('{"P": -1, "P": -2}', encoding="utf-8")
    assert json.loads(cli(duplicate, cwd=tmp_path).stderr)["error"]["stage"] == "parse_input"


@pytest.mark.parametrize("payload", [[], {"cases": []}, {"cases": [1]}])
def test_invalid_bundles(engine, payload):
    with pytest.raises(ValidationError):
        execute_payload(payload, engine)
