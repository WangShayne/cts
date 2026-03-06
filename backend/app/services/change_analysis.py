import logging
from dataclasses import dataclass
from difflib import SequenceMatcher
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.requirement import Requirement, RequirementStatus
from app.models.testcase import TestCase

logger = logging.getLogger(__name__)


@dataclass
class ChangeItem:
    req_id: int
    req_code: str
    change_type: str  # added, modified, deleted
    old_title: str | None = None
    new_title: str | None = None
    old_description: str | None = None
    new_description: str | None = None
    similarity: float = 0.0
    affected_testcase_ids: list[int] | None = None


@dataclass
class ChangeAnalysisResult:
    added: list[ChangeItem]
    modified: list[ChangeItem]
    deleted: list[ChangeItem]
    affected_testcases: list[dict]
    summary: str


def _text_similarity(a: str | None, b: str | None) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


async def analyze_document_changes(
    old_document_id: int,
    new_document_id: int,
    db: AsyncSession,
) -> ChangeAnalysisResult:
    """Compare requirements between two document versions."""
    old_reqs_result = await db.execute(
        select(Requirement)
        .where(Requirement.document_id == old_document_id)
        .options(selectinload(Requirement.testcases))
    )
    old_reqs = {r.req_code: r for r in old_reqs_result.scalars().unique().all()}

    new_reqs_result = await db.execute(
        select(Requirement).where(Requirement.document_id == new_document_id)
    )
    new_reqs = {r.req_code: r for r in new_reqs_result.scalars().all()}

    added = []
    modified = []
    deleted = []
    affected_tc_ids = set()

    for code, new_req in new_reqs.items():
        if code not in old_reqs:
            added.append(ChangeItem(
                req_id=new_req.id, req_code=code,
                change_type="added", new_title=new_req.title,
            ))
        else:
            old_req = old_reqs[code]
            title_sim = _text_similarity(old_req.title, new_req.title)
            desc_sim = _text_similarity(old_req.description, new_req.description)
            avg_sim = (title_sim + desc_sim) / 2

            if avg_sim < 0.95:
                tc_ids = [tc.id for tc in old_req.testcases]
                affected_tc_ids.update(tc_ids)
                modified.append(ChangeItem(
                    req_id=new_req.id, req_code=code,
                    change_type="modified",
                    old_title=old_req.title, new_title=new_req.title,
                    old_description=old_req.description, new_description=new_req.description,
                    similarity=round(avg_sim, 3),
                    affected_testcase_ids=tc_ids,
                ))
                old_req.status = RequirementStatus.CHANGED
                await db.flush()

    for code, old_req in old_reqs.items():
        if code not in new_reqs:
            tc_ids = [tc.id for tc in old_req.testcases]
            affected_tc_ids.update(tc_ids)
            deleted.append(ChangeItem(
                req_id=old_req.id, req_code=code,
                change_type="deleted", old_title=old_req.title,
                affected_testcase_ids=tc_ids,
            ))
            old_req.status = RequirementStatus.DELETED
            await db.flush()

    affected_testcases = []
    if affected_tc_ids:
        tc_result = await db.execute(
            select(TestCase).where(TestCase.id.in_(affected_tc_ids))
        )
        for tc in tc_result.scalars().all():
            affected_testcases.append({
                "id": tc.id, "tc_code": tc.tc_code,
                "title": tc.title, "status": tc.status.value,
            })

    summary = (
        f"变更分析完成: 新增 {len(added)} 条, 修改 {len(modified)} 条, "
        f"删除 {len(deleted)} 条需求; 受影响测试用例 {len(affected_testcases)} 条"
    )

    return ChangeAnalysisResult(
        added=added, modified=modified, deleted=deleted,
        affected_testcases=affected_testcases, summary=summary,
    )
