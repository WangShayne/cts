import logging
from dataclasses import dataclass, field
from docx import Document as DocxDocument
from docx.table import Table as DocxTable
from docx.oxml.ns import qn

logger = logging.getLogger(__name__)


@dataclass
class ParsedParagraph:
    text: str
    level: int
    style: str
    is_heading: bool = False


@dataclass
class ParsedTableRow:
    row_index: int
    data: dict[str, str]
    is_merged: bool = False


@dataclass
class ParsedTable:
    table_index: int
    headers: list[str]
    rows: list[ParsedTableRow]


@dataclass
class ParsedWordDocument:
    paragraphs: list[ParsedParagraph]
    tables: list[ParsedTable]


def _get_table_cell_text(cell) -> str:
    return cell.text.strip() if cell.text else ""


def _detect_vmerge(cell) -> bool:
    """Check if a cell is vertically merged (continuation)."""
    tc = cell._tc
    vmerge = tc.find(qn("w:tcPr"))
    if vmerge is not None:
        vm = vmerge.find(qn("w:vMerge"))
        if vm is not None:
            return vm.get(qn("w:val")) is None
    return False


def _get_grid_span(cell) -> int:
    tc = cell._tc
    tc_pr = tc.find(qn("w:tcPr"))
    if tc_pr is not None:
        gs = tc_pr.find(qn("w:gridSpan"))
        if gs is not None:
            return int(gs.get(qn("w:val"), 1))
    return 1


def _parse_table(table: DocxTable, table_index: int) -> ParsedTable:
    if not table.rows:
        return ParsedTable(table_index=table_index, headers=[], rows=[])

    header_row = table.rows[0]
    headers = []
    for cell in header_row.cells:
        text = _get_table_cell_text(cell)
        if text and text not in headers:
            headers.append(text)
        elif not text:
            headers.append(f"Column_{len(headers) + 1}")

    prev_values: dict[int, str] = {}
    rows = []
    for row_idx, row in enumerate(table.rows[1:], start=1):
        row_data = {}
        col_idx = 0
        is_merged = False
        for cell in row.cells:
            if col_idx >= len(headers):
                break
            text = _get_table_cell_text(cell)

            if _detect_vmerge(cell):
                is_merged = True
                text = prev_values.get(col_idx, text)

            span = _get_grid_span(cell)
            header_key = headers[col_idx] if col_idx < len(headers) else f"Column_{col_idx}"
            row_data[header_key] = text
            prev_values[col_idx] = text

            col_idx += span

        all_empty = all(not v for v in row_data.values())
        if not all_empty:
            rows.append(ParsedTableRow(row_index=row_idx, data=row_data, is_merged=is_merged))

    return ParsedTable(table_index=table_index, headers=headers, rows=rows)


def _heading_level(para) -> int:
    style_name = para.style.name if para.style else ""
    if "Heading" in style_name:
        try:
            return int(style_name.split()[-1])
        except (ValueError, IndexError):
            return 1
    outline_lvl = para._element.find(f".//{qn('w:outlineLvl')}")
    if outline_lvl is not None:
        return int(outline_lvl.get(qn("w:val"), 0)) + 1
    return 0


def parse_word(file_path: str) -> ParsedWordDocument:
    doc = DocxDocument(file_path)

    paragraphs = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        level = _heading_level(para)
        paragraphs.append(ParsedParagraph(
            text=text,
            level=level,
            style=para.style.name if para.style else "",
            is_heading=level > 0,
        ))

    tables = []
    for idx, table in enumerate(doc.tables):
        parsed = _parse_table(table, idx)
        if parsed.rows:
            tables.append(parsed)

    return ParsedWordDocument(paragraphs=paragraphs, tables=tables)
