"""The report as PDF, drawn from the document model. Requires fpdf2 ([pdf] extra).

Same look as the reports of StructureLab_RC (user's decision of 2026-12-02): sober and formal, one dark blue accent for
titles, rules and table headers, alternate shaded rows, Segoe UI (or another system TrueType font) at small sizes.
"""
import logging
import math
from collections.abc import Sequence
from pathlib import Path

from .glossary import STATUS_TEXT, fmt

_SIZES = {"title": 14.0, "h1": 11.0, "h2": 9.0, "h3": 8.0, "h4": 7.5, "caption": 7.0, "body": 7.0, "small": 6.0}
_LINE = 3.6                                   # mm per line of body text
_GAP = {"h1": 4.0, "h2": 2.5, "h3": 2.0, "h4": 1.5, "caption": 1.2}
_ROOM = {"h1": 30, "h2": 25, "h3": 20, "h4": 18, "caption": 14}   # a title never stays alone at the foot of a page
_ACCENT = (31, 56, 100)                       # titles, rules and table headers
_HEADER_TEXT = (255, 255, 255)
_ZEBRA = (244, 246, 249)                      # alternate rows
_RULE = (200, 206, 216)                       # table borders
_MUTED = (90, 98, 110)                        # notes and labels
_HIGHLIGHT = (255, 248, 225)                  # the governing row of a table
_STATUS_COLOR = {"PASS": (46, 125, 50), "FAIL": (192, 0, 0), "INCOMPLETE": (191, 120, 0)}
_SERIES = {True: (42, 120, 214), False: (235, 104, 52)}   # the two series of the interaction diagram
_FONT_CANDIDATES = [  # (regular, bold); the first pair found on this machine is embedded
    ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
]
_LATIN1 = {"φ": "phi", "λ": "lambda", "Σ": "sum", "≤": "<=", "≥": ">=", "→": "->", "—": "-", "–": "-",
           "−": "-", "²": "2", "³": "3", "⁴": "4", "⁶": "6", "r̄o": "ro", "α": "alpha", "δ": "delta", "·": "."}
TABLE_MIN_FONT = 5.5  # pt: a wide table takes smaller letters before it breaks a word


def _column_widths(minimums: Sequence[float], weights: Sequence[float], total: float) -> list[float]:
    """Column widths (mm): each one holds its longest word; what remains is shared by weight (what each column lacks to
    fit on one line). A word breaks only if the minimums exceed the total."""
    spare = total - sum(minimums)
    if spare <= 0:
        return [total * m / sum(minimums) for m in minimums]
    if sum(weights) <= 0:
        return [m + spare / len(minimums) for m in minimums]
    return [m + spare * w / sum(weights) for m, w in zip(minimums, weights)]


def _axis_scale(largest: float) -> tuple[float, float]:
    """Round axis maximum and step, about four intervals: 1, 2, 2.5 or 5 times a power of ten."""
    raw = (largest or 1.0) / 4
    power = 10 ** math.floor(math.log10(raw))
    step = next(s * power for s in (1, 2, 2.5, 5, 10) if s * power >= raw)
    return step * math.ceil(largest / step + 1e-9) if largest else step * 4, step


