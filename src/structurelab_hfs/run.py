"""CLI: read a JSON case (or bundle), run the engine and write the result and the calculation reports.

A payload with design = {family, options} is a design: the N cheapest passing shapes of that catalog sheet, one report each.

The result is not printed: the console only lists the files written. Without --output, --report or --pdf the three
are written to results/; with any of them, only the ones given.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from pydantic import ValidationError as PydanticValidationError

from .design import run_design
from .errors import SteelDesignError
from .etabs import element_groups, expand_template
from .execution import (
    execute_payload,
    governing,
    load_engine,
    member_groups,
    overall_status,
)
from .models import unique_json_object
from .reporting.document import report_blocks
from .reporting.pdf import pdf_bytes
from .reporting.text import render_text
from .sections.loader import SECTIONS_CATALOG

DEFAULT_DIR = "results"  # local output folder, ignored by git; never read by the engine
_AUTO = object()


def _error(error: Exception, *, stage: str):
    payload: dict[str, Any] = {"type": error.__class__.__name__, "message": str(error), "stage": stage}
    if isinstance(error, SteelDesignError):
        payload.update(code=error.code, details=error.details)
    if isinstance(error, PydanticValidationError):
        payload.update(code="VALIDATION_ERROR", details={"fields": error.errors(
            include_url=False, include_context=False, include_input=False)})
    print(json.dumps({"error": payload}, indent=2, default=str), file=sys.stderr)
    sys.exit(1)


def _utf8_console() -> None:
    """Paths and warnings in UTF-8, whatever the code page of the console."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv=None):
    _utf8_console()
    parser = argparse.ArgumentParser(description="Member design per ANSI/AISC 360-22, LRFD")
    parser.add_argument("input_file", help="JSON case or bundle")
    parser.add_argument("--sections", default=SECTIONS_CATALOG, help="Section catalog (.xlsx); by default, the one of the package")
    where = f"{DEFAULT_DIR}/<path under examples>/<input name>/<input name>"
    parser.add_argument("--output", nargs="?", const=_AUTO, default=None, help=f"JSON result; without a path: {where}.json")
    parser.add_argument("--report", nargs="?", const=_AUTO, default=None, help=f"Calculation report (text); without a path: {where}.txt")
    parser.add_argument("--pdf", nargs="?", const=_AUTO, default=None,
                        help=f"Calculation report (PDF, needs fpdf2); without a path: {where}.pdf")
    args = parser.parse_args(argv)
    if not (args.output or args.report or args.pdf):
        args.output = args.report = args.pdf = _AUTO

    try:
        engine = load_engine(args.sections)
    except Exception as exc:
        _error(exc, stage="load_sections")
    try:
        payload = json.loads(Path(args.input_file).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_json_object)
    except Exception as exc:
        _error(exc, stage="parse_input")
    try:
        output, reports = _calculate(payload, engine, Path(args.input_file).resolve().parent)
    except Exception as exc:
        _error(exc, stage="run_engine")
    written = []
    try:
        if args.output:
            written.append(_target(args.output, args.input_file, ".json"))
            written[-1].write_text(json.dumps(output, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        for tag, documents in reports:
            if args.report:
                written.append(_tagged(_target(args.report, args.input_file, ".txt"), tag))
                written[-1].write_text("\n\f\n".join(render_text(blocks) for blocks in documents), encoding="utf-8")
            if args.pdf:
                written.append(_tagged(_target(args.pdf, args.input_file, ".pdf"), tag))
                written[-1].write_bytes(pdf_bytes(documents))
    except Exception as exc:
        _error(exc, stage="write_output")
    for warning in dict.fromkeys(_warnings(output)):
        print(f"Advertencia: {warning}", file=sys.stderr)
    if isinstance(output, dict) and output.get("found") == 0:
        print(f"Ningún perfil de la hoja {output['design']['family']} cumple todos los cases.", file=sys.stderr)
    print("\n".join(str(path) for path in written))   # only where the files are; the result is in them


def _calculate(payload, engine, folder: Path) -> tuple[dict, list]:
    """Verification or design, of an input or of an ETABS template (its cases come from the Excel tables)."""
    element_of: dict[str, str] | None = None
    imported: list[str] = []
    if isinstance(payload, dict) and "etabs" in payload:
        payload, element_of, imported = expand_template(payload, folder)
    if isinstance(payload, dict) and "design" in payload:
        output, reports = _design_output(run_design(payload, engine), element_of)
    else:
        executions = execute_payload(payload, engine)
        output = _verification_output(executions)
        if element_of:
            reports = [("", _element_reports(executions, element_of))]
        else:
            reports = [("", [report_blocks(group) for group in member_groups(executions)])]
    if element_of is not None:
        output["etabs"] = {"unique_names": sorted(set(element_of.values())), "cases": len(element_of), "warnings": imported}
    return output, reports


def _element_reports(executions: list, element_of: dict[str, str], option: str | None = None) -> list:
    """The report of each declared element (Unique Name), exactly as the report of a single element, one after the other."""
    groups = element_groups(executions, element_of)
    return [report_blocks(group, option, f"ETABS, elemento {element} ({number} de {len(groups)}: {', '.join(groups)}, "
                                         f"unificados en un mismo miembro por el analista); {len(group)} cases "
                                         "(combinación, paso y estación)")
            for number, (element, group) in enumerate(groups.items(), start=1)]


def _warnings(output: dict) -> list[str]:
    """Missing data that did not stop the calculation (W or PB of the catalog without cost, ETABS import): told on the console."""
    results = output.get("cases") or output.get("options") or [output]
    found = [w for r in results for w in ((r.get("quantities") or {}).get("warnings") or [])]
    return (output.get("etabs") or {}).get("warnings", []) + found


def _verification_output(executions) -> dict:
    if executions[0][0] is None:
        return executions[0][2].model_dump(mode="json")
    return {"status": overall_status([r for _, _, r in executions]).value,
            "governing": governing(executions),
            "cases": [{"name": tag, **r.model_dump(mode="json")} for tag, _, r in executions]}


def _design_output(outcome: dict, element_of: dict[str, str] | None = None) -> tuple[dict, list]:
    """The design summary with every option verified as a verification, and one report (text and PDF) per option."""
    found, family = outcome["found"], outcome["design"]["family"]
    output = {k: v for k, v in outcome.items() if k != "options"}
    output["options"], reports = [], []
    for option in outcome["options"]:
        executions = option["executions"]
        availability = "usualmente disponible" if option["available"] else "usualmente no disponible"
        label = (f"Opción {option['rank']} de {found}: {option['section']} ({availability}); hoja {family}, "
                 f"{outcome['evaluated']} de {outcome['candidates']} perfiles revisados por costo")
        output["options"].append({k: v for k, v in option.items() if k != "executions"}
                                 | {"quantities": executions[0][2].quantities, **_verification_output(executions)})
        tag = f"_opcion{option['rank']}_{re.sub(r'[^A-Za-z0-9.-]+', '_', option['section'])}"
        if element_of:                 # every element was checked, and each one has its report
            reports.append((tag, _element_reports(executions, element_of, label)))
        else:
            reports.append((tag, [report_blocks(group, label) for group in member_groups(executions)]))
    return output, reports


def _tagged(path: Path, tag: str) -> Path:
    """The file of one design option next to the others: <name>_opcion<k>_<section>.<ext>."""
    return path.with_name(f"{path.stem}{tag}{path.suffix}") if tag else path


def _target(option: str, input_file: str, suffix: str) -> Path:
    """Explicit path, or results/ (git-ignored) with the folders of examples/ and one folder per input; created on demand."""
    path = _auto_path(input_file, suffix) if option is _AUTO else Path(option)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _auto_path(input_file: str, suffix: str) -> Path:
    """results/<path under examples>/<name>/<name><suffix>, or results/<name>/<name><suffix> for an input outside examples/."""
    source = Path(input_file).resolve()
    folders = source.parent.parts
    under = folders[len(folders) - folders[::-1].index("examples"):] if "examples" in folders else ()
    return Path(DEFAULT_DIR, *under, source.stem, source.stem + suffix)


if __name__ == "__main__":
    main()
