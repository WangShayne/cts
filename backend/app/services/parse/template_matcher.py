import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.parse_template import ParseTemplate
from app.services.parse.excel_parser import generate_fingerprint

logger = logging.getLogger(__name__)

KNOWN_COLUMN_SEMANTICS = {
    "req_code": ["需求编号", "需求id", "req id", "requirement id", "编号", "id", "序号"],
    "title": ["需求名称", "需求标题", "功能名称", "title", "name", "标题", "功能描述"],
    "description": ["需求描述", "详细描述", "description", "详情", "内容", "功能说明", "说明"],
    "module": ["模块", "module", "功能模块", "子系统", "subsystem", "分类"],
    "priority": ["优先级", "priority", "重要性", "等级"],
    "asil_level": ["asil", "安全等级", "asil等级", "safety level"],
    "signal_name": ["信号名", "信号名称", "signal", "signal name", "can信号", "lin信号"],
    "precondition": ["前置条件", "precondition", "前提条件", "测试前提"],
    "expected_result": ["预期结果", "expected result", "期望结果", "预期"],
}


def auto_map_columns(headers: list[str]) -> dict[str, str]:
    """Try to auto-map columns by matching header text against known semantics."""
    mapping = {}
    headers_lower = [h.lower().strip() for h in headers]

    for semantic_key, keywords in KNOWN_COLUMN_SEMANTICS.items():
        for idx, header in enumerate(headers_lower):
            for keyword in keywords:
                if keyword in header or header in keyword:
                    mapping[semantic_key] = headers[idx]
                    break
            if semantic_key in mapping:
                break
    return mapping


async def find_matching_template(headers: list[str], col_count: int, db: AsyncSession) -> ParseTemplate | None:
    fingerprint = generate_fingerprint(headers, col_count)
    result = await db.execute(select(ParseTemplate).where(ParseTemplate.fingerprint == fingerprint))
    template = result.scalar_one_or_none()
    if template:
        template.usage_count += 1
        await db.flush()
    return template


async def save_template(
    name: str,
    headers: list[str],
    col_count: int,
    column_mapping: dict,
    doc_type: str,
    db: AsyncSession,
    header_row: int = 0,
    sheet_name: str | None = None,
) -> ParseTemplate:
    fingerprint = generate_fingerprint(headers, col_count)
    existing = await db.execute(select(ParseTemplate).where(ParseTemplate.fingerprint == fingerprint))
    template = existing.scalar_one_or_none()
    if template:
        template.column_mapping = column_mapping
        template.usage_count += 1
    else:
        template = ParseTemplate(
            name=name,
            fingerprint=fingerprint,
            doc_type=doc_type,
            column_mapping=column_mapping,
            header_row=header_row,
            sheet_name=sheet_name,
            usage_count=1,
        )
        db.add(template)
    await db.flush()
    await db.refresh(template)
    return template
