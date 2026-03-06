import hashlib
import logging
from dataclasses import dataclass, field
from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.cell.cell import MergedCell

logger = logging.getLogger(__name__)


@dataclass
class ParsedRow:
    row_index: int
    data: dict[str, str]
    parent_row_index: int | None = None
    level: int = 0


@dataclass
class ParsedSheet:
    sheet_name: str
    headers: list[str]
    rows: list[ParsedRow]
    merge_info: dict = field(default_factory=dict)


def _resolve_merged_cells(ws: Worksheet) -> dict[tuple[int, int], str | None]:
    """Build a map from (row, col) -> actual value for merged cell regions."""
    merged_map = {}
    for merged_range in ws.merged_cells.ranges:
        min_row, min_col = merged_range.min_row, merged_range.min_col
        top_left_value = ws.cell(min_row, min_col).value
        for row in range(merged_range.min_row, merged_range.max_row + 1):
            for col in range(merged_range.min_col, merged_range.max_col + 1):
                merged_map[(row, col)] = top_left_value
    return merged_map


def _detect_header_row(ws: Worksheet, max_scan: int = 10) -> int:
    """Heuristic: find the row with the most non-empty cells as header."""
    best_row = 1
    best_count = 0
    for row_idx in range(1, min(max_scan + 1, ws.max_row + 1)):
        count = sum(1 for col in range(1, ws.max_column + 1) if ws.cell(row_idx, col).value)
        if count > best_count:
            best_count = count
            best_row = row_idx
    return best_row


def _get_cell_value(ws: Worksheet, row: int, col: int, merged_map: dict) -> str:
    if (row, col) in merged_map:
        val = merged_map[(row, col)]
    else:
        val = ws.cell(row, col).value
    return str(val).strip() if val is not None else ""


def generate_fingerprint(headers: list[str], col_count: int) -> str:
    raw = "|".join(h.lower().strip() for h in headers) + f"|cols={col_count}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def _detect_hierarchy(ws: Worksheet, merged_map: dict, header_row: int, first_col: int) -> dict[int, int | None]:
    """Detect parent-child relationships from merged cells in the first column."""
    parents: dict[int, int | None] = {}
    current_parent = None
    for row in range(header_row + 1, ws.max_row + 1):
        if (row, first_col) in merged_map:
            parent_row = None
            for mr in ws.merged_cells.ranges:
                if mr.min_col == first_col and mr.min_row <= row <= mr.max_row:
                    parent_row = mr.min_row
                    break
            if parent_row and parent_row != row:
                parents[row] = parent_row
                current_parent = parent_row
            else:
                parents[row] = None
                current_parent = row
        else:
            cell_val = ws.cell(row, first_col).value
            if cell_val:
                parents[row] = None
                current_parent = row
            else:
                parents[row] = current_parent
    return parents


def parse_excel(file_path: str, sheet_name: str | None = None, header_row: int | None = None) -> list[ParsedSheet]:
    wb = load_workbook(file_path, data_only=True)
    sheets_to_parse = [sheet_name] if sheet_name and sheet_name in wb.sheetnames else wb.sheetnames
    results = []

    for sn in sheets_to_parse:
        ws = wb[sn]
        if ws.max_row is None or ws.max_row < 2:
            continue

        merged_map = _resolve_merged_cells(ws)
        h_row = header_row if header_row else _detect_header_row(ws)

        headers = []
        for col in range(1, ws.max_column + 1):
            val = _get_cell_value(ws, h_row, col, merged_map)
            headers.append(val if val else f"Column_{col}")

        hierarchy = _detect_hierarchy(ws, merged_map, h_row, 1)

        rows = []
        for row_idx in range(h_row + 1, ws.max_row + 1):
            row_data = {}
            all_empty = True
            for col_idx in range(1, ws.max_column + 1):
                val = _get_cell_value(ws, row_idx, col_idx, merged_map)
                if col_idx - 1 < len(headers):
                    row_data[headers[col_idx - 1]] = val
                if val:
                    all_empty = False
            if all_empty:
                continue

            parent_idx = hierarchy.get(row_idx)
            level = 0
            if parent_idx is not None:
                level = 1
                check = parent_idx
                while check in hierarchy and hierarchy[check] is not None:
                    level += 1
                    check = hierarchy[check]

            rows.append(ParsedRow(
                row_index=row_idx,
                data=row_data,
                parent_row_index=parent_idx,
                level=level,
            ))

        results.append(ParsedSheet(
            sheet_name=sn,
            headers=headers,
            rows=rows,
            merge_info={"header_row": h_row, "merged_regions": len(ws.merged_cells.ranges)},
        ))

    wb.close()
    return results
