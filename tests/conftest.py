from pathlib import Path

import pytest

from structurelab_hfs.engine import SteelDesignEngine
from structurelab_hfs.models import SteelCase
from structurelab_hfs.reporting.document import report_blocks
from structurelab_hfs.reporting.text import render_text
from structurelab_hfs.sections.loader import load_sections_from_excel
from structurelab_hfs.sections.repository import SectionRepository

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "src/structurelab_hfs/data/sections.xlsx"
# Every JSON input declares its classification (user's decision of 2026-12-01); the tests use a neutral one.
CLASSIFICATION = {"classification": {"member_role": "column", "seismic_level": "nsrs", "system": "GRAVITY"}}


@pytest.fixture(scope="session")
def catalog():
    return load_sections_from_excel(str(CATALOG))


@pytest.fixture(scope="session")
def sections(catalog):
    return {s.name: s for s in catalog}


@pytest.fixture(scope="session")
def engine(catalog):
    repository = SectionRepository()
    repository.load(catalog)
    return SteelDesignEngine(repository)


def steel_case(name="W14X90", *, P=-100, L=3000, Ly_2=None, Lz_1=None, Fy=345, **extra):
    """One load case; P < 0 is compression (ETABS signs)."""
    return SteelCase(tau_b=1.0, section_name=name, material={"Fy": Fy}, P=P,
                     lengths={"Lx_3": L, "Ly_2": Ly_2 or L, "Lz_1": Lz_1 or L}, **extra)


def calculation_report(case, result, *, title=None):
    """Plain-text calculation report of one load case."""
    return render_text(report_blocks([(title, case, result)]))
