"""Load cases from the Element Forces tables that ETABS exports to Excel (beams, columns and braces).

A template is an ordinary input (verification or design) without cases and with
etabs = {forces, combinations, unique_names}: the two workbooks, relative to the template, and the Unique Names of the
elements that make up the member. The analyst guarantees that those elements can be unified in one member with
exactly the same characteristics (shape, material, lengths, bracing): the table cannot show it, only their lengths are
compared, and a difference is a warning (user's decision of 2026-12-02). Every row of every listed combination of
every listed element is a case: all the stations, and Max and Min as two states (user's decision of
2026-12-02). The combinations workbook gives the condition of each combination (ultimate, overstrength, construction or
fire) and the temperatures of the fire ones: every load of the repository comes from ETABS (user's decision of
2026-12-03), so a template carries no forces, condition or fire of its own. The ETABS axes and signs are those of the
program (docs/axes.md): P, V2 -> Vy_2, V3 -> Vx_3, M2 -> My_2, M3 -> Mx_3. T is not used (H3 is not programmed): a
warning says how many rows have it. The service table is not used yet. Unless the template declares flexure.Cb, each
case gets the Cb of F1-1 of its unbraced segment (domain/flexure.segment_cb).
"""
import math
import unicodedata
from pathlib import Path

import openpyxl

from .domain.flexure import segment_cb
from .errors import ValidationError

SHEETS = ("Element Forces - Beams", "Element Forces - Columns", "Element Forces - Braces")
COLUMNS = ("Unique Name", "Output Case", "Case Type", "Step Type", "Station", "P", "V2", "V3", "T", "M2", "M3")
UNITS = {"Station": "m", "P": "kN", "V2": "kN", "V3": "kN", "T": "kN-m", "M2": "kN-m", "M3": "kN-m"}
FORCES = (("P", "P"), ("V2", "Vy_2"), ("V3", "Vx_3"), ("M2", "My_2"), ("M3", "Mx_3"))
TORSION_TOLERANCE = 1e-9
LENGTH_TOLERANCE = 0.01      # elements of one member: their last stations within 1 %
CONDITIONS = {"ultima": "ultimate", "sobrerresistencia": "overstrength", "construccion": "construction", "incendio": "fire"}
TEMPERATURES = {"t acero (c)": "steel_temperature", "t concreto (c)": "concrete_temperature", "t barras (c)": "bar_temperature"}
LAYERS_SHEET = "Temperaturas por capas"
PROFILES = {"concreto": "concrete_layers", "alma": "web_layers", "alas": "flange_layers"}
# A template carries the member; the load cases (forces, condition, temperatures) come only from the ETABS workbooks.
LOAD_FIELDS = ("cases", "name", "P", "Mx_3", "My_2", "Vy_2", "Vx_3", "condition", "fire", "station")


def _plain(text) -> str:
    """Accents, case and spaces do not matter in the combinations workbook."""
    decomposed = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode()
    return " ".join(decomposed.split()).lower()


def _workbook(path: Path):
    if not path.is_file():
        raise ValidationError(f"No se encontró el Excel de ETABS {path}.", code="ETABS_FILE_MISSING", details={"path": str(path)})
    return openpyxl.load_workbook(path, read_only=True, data_only=True)


