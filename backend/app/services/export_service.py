import io
import logging
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.testcase import TestCase
from app.models.requirement import Requirement

logger = logging.getLogger(__name__)

HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_FONT = Font(name="微软雅黑", size=11, bold=True, color="FFFFFF")
CELL_FONT = Font(name="微软雅黑", size=10)
THIN_BORDER = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"), bottom=Side(style="thin"),
)


async def export_testcases_excel(project_id: int, db: AsyncSession) -> io.BytesIO:
    """Export all test cases of a project to Excel."""
    result = await db.execute(
        select(TestCase)
        .where(TestCase.project_id == project_id)
        .options(selectinload(TestCase.steps), selectinload(TestCase.requirements))
        .order_by(TestCase.sort_order, TestCase.id)
    )
    testcases = result.scalars().unique().all()

    wb = Workbook()
    ws = wb.active
    ws.title = "测试用例"

    headers = [
        "用例编号", "用例标题", "测试类型", "优先级", "ASIL等级",
        "前置条件", "关联需求", "步骤序号", "操作描述", "预期结果",
        "信号名", "信号值", "等待时间(ms)", "状态", "生成方式",
    ]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = THIN_BORDER

    row_idx = 2
    for tc in testcases:
        req_codes = ", ".join(r.req_code for r in tc.requirements)
        steps = sorted(tc.steps, key=lambda s: s.step_order) if tc.steps else []

        if not steps:
            _write_tc_row(ws, row_idx, tc, req_codes, None)
            row_idx += 1
        else:
            start_row = row_idx
            for step in steps:
                _write_tc_row(ws, row_idx, tc, req_codes, step)
                row_idx += 1
            if len(steps) > 1:
                for col in [1, 2, 3, 4, 5, 6, 7, 14, 15]:
                    ws.merge_cells(
                        start_row=start_row, start_column=col,
                        end_row=row_idx - 1, end_column=col,
                    )

    for col in range(1, len(headers) + 1):
        ws.column_dimensions[ws.cell(1, col).column_letter].width = 18

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


async def export_trace_matrix_excel(project_id: int, db: AsyncSession) -> io.BytesIO:
    """Export requirement-testcase traceability matrix."""
    req_result = await db.execute(
        select(Requirement)
        .where(Requirement.project_id == project_id)
        .options(selectinload(Requirement.testcases))
        .order_by(Requirement.sort_order)
    )
    requirements = req_result.scalars().unique().all()

    wb = Workbook()
    ws = wb.active
    ws.title = "追溯矩阵"

    headers = ["需求编号", "需求标题", "模块", "关联测试用例数", "测试用例编号列表", "覆盖状态"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = THIN_BORDER

    for row_idx, req in enumerate(requirements, 2):
        tc_codes = ", ".join(tc.tc_code for tc in req.testcases)
        coverage = "已覆盖" if req.testcases else "未覆盖"
        values = [req.req_code, req.title, req.module or "", len(req.testcases), tc_codes, coverage]
        for col, val in enumerate(values, 1):
            cell = ws.cell(row=row_idx, column=col, value=val)
            cell.font = CELL_FONT
            cell.border = THIN_BORDER
            if col == 6:
                cell.fill = PatternFill(
                    start_color="C6EFCE" if coverage == "已覆盖" else "FFC7CE",
                    end_color="C6EFCE" if coverage == "已覆盖" else "FFC7CE",
                    fill_type="solid",
                )

    for col in range(1, len(headers) + 1):
        ws.column_dimensions[ws.cell(1, col).column_letter].width = 20

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def _write_tc_row(ws, row_idx, tc, req_codes, step):
    values = [
        tc.tc_code, tc.title, tc.test_type.value, tc.priority or "",
        tc.asil_level or "", tc.precondition or "", req_codes,
    ]
    if step:
        values.extend([
            step.step_order, step.action, step.expected_result,
            step.signal_name or "", step.signal_value or "",
            step.wait_time_ms or "",
        ])
    else:
        values.extend(["", "", "", "", "", ""])
    values.extend([tc.status.value, tc.generated_by.value])

    for col, val in enumerate(values, 1):
        cell = ws.cell(row=row_idx, column=col, value=val)
        cell.font = CELL_FONT
        cell.border = THIN_BORDER
        cell.alignment = Alignment(vertical="center", wrap_text=True)
