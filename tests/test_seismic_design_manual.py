"""AISC 341-22 first stage against the AISC Seismic Design Manual, 4th Ed. (2024), which follows AISC 341-22.

The examples are in US units (E = 29000 ksi); the formulas of codes/aisc_341_22 are homogeneous, so they take those units
directly. The values printed by the manual are rounded to three figures: tolerance 1 %.
"""
import pytest
from conftest import CLASSIFICATION

from structurelab_hfs.codes.aisc_341_22 import members as eq
from structurelab_hfs.execution import execute_payload

E_KSI = 29000.0
KIP = 4.4482216152605
TOL = 0.01


def test_example_4_3_2_smf_column():
    """W14X176, A992 (Fy = 50 ksi, Ry = 1.1), Pu = 249 kips with the overstrength seismic load (D1.4a)."""
    flange = eq.ductility_limit(7, "high", E=E_KSI, Ry=1.1, Fy=50.0)
    assert flange["limit"] == pytest.approx(6.89, rel=TOL) and 5.97 <= flange["limit"]
    Ca = eq.axial_ratio(Pr=249.0, Ry=1.1, Fy=50.0, Ag=51.8)
    web = eq.ductility_limit(11, "high", E=E_KSI, Ry=1.1, Fy=50.0, Ca=Ca)
    assert Ca == pytest.approx(0.0874, rel=TOL) and web["limit"] == pytest.approx(46.5, rel=TOL) and 13.7 <= web["limit"]


def test_example_4_3_2_through_the_engine(engine):
    """The same column from the metric catalog (A572 Gr 50, Ry = 1.1, the values of A992 in Table A3.2)."""
    data = {"classification": {"member_role": "column", "seismic_level": "special", "system": "SMF"}, "section_name": "W14X176",
            "material": "ASTM A572 Gr 50", "P": -249.0 * KIP, "lengths": {"Lx_3": 4267, "Ly_2": 4267, "Lz_1": 4267}}
    (_, _, result), = execute_payload(data, engine)
    flange, web = result.requirements["seismic"]
    assert flange["value"] == pytest.approx(5.97, rel=TOL) and flange["limit_value"] == pytest.approx(6.89, rel=TOL)
    assert web["value"] == pytest.approx(13.7, rel=TOL) and web["limit_value"] == pytest.approx(46.5, rel=TOL)
    assert flange["status"] == web["status"] == "cumple"


def test_example_5_2_1_ocbf_brace():
    """W10X39 brace, A992: Table D1.1a, cases 1 (bf/2tf = 7.53) and 4 (h/tw = 25.0), moderately ductile."""
    flange = eq.ductility_limit(1, "moderate", E=E_KSI, Ry=1.1, Fy=50.0)
    web = eq.ductility_limit(4, "moderate", E=E_KSI, Ry=1.1, Fy=50.0)
    assert flange["limit"] == pytest.approx(8.73, rel=TOL) and web["limit"] == pytest.approx(34.2, rel=TOL)


def test_example_5_3_1_scbf_brace():
    """HSS8.625X0.500, A500 Gr C (Ry = 1.3): Table D1.1a case 3 and Lc/r ≤ 200 (F2.5b(a)) with L = 18.8 ft, r = 2.89 in."""
    wall = eq.ductility_limit(3, "high", E=E_KSI, Ry=1.3, Fy=50.0)
    assert wall["limit"] == pytest.approx(23.6, rel=TOL) and 18.5 <= wall["limit"]
    slenderness = 1.0 * 18.8 * 12 / 2.89
    assert slenderness == pytest.approx(78.1, rel=TOL) and slenderness <= eq.SCBF_BRACE_SLENDERNESS


def test_example_5_4_2_ebf_link():
    """W16X77 link, A992, e = 48 in, Pu = 20.3 kips: 1.6·Mp/Vp = 58.5 in, so the flanges may be moderately ductile."""
    Py = 50.0 * 22.6
    Alw = eq.link_web_area(d=16.5, tf=0.760, tw=0.455, box=False)
    Vp = eq.link_plastic_shear(Fy=50.0, Alw=Alw, Pr=20.3, Py=Py)
    Mp = eq.link_plastic_moment(Fy=50.0, Z=150.0, Pr=20.3, Py=Py)
    assert Py == pytest.approx(1130, rel=TOL) and Alw == pytest.approx(6.82, rel=TOL)
    assert Vp == pytest.approx(205, rel=TOL) and Mp == pytest.approx(7500, rel=TOL)
    assert eq.LINK_LENGTH_FACTOR * Mp / Vp == pytest.approx(58.5, rel=TOL) and 48 <= eq.LINK_LENGTH_FACTOR * Mp / Vp


def test_example_5_4_2_through_the_engine(engine):
    """The same link from the metric catalog: e = 48 in < 1.6·Mp/Vp, so its flanges are checked with λmd."""
    data = {**CLASSIFICATION, "classification": {"member_role": "link", "seismic_level": "special", "system": "EBF",
                                                  "link_length": 48 * 25.4},
            "section_name": "W16X77", "material": "ASTM A572 Gr 50", "P": -20.3 * KIP, "Vy_2": 115 * KIP,
            "lengths": {"Lx_3": 1219, "Ly_2": 1219, "Lz_1": 1219}}
    (_, _, result), = execute_payload(data, engine)
    rows = result.requirements["seismic"]
    flange = next(r for r in rows if r["description"].startswith("Ala"))
    link = next(r for r in rows if r["description"].startswith("Longitud del enlace"))
    assert "ductilidad moderada" in flange["description"] and "excepción de F3.5b" in flange["provision"]
    assert link["value"] == pytest.approx(48 * 25.4) and "enlace corto" in link["qualifier"]