def _combinations(path: Path) -> dict[str, dict]:
    """The ultimate combinations with Usar = Sí of the sheet Combinaciones, with the condition of each one and, in fire, its
    temperatures (columns T acero, T concreto, T barras and the sheet Temperaturas por capas)."""
    book = _workbook(path)
    if "Combinaciones" not in book.sheetnames:
        raise ValidationError("El Excel de combinaciones debe tener la hoja Combinaciones.", code="ETABS_COMBINATIONS_INVALID")
    rows = list(book["Combinaciones"].iter_rows(values_only=True))
    headers = [_plain(h) for h in rows[0]] if rows else []
    missing = [name for name in ("combinacion", "tipo", "usar", "condicion") if name not in headers]
    if missing:
        raise ValidationError("Faltan columnas en el Excel de combinaciones (Combinacion, Tipo, Usar, Condicion).",
                              code="ETABS_COMBINATIONS_INVALID", details={"missing": missing})
    column = {h: i for i, h in enumerate(headers) if h}
    layers = _layers(book)
    chosen: dict[str, dict] = {}
    seen: set[str] = set()
    for number, row in enumerate(rows[1:], start=2):
        if row is None or row[column["combinacion"]] is None or not str(row[column["combinacion"]]).strip():
            continue
        combination = str(row[column["combinacion"]]).strip()
        if combination in seen:
            raise ValidationError(f"La combinación {combination} se repite en el Excel de combinaciones.",
                                  code="ETABS_COMBINATIONS_INVALID", details={"row": number})
        seen.add(combination)
        kind, use = _plain(row[column["tipo"]]), _plain(row[column["usar"]])
        if kind not in ("ultima", "servicio") or use not in ("si", "no"):
            raise ValidationError("Tipo debe ser Última o Servicio y Usar, Sí o No.", code="ETABS_COMBINATIONS_INVALID",
                                  details={"row": number, "combination": combination})
        if kind != "ultima" or use != "si":
            continue
        condition = CONDITIONS.get(_plain(row[column["condicion"]]))
        if condition is None:
            raise ValidationError("Condicion de una combinación Última: Última, Sobrerresistencia, Construcción o Incendio.",
                                  code="ETABS_COMBINATIONS_INVALID", details={"row": number, "combination": combination})
        chosen[combination] = {"condition": condition}
        fire = {key: float(row[column[h]]) for h, key in TEMPERATURES.items()
                if h in column and row[column[h]] not in (None, "")}
        fire |= layers.pop(combination, {})
        if condition == "fire":
            chosen[combination]["fire"] = fire
        elif fire:
            raise ValidationError("Solo una combinación con Condicion Incendio lleva temperaturas.",
                                  code="ETABS_COMBINATIONS_INVALID", details={"row": number, "combination": combination})
    if not chosen:
        raise ValidationError("El Excel de combinaciones no tiene ninguna combinación Última con Usar = Sí.",
                              code="ETABS_COMBINATIONS_INVALID")
    if layers:
        raise ValidationError("Temperaturas por capas de combinaciones que no son Incendio con Usar = Sí.",
                              code="ETABS_COMBINATIONS_INVALID", details={"combinations": sorted(layers)})
    return chosen


def _layers(book) -> dict[str, dict]:
    """Sheet Temperaturas por capas (Combinacion, Perfil, Espesor, T): the layers of each combination, in their order, from
    the plate towards mid-thickness; Perfil is concreto, alma or alas."""
    if LAYERS_SHEET not in book.sheetnames:
        return {}
    rows = list(book[LAYERS_SHEET].iter_rows(values_only=True))
    headers = [_plain(h) for h in rows[0]] if rows else []
    missing = [name for name in ("combinacion", "perfil", "espesor (mm)", "t (°c)") if _plain(name) not in headers]
    if missing:
        raise ValidationError(f"Faltan columnas en la hoja {LAYERS_SHEET} (Combinacion, Perfil, Espesor (mm), T (°C)).",
                              code="ETABS_COMBINATIONS_INVALID", details={"missing": missing})
    name, profile, thickness, temperature = (headers.index(_plain(h)) for h in
                                             ("combinacion", "perfil", "espesor (mm)", "t (°c)"))
    found: dict[str, dict] = {}
    for number, row in enumerate(rows[1:], start=2):
        if row is None or row[name] is None or not str(row[name]).strip():
            continue
        key = PROFILES.get(_plain(row[profile]))
        if key is None or row[thickness] is None or row[temperature] is None:
            raise ValidationError(f"Fila incompleta en la hoja {LAYERS_SHEET}: Perfil es concreto, alma o alas.",
                                  code="ETABS_COMBINATIONS_INVALID", details={"row": number})
        found.setdefault(str(row[name]).strip(), {}).setdefault(key, []).append(
            {"thickness": float(row[thickness]), "T": float(row[temperature])})
    return found


