from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.user import User
from app.models.testcase import TestCase, TestCaseStatus, TestType, GeneratedBy
from app.models.teststep import TestStep
from app.models.requirement import Requirement
from app.schemas.testcase import (
    TestCaseCreate, TestCaseUpdate, TestCaseResponse, TestCaseListResponse,
    TestStepCreate, GenerateTestCaseRequest, GenerateTestCaseResponse,
)
from app.utils.auth import get_current_user

router = APIRouter()


@router.get("", response_model=TestCaseListResponse)
async def list_testcases(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: int = Query(...),
    test_type: str | None = None,
    status: str | None = None,
    search: str | None = None,
    requirement_id: int | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    query = select(TestCase).where(TestCase.project_id == project_id).options(selectinload(TestCase.steps), selectinload(TestCase.requirements))
    if test_type:
        query = query.where(TestCase.test_type == TestType(test_type))
    if status:
        query = query.where(TestCase.status == TestCaseStatus(status))
    if search:
        query = query.where(TestCase.title.ilike(f"%{search}%"))
    if requirement_id:
        query = query.where(TestCase.requirements.any(Requirement.id == requirement_id))
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar()
    result = await db.execute(query.order_by(TestCase.sort_order, TestCase.id).offset(skip).limit(limit))
    items = []
    for tc in result.scalars().unique().all():
        resp = TestCaseResponse.model_validate(tc)
        resp.requirement_ids = [r.id for r in tc.requirements]
        items.append(resp)
    return TestCaseListResponse(items=items, total=total)


@router.post("", response_model=TestCaseResponse, status_code=201)
async def create_testcase(
    tc_in: TestCaseCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    tc = TestCase(
        project_id=tc_in.project_id,
        tc_code=tc_in.tc_code,
        title=tc_in.title,
        precondition=tc_in.precondition,
        test_type=TestType(tc_in.test_type),
        priority=tc_in.priority,
        asil_level=tc_in.asil_level,
        created_by_id=current_user.id,
        generated_by=GeneratedBy.MANUAL,
    )
    if tc_in.requirement_ids:
        result = await db.execute(select(Requirement).where(Requirement.id.in_(tc_in.requirement_ids)))
        tc.requirements = list(result.scalars().all())
    db.add(tc)
    await db.flush()

    for step_in in tc_in.steps:
        step = TestStep(testcase_id=tc.id, **step_in.model_dump())
        db.add(step)
    await db.flush()
    await db.refresh(tc)

    result = await db.execute(
        select(TestCase).where(TestCase.id == tc.id).options(selectinload(TestCase.steps), selectinload(TestCase.requirements))
    )
    tc = result.scalar_one()
    resp = TestCaseResponse.model_validate(tc)
    resp.requirement_ids = [r.id for r in tc.requirements]
    return resp


@router.get("/{testcase_id}", response_model=TestCaseResponse)
async def get_testcase(
    testcase_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(
        select(TestCase).where(TestCase.id == testcase_id).options(selectinload(TestCase.steps), selectinload(TestCase.requirements))
    )
    tc = result.scalar_one_or_none()
    if not tc:
        raise HTTPException(status_code=404, detail="测试用例不存在")
    resp = TestCaseResponse.model_validate(tc)
    resp.requirement_ids = [r.id for r in tc.requirements]
    return resp


@router.put("/{testcase_id}", response_model=TestCaseResponse)
async def update_testcase(
    testcase_id: int,
    tc_in: TestCaseUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(
        select(TestCase).where(TestCase.id == testcase_id).options(selectinload(TestCase.steps), selectinload(TestCase.requirements))
    )
    tc = result.scalar_one_or_none()
    if not tc:
        raise HTTPException(status_code=404, detail="测试用例不存在")
    for field, value in tc_in.model_dump(exclude_unset=True).items():
        if field == "status" and value:
            value = TestCaseStatus(value)
        elif field == "test_type" and value:
            value = TestType(value)
        setattr(tc, field, value)
    if tc_in.status == "review":
        tc.reviewed_by_id = None
    elif tc_in.status in ("approved", "rejected"):
        tc.reviewed_by_id = current_user.id
    await db.flush()
    await db.refresh(tc)
    resp = TestCaseResponse.model_validate(tc)
    resp.requirement_ids = [r.id for r in tc.requirements]
    return resp


@router.delete("/{testcase_id}", status_code=204)
async def delete_testcase(
    testcase_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(TestCase).where(TestCase.id == testcase_id))
    tc = result.scalar_one_or_none()
    if not tc:
        raise HTTPException(status_code=404, detail="测试用例不存在")
    await db.delete(tc)


@router.post("/generate", response_model=GenerateTestCaseResponse)
async def generate_testcases(
    request: GenerateTestCaseRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    from app.tasks.ai_tasks import generate_testcases_task
    task = generate_testcases_task.delay(
        requirement_ids=request.requirement_ids,
        test_types=request.test_types,
        include_signal_steps=request.include_signal_steps,
        max_cases_per_requirement=request.max_cases_per_requirement,
        user_id=current_user.id,
    )
    return GenerateTestCaseResponse(task_id=task.id, message="测试用例生成任务已提交")


@router.get("/{testcase_id}/trace")
async def get_testcase_trace(
    testcase_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(
        select(TestCase).where(TestCase.id == testcase_id).options(selectinload(TestCase.requirements))
    )
    tc = result.scalar_one_or_none()
    if not tc:
        raise HTTPException(status_code=404, detail="测试用例不存在")
    return {
        "testcase_id": tc.id,
        "tc_code": tc.tc_code,
        "requirements": [{"id": r.id, "req_code": r.req_code, "title": r.title} for r in tc.requirements],
    }
