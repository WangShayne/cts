import logging
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.document import Document, DocType
from app.models.requirement import Requirement
from app.services.parse.excel_parser import parse_excel
from app.services.parse.word_parser import parse_word
from app.services.parse.template_matcher import auto_map_columns, find_matching_template, save_template
from app.services.parse.llm_parser import llm_map_columns, llm_extract_requirements

logger = logging.getLogger(__name__)

CONFIDENCE_THRESHOLD = 0.8


async def parse_document(document: Document, db: AsyncSession) -> list[Requirement]:
    """Orchestrate the full parsing pipeline for a document."""
    if document.doc_type == DocType.EXCEL:
        return await _parse_excel_document(document, db)
    elif document.doc_type == DocType.WORD:
        return await _parse_word_document(document, db)
    else:
        raise ValueError(f"Unsupported document type: {document.doc_type}")


async def _parse_excel_document(document: Document, db: AsyncSession) -> list[Requirement]:
    sheets = parse_excel(document.file_path)
    all_requirements = []

    for sheet in sheets:
        if not sheet.rows:
            continue

        template = await find_matching_template(sheet.headers, len(sheet.headers), db)

        if template:
            column_mapping = template.column_mapping
            logger.info(f"Template matched: {template.name}")
        else:
            column_mapping = auto_map_columns(sheet.headers)

            if "title" not in column_mapping and "description" not in column_mapping:
                sample_rows = [row.data for row in sheet.rows[:3]]
                llm_result = await llm_map_columns(sheet.headers, sample_rows)
                if llm_result.get("confidence", 0) >= CONFIDENCE_THRESHOLD:
                    column_mapping = llm_result["mapping"]
                    logger.info(f"LLM column mapping (confidence={llm_result['confidence']}): {column_mapping}")
                else:
                    logger.warning(f"Low confidence mapping ({llm_result.get('confidence')}), using auto-map fallback")

            await save_template(
                name=f"{document.original_filename}_{sheet.sheet_name}",
                headers=sheet.headers,
                col_count=len(sheet.headers),
                column_mapping=column_mapping,
                doc_type="excel",
                db=db,
                header_row=sheet.merge_info.get("header_row", 0),
                sheet_name=sheet.sheet_name,
            )

        row_to_req_id: dict[int, int] = {}
        sort_order = 0

        for row in sheet.rows:
            req_data = _map_row_to_requirement(row.data, column_mapping, sort_order)
            req = Requirement(
                project_id=document.project_id,
                document_id=document.id,
                **req_data,
            )

            if row.parent_row_index and row.parent_row_index in row_to_req_id:
                req.parent_id = row_to_req_id[row.parent_row_index]

            db.add(req)
            await db.flush()
            row_to_req_id[row.row_index] = req.id
            all_requirements.append(req)
            sort_order += 1

    return all_requirements


async def _parse_word_document(document: Document, db: AsyncSession) -> list[Requirement]:
    parsed = parse_word(document.file_path)
    all_requirements = []
    sort_order = 0

    for table in parsed.tables:
        if not table.rows:
            continue

        column_mapping = auto_map_columns(table.headers)
        if "title" not in column_mapping and "description" not in column_mapping:
            sample_rows = [row.data for row in table.rows[:3]]
            llm_result = await llm_map_columns(table.headers, sample_rows)
            if llm_result.get("confidence", 0) >= CONFIDENCE_THRESHOLD:
                column_mapping = llm_result["mapping"]

        for row in table.rows:
            req_data = _map_row_to_requirement(row.data, column_mapping, sort_order)
            req = Requirement(
                project_id=document.project_id,
                document_id=document.id,
                **req_data,
            )
            db.add(req)
            await db.flush()
            all_requirements.append(req)
            sort_order += 1

    if parsed.paragraphs and not all_requirements:
        content = "\n".join(
            f"{'#' * p.level} {p.text}" if p.is_heading else p.text
            for p in parsed.paragraphs
        )
        extracted = await llm_extract_requirements(content)
        for item in extracted:
            req = Requirement(
                project_id=document.project_id,
                document_id=document.id,
                req_code=item.get("req_code", f"REQ-{sort_order + 1:03d}"),
                title=item.get("title", ""),
                description=item.get("description", ""),
                module=item.get("module"),
                priority=item.get("priority"),
                sort_order=sort_order,
            )
            db.add(req)
            await db.flush()
            all_requirements.append(req)
            sort_order += 1

    return all_requirements


def _map_row_to_requirement(row_data: dict, column_mapping: dict, sort_order: int) -> dict:
    def get_mapped(field: str) -> str:
        col_name = column_mapping.get(field)
        if col_name and col_name in row_data:
            return row_data[col_name]
        return ""

    req_code = get_mapped("req_code")
    if not req_code:
        req_code = f"REQ-{sort_order + 1:03d}"

    title = get_mapped("title")
    if not title:
        title = get_mapped("description")[:200] if get_mapped("description") else f"需求-{sort_order + 1}"

    return {
        "req_code": req_code,
        "title": title,
        "description": get_mapped("description") or None,
        "module": get_mapped("module") or None,
        "priority": get_mapped("priority") or None,
        "sort_order": sort_order,
    }
