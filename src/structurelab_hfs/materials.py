"""Catalog of structural steels, src/structurelab_hfs/data/Materiales.xlsx: name, Fy and Fu (MPa), and Ry and Rt of AISC 341-22
Table A3.2 (hot-rolled shapes for A36, A572, A709 and A588; HSS for A500 and A53). A JSON input names its material here."""
from functools import lru_cache
from pathlib import Path

import openpyxl

from .errors import ValidationError

CATALOG = Path(__file__).resolve().parent / "data" / "Materiales.xlsx"
_HEADERS = ("Material", "Fy (MPa)", "Fu (MPa)", "Ry", "Rt")


@lru_cache(maxsize=1)
def material_catalog() -> dict[str, dict]:
    sheet = openpyxl.load_workbook(CATALOG, data_only=True, read_only=True).worksheets[0]
    rows = sheet.iter_rows(values_only=True)
    if tuple(next(rows)[:5]) != _HEADERS:
        raise ValidationError(f"{CATALOG.name} debe tener las columnas {', '.join(_HEADERS)}.", code="INVALID_MATERIAL_CATALOG")
    return {
        str(name).strip(): {"name": str(name).strip(), "Fy": float(fy), "Fu": float(fu), "Ry": float(ry), "Rt": float(rt)}
        for name, fy, fu, ry, rt in (r[:5] for r in rows) if name
    }


def material_by_name(name) -> dict:
    """Fy and Fu of one material of the catalog; JSON inputs give the name, never the values."""
    catalog = material_catalog()
    if not isinstance(name, str):
        raise ValidationError(
            "material debe ser el nombre de un material de Materiales.xlsx; no indique Fy ni Fu.",
            code="INVALID_MATERIAL",
            details={"available": sorted(catalog)},
        )
    if name not in catalog:
        raise ValidationError(
            f"El material {name} no está en Materiales.xlsx.", code="UNKNOWN_MATERIAL", details={"available": sorted(catalog)}
        )
    return catalog[name]
