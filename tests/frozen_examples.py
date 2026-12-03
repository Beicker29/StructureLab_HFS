"""Paths of the frozen copies of the examples, the only ones the tests read: examples/<code>/<group>/<typology>/pruebas/.

The examples next to each pruebas/ folder belong to the user, who changes them freely; nothing reads them in the tests.
Every example is an ETABS template (user's decision of 2026-12-03): frozen_payload gives it with its cases read from the
frozen workbooks, as the CLI does.
"""

import json
import shutil
from pathlib import Path

from structurelab_hfs.etabs import expand_template

EXAMPLES = Path(__file__).parent.parent / "examples"


def frozen(name: str) -> Path:
    """The frozen copy of one example by its file name (e.g. "w_shape.json")."""
    found = sorted(EXAMPLES.glob(f"**/pruebas/{name}"))
    assert len(found) == 1, (name, found)
    return found[0]


def frozen_payload(name: str | Path) -> dict:
    """The frozen template with its cases from its ETABS workbooks."""
    path = name if isinstance(name, Path) else frozen(name)
    payload, _, _ = expand_template(json.loads(path.read_text(encoding="utf-8")), path.parent)
    return payload


def unique_name(name: str) -> str:
    """The Unique Name of the element of a frozen example in the project workbooks."""
    (element,) = json.loads(frozen(name).read_text(encoding="utf-8"))["etabs"]["unique_names"]
    return element


def relocated_template(name: str, folder: Path) -> dict:
    """The frozen template with its ETABS workbooks copied to folder, and its paths pointing to those copies."""
    path = frozen(name)
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in ("forces", "combinations"):
        source = (path.parent / data["etabs"][key]).resolve()
        shutil.copy(source, folder / source.name)
        data["etabs"][key] = source.name
    return data


def frozen_all(pattern: str = "*.json") -> list[Path]:
    """Every frozen example."""
    return sorted(EXAMPLES.glob(f"**/pruebas/{pattern}"))


def frozen_verifications() -> list[Path]:
    """Every frozen verification: the designs (tests/test_design.py) are left out."""
    return [path for path in frozen_all() if "design" not in json.loads(path.read_text(encoding="utf-8"))]