def _force_rows(path: Path, unique_names: list[str]) -> list[dict]:
    """The rows of the listed elements, from the sheet that has them, with the units checked."""
    book = _workbook(path)
    rows: list[dict] = []
    for sheet in (s for s in SHEETS if s in book.sheetnames):
        table = list(book[sheet].iter_rows(values_only=True))
        headers, units = [str(h).strip() if h else h for h in table[1]], table[2]
        missing = [c for c in COLUMNS if c not in headers]
        if missing:
            raise ValidationError(f"Faltan columnas en la tabla {sheet}.", code="ETABS_TABLE_INVALID", details={"missing": missing})
        wrong = {c: units[headers.index(c)] for c, unit in UNITS.items() if str(units[headers.index(c)]).strip() != unit}
        if wrong:
            raise ValidationError("Unidades de la tabla de ETABS distintas de m, kN y kN-m.", code="ETABS_TABLE_INVALID",
                                  details={"sheet": sheet, "units": wrong})
        for row in table[3:]:
            record = {c: row[headers.index(c)] for c in COLUMNS}
            record["Element"] = row[headers.index("Element")] if "Element" in headers else None   # sub-element of a split frame
            if str(record["Unique Name"]) in unique_names and str(record["Case Type"]).strip() == "Combination":
                rows.append(record)
    if not rows and not any(s in book.sheetnames for s in SHEETS):
        raise ValidationError(f"El Excel no tiene ninguna de las tablas {', '.join(SHEETS)}.", code="ETABS_TABLE_INVALID")
    return rows


def _combinations_of_the_elements(combinations: dict[str, dict], rows: list[dict], unique_names: list[str],
                                  warnings: list[str]) -> dict[str, dict]:
    """The chosen combinations that the declared elements have. One workbook serves the whole project, so a combination of
    other members is skipped with a warning (user's decision of 2026-12-03); one that only some elements have is an error."""
    in_table = {str(r["Output Case"]).strip() for r in rows}
    per_element = {n: {str(r["Output Case"]).strip() for r in rows if str(r["Unique Name"]) == n} for n in unique_names}
    partial = sorted(c for c in set(combinations) & in_table if any(c not in found for found in per_element.values()))
    if partial:
        raise ValidationError("Combinaciones con Usar = Sí que unos Unique Name declarados tienen y otros no.",
                              code="ETABS_COMBINATION_MISSING", details={"combinations": partial})
    absent = set(combinations) - in_table
    if absent:
        warnings.append(f"{len(absent)} combinaciones con Usar = Sí no tienen filas de los Unique Name declarados "
                        "en la tabla de ETABS: se omiten.")
    found = {k: v for k, v in combinations.items() if k in in_table}
    if not found:
        raise ValidationError("Ninguna combinación Última con Usar = Sí tiene filas de los Unique Name declarados.",
                              code="ETABS_COMBINATION_MISSING", details={"unique_names": unique_names})
    return found


def expand_template(template: dict, folder: Path) -> tuple[dict, dict[str, str], list[str]]:
    """The input with its cases from ETABS, the element (Unique Name) of each case, and the import warnings."""
    etabs = template.get("etabs")
    if not isinstance(etabs, dict) or not {"forces", "combinations", "unique_names"} <= set(etabs):
        raise ValidationError("etabs lleva forces, combinations y unique_names.", code="ETABS_TEMPLATE_INVALID")
    loads = [k for k in LOAD_FIELDS if k in template]
    if loads:
        raise ValidationError("Una plantilla de ETABS no lleva cases, fuerzas, condition ni fire: salen de los Excel.",
                              code="ETABS_TEMPLATE_INVALID", details={"fields": loads})
    unique_names = [str(n) for n in etabs["unique_names"]]
    if not unique_names or len(set(unique_names)) != len(unique_names):
        raise ValidationError("etabs.unique_names: lista de Unique Name sin repetir.", code="ETABS_TEMPLATE_INVALID")
    combinations = _combinations(folder / etabs["combinations"])
    rows = _force_rows(folder / etabs["forces"], unique_names)
    absent = [n for n in unique_names if not any(str(r["Unique Name"]) == n for r in rows)]
    if absent:
        raise ValidationError("Unique Name sin fuerzas en la tabla de ETABS.", code="ETABS_ELEMENT_MISSING",
                              details={"unique_names": absent})
    warnings: list[str] = []
    combinations = _combinations_of_the_elements(combinations, rows, unique_names, warnings)
    in_table = {str(r["Output Case"]).strip() for r in rows}
    lengths = {n: max(float(r["Station"]) for r in rows if str(r["Unique Name"]) == n) for n in unique_names}
    if max(lengths.values()) - min(lengths.values()) > LENGTH_TOLERANCE * max(lengths.values()):
        warnings.append("Los Unique Name declarados no tienen la misma longitud en ETABS (última estación: "
                        + ", ".join(f"{n} = {v:.3f} m" for n, v in lengths.items())
                        + "); el analista garantiza que se unifican en un mismo perfil con características iguales.")
    ignored = sorted(in_table - set(combinations))
    if ignored:
        warnings.append(f"Combinaciones de ETABS ignoradas (no están con Tipo Última y Usar Sí): {', '.join(ignored)}.")
    cases, element_of = [], {}
    torsion, largest_torque, construction_axial = 0, 0.0, 0
    for row in rows:
        combination = str(row["Output Case"]).strip()
        if combination not in combinations:
            continue
        step = str(row["Step Type"]).strip() if row["Step Type"] not in (None, "", "None") else ""
        piece = f" ({row['Element']})" if row["Element"] else ""      # a station shared by two sub-elements appears twice
        name = f"{row['Unique Name']} · {combination}{' ' + step if step else ''} · x = {float(row['Station']):.3f} m{piece}"
        if name in element_of:
            raise ValidationError(f"Fila repetida en la tabla de ETABS: {name}.", code="ETABS_TABLE_INVALID")
        element_of[name] = str(row["Unique Name"])
        case = ({"name": name, **{key: float(row[column] or 0.0) for column, key in FORCES}} | combinations[combination]
                | {"station": {"element": str(row["Unique Name"]), "combination": f"{combination}{' ' + step if step else ''}",
                               "x": float(row["Station"])}})
        if case["condition"] == "construction" and case["P"]:        # I3.1b: the steel section alone, flexure and shear
            construction_axial += 1
            case["P"] = 0.0
        cases.append(case)
        torque = abs(float(row["T"] or 0.0))
        torsion += torque > TORSION_TOLERANCE
        largest_torque = max(largest_torque, torque)
    if torsion:
        warnings.append(f"{torsion} filas de ETABS tienen torsión T (máximo |T| = {largest_torque:.4f} kN·m): no se evalúa "
                        "(H3 no está programada).")
    if construction_axial:
        warnings.append(f"{construction_axial} filas de combinaciones de construcción traen P: no se usa (un case de "
                        "construcción revisa flexión y cortante con el acero solo, I3.1b).")
    if "Cb" not in (template.get("flexure") or {}):       # a declared Cb rules (user's decision of 2026-12-02)
        _with_cb(cases, rows, combinations, _unbraced_length_m(template))
    payload = {k: v for k, v in template.items() if k != "etabs"} | {"cases": cases}
    return payload, element_of, warnings


