import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.testcase import TestCase, TestCaseStatus
from app.models.user import User

logger = logging.getLogger(__name__)


async def submit_for_review(testcase_ids: list[int], db: AsyncSession) -> list[TestCase]:
    """Submit test cases for review (Draft -> Review)."""
    result = await db.execute(
        select(TestCase).where(
            TestCase.id.in_(testcase_ids),
            TestCase.status == TestCaseStatus.DRAFT,
        )
    )
    testcases = list(result.scalars().all())
    for tc in testcases:
        tc.status = TestCaseStatus.REVIEW
    await db.flush()
    return testcases


async def approve_testcase(testcase_id: int, reviewer: User, comment: str | None, db: AsyncSession) -> TestCase:
    result = await db.execute(select(TestCase).where(TestCase.id == testcase_id))
    tc = result.scalar_one_or_none()
    if not tc:
        raise ValueError("测试用例不存在")
    if tc.status != TestCaseStatus.REVIEW:
        raise ValueError("只能审批处于评审状态的用例")
    tc.status = TestCaseStatus.APPROVED
    tc.reviewed_by_id = reviewer.id
    tc.review_comment = comment
    await db.flush()
    return tc


async def reject_testcase(testcase_id: int, reviewer: User, comment: str, db: AsyncSession) -> TestCase:
    result = await db.execute(select(TestCase).where(TestCase.id == testcase_id))
    tc = result.scalar_one_or_none()
    if not tc:
        raise ValueError("测试用例不存在")
    if tc.status != TestCaseStatus.REVIEW:
        raise ValueError("只能驳回处于评审状态的用例")
    tc.status = TestCaseStatus.REJECTED
    tc.reviewed_by_id = reviewer.id
    tc.review_comment = comment
    await db.flush()
    return tc


async def get_review_queue(project_id: int, db: AsyncSession) -> list[TestCase]:
    result = await db.execute(
        select(TestCase)
        .where(TestCase.project_id == project_id, TestCase.status == TestCaseStatus.REVIEW)
        .options(selectinload(TestCase.steps), selectinload(TestCase.requirements))
        .order_by(TestCase.created_at)
    )
    return list(result.scalars().unique().all())
