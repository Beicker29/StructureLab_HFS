"""CLI: read a JSON case (or bundle), run the engine, print the JSON result.

Nothing is written to disk unless --output, --report or --pdf is given.
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Any

from pydantic import ValidationError as PydanticValidationError

from .errors import SteelDesignError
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


def main(argv=None):
    parser = argparse.ArgumentParser(description="Member design per ANSI/AISC 360-22, LRFD")
    parser.add_argument("input_file", help="JSON case or bundle")
    parser.add_argument("--sections", default=SECTIONS_CATALOG, help="Section catalog (.xlsx); by default, the one of the package")
    where = f"{DEFAULT_DIR}/<path under examples>/<input name>/<input name>"
    parser.add_argument("--output", nargs="?", const=_AUTO, default=None, help=f"JSON result; without a path: {where}.json")
    parser.add_argument("--report", nargs="?", const=_AUTO, default=None, help=f"Calculation report (text); without a path: {where}.txt")
    parser.add_argument("--pdf", nargs="?", const=_AUTO, default=None,
                        help=f"Calculation report (PDF, needs fpdf2); without a path: {where}.pdf")
    args = parser.parse_args(argv)

    try:
        engine = load_engine(args.sections)
    except Exception as exc:
        _error(exc, stage="load_sections")
    try:
        payload = json.loads(Path(args.input_file).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_json_object)
    except Exception as exc:
        _error(exc, stage="parse_input")
    try:
        executions = execute_payload(payload, engine)
    except Exception as exc:
        _error(exc, stage="run_engine")

    if executions[0][0] is None:
        output = executions[0][2].model_dump(mode="json")
    else:
        output = {"status": overall_status([r for _, _, r in executions]).value,
                  "governing": governing(executions),
                  "cases": [{"name": tag, **r.model_dump(mode="json")} for tag, _, r in executions]}
    text = json.dumps(output, indent=2, allow_nan=False)
    documents = [report_blocks(group) for group in member_groups(executions)]
    try:
        if args.output:
            _target(args.output, args.input_file, ".json").write_text(text + "\n", encoding="utf-8")
        if args.report:
            text_reports = "\n\f\n".join(render_text(blocks) for blocks in documents)
            _target(args.report, args.input_file, ".txt").write_text(text_reports, encoding="utf-8")
        if args.pdf:
            _target(args.pdf, args.input_file, ".pdf").write_bytes(pdf_bytes(documents))
    except Exception as exc:
        _error(exc, stage="write_output")
    print(text)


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