def _unbraced_length_m(template: dict) -> float | None:
    """Lb of the major axis, min(Ly_2, Lz_1) of the ultimate lengths (DF-13), in m; None without lengths."""
    lengths = template.get("lengths") or {}
    lengths = lengths.get("ultimate", lengths)
    given = [lengths[k] for k in ("Ly_2", "Lz_1") if isinstance(lengths.get(k), (int, float))]
    return min(given) / 1000 if given else None


def _with_cb(cases: list[dict], rows: list[dict], combinations: dict[str, dict], lb: float | None) -> None:
    """Cb of F1-1 for each case: the |M3| diagram of its element, combination and step, over the unbraced segment of
    length Lb that holds its station, counted from station 0 (user's decision of 2026-12-02)."""
    if not lb:
        return
    diagrams: dict[tuple, tuple[list[float], list[float]]] = {}
    keys = []
    for row in rows:
        combination = str(row["Output Case"]).strip()
        if combination not in combinations:
            continue
        key = (str(row["Unique Name"]), combination, str(row["Step Type"]))
        stations, moments = diagrams.setdefault(key, ([], []))
        stations.append(float(row["Station"]))
        moments.append(float(row["M3"] or 0.0))
        keys.append((key, float(row["Station"])))
    found: dict[tuple, dict | None] = {}
    for case, (key, x) in zip(cases, keys):
        stations, moments = diagrams[key]
        last = max(stations)
        k = min(math.floor(x / lb + 1e-12), math.floor((last - 1e-9) / lb)) if last > 0 else 0
        if (key, k) not in found:
            found[(key, k)] = segment_cb(stations, moments, k * lb, (k + 1) * lb)
        cb = found[(key, k)]
        if cb is not None:
            case["flexure"] = {"Cb": cb["Cb"], "Cb_F1_1": {name: cb[name] for name in
                                                          ("Mmax", "MA", "MB", "MC", "segment_start", "segment_end")}}


def element_groups(executions: list, element_of: dict[str, str]) -> dict[str, list]:
    """The cases of each element (Unique Name), in the order of the table: one report each."""
    groups: dict[str, list] = {}
    for execution in executions:
        groups.setdefault(element_of[execution[0]], []).append(execution)
    return groups