class _Renderer:
    """One PDF: each kind of block has its own method."""

    def __init__(self, FPDF):
        renderer = self

        class Report(FPDF):  # type: ignore[valid-type, misc]  # fpdf2 is an optional extra, imported when a PDF is requested
            running: str | None = ""

            def header(self):
                if self.page_no() == 1 or not self.running:
                    return
                self.set_font(renderer.font, "", _SIZES["small"])
                self.set_text_color(*_MUTED)
                self.cell(0, 4, renderer.clean(self.running), new_x="LMARGIN", new_y="NEXT")
                self.set_draw_color(*_RULE)
                self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
                self.set_text_color(0, 0, 0)
                self.ln(3)

            def footer(self):
                self.set_y(-10)
                self.set_font(renderer.font, "", _SIZES["small"])
                self.set_text_color(*_MUTED)
                self.cell(0, 4, renderer.clean(f"StructureLab_HFS · ANSI/AISC 360-22 · página {self.page_no()} / {{nb}}"),
                          align="R")
                self.set_text_color(0, 0, 0)

        self.pdf = pdf = Report(orientation="P", format="A4")
        pdf.set_margins(15, 12, 15)
        pdf.set_auto_page_break(True, margin=14)
        self.font = "Helvetica"
        self.unicode_font = next(((r, b) for r, b in _FONT_CANDIDATES if Path(r).is_file() and Path(b).is_file()), None)
        if self.unicode_font:
            pdf.add_font("Body", "", self.unicode_font[0])
            pdf.add_font("Body", "B", self.unicode_font[1])
            self.font = "Body"

    def clean(self, text: str) -> str:
        if self.unicode_font:
            return text
        for k, v in _LATIN1.items():
            text = text.replace(k, v)
        return text.encode("latin-1", "replace").decode("latin-1")

    def width(self) -> float:
        return self.pdf.w - self.pdf.l_margin - self.pdf.r_margin

    def text(self, text: str, size: float, bold: bool = False, gap: float = 0.0) -> None:
        pdf = self.pdf
        pdf.set_font(self.font, "B" if bold else "", size)
        pdf.ln(gap)
        pdf.multi_cell(0, size * 0.5 + 1, self.clean(text) or " ", new_x="LMARGIN", new_y="NEXT")

    def heading(self, kind: str, text: str) -> None:
        """Titles in the accent color (the lower levels in grey); a chapter with a rule below."""
        pdf = self.pdf
        if pdf.get_y() + _ROOM[kind] > pdf.page_break_trigger:
            pdf.add_page()
        pdf.set_text_color(*(_ACCENT if kind in {"h1", "h2", "h3"} else _MUTED))
        self.text(text, _SIZES[kind], bold=True, gap=_GAP[kind])
        pdf.set_text_color(0, 0, 0)
        if kind == "h1":
            y = pdf.get_y() + 0.5
            pdf.set_draw_color(*_ACCENT)
            pdf.set_line_width(0.3)
            pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
            pdf.set_line_width(0.2)
            pdf.ln(2)

    def title(self, b: dict) -> None:
        """The member, its data in two columns and a bar with the result and the largest DCR."""
        pdf = self.pdf
        pdf.running = f"Memoria de cálculo — {b['member']}" + (f" · {b['case']}" if b.get("case") else "")
        pdf.set_text_color(*_ACCENT)
        self.text(f"Memoria de cálculo · {b['action']}", _SIZES["small"], bold=True)
        self.text(b["member"] + (f" · {b['case']}" if b.get("case") else ""), _SIZES["title"], bold=True)
        pdf.set_text_color(0, 0, 0)
        y = pdf.get_y() + 1
        pdf.set_draw_color(*_ACCENT)
        pdf.set_line_width(0.5)
        pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
        pdf.set_line_width(0.2)
        pdf.set_y(y + 2)
        for key, value in b["meta"]:
            pdf.set_font(self.font, "B", _SIZES["body"])
            pdf.set_text_color(*_MUTED)
            pdf.cell(32, _LINE + 0.4, self.clean(key))
            pdf.set_text_color(0, 0, 0)
            pdf.set_font(self.font, "", _SIZES["body"])
            pdf.multi_cell(0, _LINE + 0.4, self.clean(str(value)), new_x="LMARGIN", new_y="NEXT")
        ratio = "" if b["ratio"] is None else f"     Demanda/capacidad máx. = {b['ratio']:.3f}"
        pdf.ln(2)
        pdf.set_fill_color(*_STATUS_COLOR[b["status"]])
        pdf.set_text_color(*_HEADER_TEXT)
        pdf.set_font(self.font, "B", _SIZES["h1"])
        pdf.cell(0, 8, self.clean(f"  RESULTADO: {STATUS_TEXT[b['status']]}{ratio}"), fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
        pdf.ln(2)

    def summary(self, b: dict) -> None:
        """One line per review: its title, strength and DCR."""
        for label, values in b["items"]:
            self.text(f"•  {label} {', '.join(values)}", _SIZES["body"])
        self.pdf.ln(1)

    def kv(self, b: dict) -> None:
        pdf = self.pdf
        for key, value in b["items"]:
            label = self.clean(f"{key}: ")
            pdf.set_font(self.font, "B", _SIZES["body"])
            pdf.cell(min(pdf.get_string_width(label) + 1, self.width() * 0.45), _LINE + 0.4, label)
            pdf.set_font(self.font, "", _SIZES["body"])
            pdf.multi_cell(0, _LINE + 0.4, self.clean(str(value)), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    def paragraph(self, b: dict, kind: str) -> None:
        pdf = self.pdf
        pdf.set_text_color(*(_MUTED if kind == "note" else (0, 0, 0)))
        self.text(("•  " if kind == "note" else "") + b["text"], _SIZES["body"])
        pdf.set_text_color(0, 0, 0)
        pdf.ln(0.6)

    def alert(self, b: dict) -> None:
        pdf = self.pdf
        pdf.set_text_color(*_STATUS_COLOR["INCOMPLETE"])
        self.text("! " + b["text"] + (f"\nDetalle: {b['detail']}" if b.get("detail") else ""), _SIZES["body"], bold=True)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(1)

    def table(self, headers: list, rows: list, highlight=None) -> None:
        """Header in the accent color, alternate shaded rows and thin borders; the governing row in bold over a light
        fill. The header repeats on a new page."""
        pdf, clean = self.pdf, self.clean
        heads = [clean(str(h)) for h in headers]
        texts = [[clean(fmt(v)) for v in row] for row in rows]
        numeric = [bool(rows) and all(isinstance(r[i], (int, float)) and not isinstance(r[i], bool) for r in rows)
                   for i in range(len(headers))]
        size = _SIZES["body"]
        widths = self.widths(heads, texts, size)
        while widths is None and size > TABLE_MIN_FONT:
            size -= 0.25
            widths = self.widths(heads, texts, size)
        if widths is None:
            widths = self.widths(heads, texts, size, force=True)
        assert widths is not None
        line = size * 0.5 + 0.1
        head = self.height(heads, widths, size, True, line)
        heights = [self.height(row, widths, size, index == highlight, line) for index, row in enumerate(texts)]
        if pdf.get_y() + head + (heights[0] if heights else 0) > pdf.page_break_trigger:
            pdf.add_page()
        pdf.set_draw_color(*_RULE)
        pdf.set_line_width(0.15)
        self.row(heads, widths, size, line, head, header=True)
        for index, row in enumerate(texts):
            if pdf.get_y() + heights[index] > pdf.page_break_trigger:
                pdf.add_page()
                self.row(heads, widths, size, line, head, header=True)
            self.row(row, widths, size, line, heights[index], shade=index % 2 == 1, bold=index == highlight, numeric=numeric)
        pdf.set_line_width(0.2)
        pdf.ln(1.5)

    def widths(self, heads: list[str], texts: list[list[str]], size: float, force: bool = False) -> list[float] | None:
        """Natural widths if they fit; else each column keeps its longest word and the rest is shared by what each one
        lacks to fit on one line. None when the longest words do not fit at this size (unless forced)."""
        pdf, pad = self.pdf, 2 * self.pdf.c_margin + 1
        natural, minimum = [], []
        for i, head in enumerate(heads):
            pdf.set_font(self.font, "B", size)
            longest = pdf.get_string_width(head)
            word = max((pdf.get_string_width(part) for part in head.split()), default=0.0)
            pdf.set_font(self.font, "B", size)       # the governing row is bold: measure the widest case
            for row in texts:
                longest = max(longest, pdf.get_string_width(row[i]))
                word = max([word] + [pdf.get_string_width(part) for part in row[i].split()])
            natural.append(longest + pad)
            minimum.append(min(word, longest) + pad)
        total = self.width()
        if sum(natural) <= total:
            return natural
        if sum(minimum) > total and not force:
            return None
        return _column_widths(minimum, [n - m for n, m in zip(natural, minimum)], total)

    def height(self, row: list[str], widths: list[float], size: float, bold: bool, line: float) -> float:
        """Lines of the tallest cell, measured with the font the row is drawn with (bold for the header and the
        governing row)."""
        pdf = self.pdf
        pdf.set_font(self.font, "B" if bold else "", size)
        count = max(len(pdf.multi_cell(w, line, text, dry_run=True, output="LINES")) if text else 1
                    for w, text in zip(widths, row))
        return count * line + 1.0

    def row(self, row: list[str], widths: list[float], size: float, line: float, height: float, *, header: bool = False,
            shade: bool = False, bold: bool = False, numeric: list[bool] | None = None) -> None:
        pdf = self.pdf
        y, x = pdf.get_y(), pdf.l_margin
        fill = _ACCENT if header else (_HIGHLIGHT if bold else (_ZEBRA if shade else None))
        for column, (w, text) in enumerate(zip(widths, row)):
            pdf.set_xy(x, y)
            pdf.set_font(self.font, "B" if header or bold else "", size)
            pdf.set_text_color(*(_HEADER_TEXT if header else (0, 0, 0)))
            if fill is not None:
                pdf.set_fill_color(*fill)
            pdf.rect(x, y, w, height, style="DF" if fill is not None else "D")
            pdf.set_xy(x, y + 0.5)
            align = "R" if numeric and numeric[column] and not header else "L"
            pdf.multi_cell(w, line, text, border=0, align=align)
            x += w
        pdf.set_text_color(0, 0, 0)
        pdf.set_xy(pdf.l_margin, y + height)

    def chart(self, b: dict) -> None:
        """P-M diagram: thin lines, one axis, legend for the two series, direct labels on the nominal points only."""
        pdf, FONT, clean = self.pdf, self.font, self.clean
        w, h = 120.0, 70.0
        if pdf.get_y() + h + 22 > pdf.h - pdf.b_margin:
            pdf.add_page()
        x0, y0 = pdf.l_margin + 16, pdf.get_y() + 12
        all_points = [q for series in b["series"] for q in series["points"]]
        demand = b.get("demand")
        top_x, step_x = _axis_scale(max([q[0] for q in all_points] + ([demand[0]] if demand else [])))
        top_y, step_y = _axis_scale(max([q[1] for q in all_points] + ([demand[1]] if demand else [])))
        to_xy = lambda m, p: (x0 + m / top_x * w, y0 + h - p / top_y * h)  # noqa: E731
        pdf.set_font(FONT, "B", _SIZES["h4"])
        pdf.set_text_color(*_ACCENT)
        pdf.set_xy(pdf.l_margin, y0 - 11)
        pdf.cell(w + 16, 4, clean(b["title"]))
        pdf.set_font(FONT, "", _SIZES["small"])
        pdf.set_text_color(*_MUTED)
        pdf.set_draw_color(*_RULE)
        pdf.set_line_width(0.1)
        for i in range(round(top_y / step_y) + 1):
            gy = y0 + h - i * step_y / top_y * h
            pdf.line(x0, gy, x0 + w, gy)
            pdf.set_xy(x0 - 15, gy - 2)
            pdf.cell(14, 4, f"{i * step_y:g}", align="R")
        for i in range(round(top_x / step_x) + 1):
            gx = x0 + i * step_x / top_x * w
            pdf.set_xy(gx - 10, y0 + h + 0.5)
            pdf.cell(20, 4, f"{i * step_x:g}", align="C")
        pdf.set_xy(x0, y0 + h + 4.5)
        pdf.cell(w, 4, clean(b["x_label"]), align="C")
        pdf.set_xy(pdf.l_margin, y0 - 7)
        pdf.cell(30, 3, clean(b["y_label"]))
        pdf.set_draw_color(*_MUTED)
        pdf.line(x0, y0, x0, y0 + h)
        pdf.line(x0, y0 + h, x0 + w, y0 + h)
        for series in b["series"]:
            color = _SERIES[series["dash"]]
            pdf.set_draw_color(*color)
            pdf.set_fill_color(*color)
            pdf.set_line_width(0.5)
            if series["dash"]:
                pdf.set_dash_pattern(dash=1.6, gap=1.0)
            line = [to_xy(q[0], q[1]) for q in series["points"]]
            for a, c in zip(line, line[1:]):
                pdf.line(a[0], a[1], c[0], c[1])
            pdf.set_dash_pattern()
            pdf.set_font(FONT, "", _SIZES["body"])
            pdf.set_text_color(0, 0, 0)
            for (x, y), q in zip(line, series["points"]):
                pdf.ellipse(x - 0.8, y - 0.8, 1.6, 1.6, style="F")
                if q[2]:
                    pdf.set_xy(x + 0.8, y - 4.2)
                    pdf.cell(4, 3.5, q[2])
        legend_y = y0 + h + 9
        cursor = x0
        pdf.set_font(FONT, "", _SIZES["body"])
        pdf.set_text_color(0, 0, 0)
        for series in b["series"]:
            pdf.set_draw_color(*_SERIES[series["dash"]])
            pdf.set_line_width(0.5)
            if series["dash"]:
                pdf.set_dash_pattern(dash=1.6, gap=1.0)
            pdf.line(cursor, legend_y + 2, cursor + 7, legend_y + 2)
            pdf.set_dash_pattern()
            pdf.set_xy(cursor + 8, legend_y)
            label = clean(series["name"])
            pdf.cell(pdf.get_string_width(label) + 1, 4, label)
            cursor += pdf.get_string_width(label) + 13
        if demand:
            mx, my = to_xy(demand[0], demand[1])
            pdf.set_fill_color(0, 0, 0)
            pdf.set_draw_color(255, 255, 255)
            pdf.set_line_width(0.3)
            pdf.ellipse(mx - 1.2, my - 1.2, 2.4, 2.4, style="DF")
            pdf.set_xy(mx + 1.4, my - 1.8)
            pdf.cell(16, 3.5, "(Mr, Pr)")
            pdf.ellipse(cursor, legend_y + 0.9, 2.2, 2.2, style="DF")
            pdf.set_xy(cursor + 3, legend_y)
            pdf.cell(25, 4, "Demanda (Mr, Pr)")
        pdf.set_line_width(0.2)
        pdf.set_draw_color(*_RULE)
        pdf.set_xy(pdf.l_margin, legend_y + 7)

    def draw(self, blocks: list[dict]) -> None:
        self.pdf.running = None
        self.pdf.add_page()
        for b in blocks:
            kind = b["kind"]
            if kind in _ROOM:
                self.heading(kind, b["text"])
            elif kind == "title":
                self.title(b)
            elif kind == "summary":
                self.summary(b)
            elif kind == "kv":
                self.kv(b)
            elif kind == "table":
                self.table(b["headers"], b["rows"], highlight=b.get("highlight"))
            elif kind in {"p", "note"}:
                self.paragraph(b, kind)
            elif kind == "chart":
                self.chart(b)
            elif kind == "alert":
                self.alert(b)


def pdf_bytes(documents: list[list[dict]]) -> bytes:
    """PDF in memory from report_blocks() documents (each one from a new page). Requires fpdf2 ([pdf] extra)."""
    try:
        from fpdf import FPDF
    except ImportError as exc:
        raise RuntimeError('PDF output requires fpdf2: pip install -e ".[pdf]"') from exc
    logging.getLogger("fontTools").setLevel(logging.ERROR)  # font subsetting chatter
    renderer = _Renderer(FPDF)
    for blocks in documents:
        renderer.draw(blocks)
    return bytes(renderer.pdf.output())
