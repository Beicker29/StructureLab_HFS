"""Paths of the frozen copies of the examples, the only ones the tests read: examples/<code>/<group>/<typology>/pruebas/.

The examples next to each pruebas/ folder belong to the user, who changes them freely; nothing reads them in the tests.
"""

from pathlib import Path

EXAMPLES = Path(__file__).parent.parent / "examples"


def frozen(name: str) -> Path:
    """The frozen copy of one example by its file name (e.g. "w_shape.json")."""
    found = sorted(EXAMPLES.glob(f"**/pruebas/{name}"))
    assert len(found) == 1, (name, found)
    return found[0]


def frozen_all(pattern: str = "*.json") -> list[Path]:
    """Every frozen example."""
    return sorted(EXAMPLES.glob(f"**/pruebas/{pattern}"))


def frozen_verifications() -> list[Path]:
    """Every frozen verification written as an input: designs (tests/test_design.py) and ETABS templates
    (tests/test_etabs.py) are left out."""
    return [path for path in frozen_all() if not {'"design"', '"etabs"'} & _keys(path)]


def _keys(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    return {key for key in ('"design"', '"etabs"') if key in text}
