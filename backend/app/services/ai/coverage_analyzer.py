import logging
from dataclasses import dataclass
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.requirement import Requirement
from app.models.testcase import TestCase, TestType
from app.models.associations import requirement_testcase

logger = logging.getLogger(__name__)


@dataclass
class CoverageReport:
    total_requirements: int
    covered_requirements: int
    uncovered_requirements: list[dict]
    coverage_percentage: float
    type_coverage: dict[str, int]
    recommendations: list[str]


async def analyze_coverage(project_id: int, db: AsyncSession) -> CoverageReport:
    """Analyze test coverage for a project."""
    req_result = await db.execute(
        select(Requirement)
        .where(Requirement.project_id == project_id)
        .options(selectinload(Requirement.testcases))
    )
    all_reqs = req_result.scalars().unique().all()

    covered_reqs = []
    uncovered_reqs = []
    for req in all_reqs:
        if req.testcases:
            covered_reqs.append(req)
        else:
            uncovered_reqs.append({"id": req.id, "req_code": req.req_code, "title": req.title})

    tc_result = await db.execute(
        select(TestCase.test_type, func.count())
        .where(TestCase.project_id == project_id)
        .group_by(TestCase.test_type)
    )
    type_coverage = {row[0].value: row[1] for row in tc_result.all()}

    total = len(all_reqs)
    covered = len(covered_reqs)
    percentage = (covered / total * 100) if total > 0 else 0

    recommendations = []
    if percentage < 100:
        recommendations.append(f"还有 {total - covered} 条需求未覆盖测试用例")
    if "abnormal" not in type_coverage:
        recommendations.append("缺少异常流测试用例，建议补充")
    if "boundary" not in type_coverage:
        recommendations.append("缺少边界值测试用例，建议补充")
    if "signal" not in type_coverage:
        recommendations.append("缺少信号级测试用例，建议补充CAN/LIN信号相关测试")

    return CoverageReport(
        total_requirements=total,
        covered_requirements=covered,
        uncovered_requirements=uncovered_reqs,
        coverage_percentage=round(percentage, 2),
        type_coverage=type_coverage,
        recommendations=recommendations,
    )
