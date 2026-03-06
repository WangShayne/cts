from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.project import Project, ProjectStatus
from app.models.requirement import Requirement
from app.models.testcase import TestCase
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse, ProjectListResponse
from app.utils.auth import get_current_user

router = APIRouter()


@router.get("", response_model=ProjectListResponse)
async def list_projects(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: str | None = None,
):
    query = select(Project)
    if status:
        query = query.where(Project.status == ProjectStatus(status))
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()
    result = await db.execute(query.order_by(Project.updated_at.desc()).offset(skip).limit(limit))
    projects = result.scalars().all()

    items = []
    for p in projects:
        req_count = (await db.execute(select(func.count()).where(Requirement.project_id == p.id))).scalar()
        tc_count = (await db.execute(select(func.count()).where(TestCase.project_id == p.id))).scalar()
        resp = ProjectResponse.model_validate(p)
        resp.requirement_count = req_count
        resp.testcase_count = tc_count
        items.append(resp)
    return ProjectListResponse(items=items, total=total)


@router.post("", response_model=ProjectResponse, status_code=201)
async def create_project(
    project_in: ProjectCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    project = Project(**project_in.model_dump(), owner_id=current_user.id)
    db.add(project)
    await db.flush()
    await db.refresh(project)
    resp = ProjectResponse.model_validate(project)
    resp.requirement_count = 0
    resp.testcase_count = 0
    return resp


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    req_count = (await db.execute(select(func.count()).where(Requirement.project_id == project.id))).scalar()
    tc_count = (await db.execute(select(func.count()).where(TestCase.project_id == project.id))).scalar()
    resp = ProjectResponse.model_validate(project)
    resp.requirement_count = req_count
    resp.testcase_count = tc_count
    return resp


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project_in: ProjectUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    for field, value in project_in.model_dump(exclude_unset=True).items():
        if field == "status" and value:
            value = ProjectStatus(value)
        setattr(project, field, value)
    await db.flush()
    await db.refresh(project)
    return ProjectResponse.model_validate(project)


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    await db.delete(project)


@router.get("/{project_id}/export/testcases")
async def export_testcases(
    project_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    from app.services.export_service import export_testcases_excel
    output = await export_testcases_excel(project_id, db)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=testcases_{project_id}.xlsx"},
    )


@router.get("/{project_id}/export/trace-matrix")
async def export_trace_matrix(
    project_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    from app.services.export_service import export_trace_matrix_excel
    output = await export_trace_matrix_excel(project_id, db)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=trace_matrix_{project_id}.xlsx"},
    )


@router.get("/{project_id}/coverage")
async def get_coverage(
    project_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    from app.services.ai.coverage_analyzer import analyze_coverage
    report = await analyze_coverage(project_id, db)
    return {
        "total_requirements": report.total_requirements,
        "covered_requirements": report.covered_requirements,
        "coverage_percentage": report.coverage_percentage,
        "uncovered_requirements": report.uncovered_requirements,
        "type_coverage": report.type_coverage,
        "recommendations": report.recommendations,
    }


@router.post("/{project_id}/change-analysis")
async def analyze_changes(
    project_id: int,
    old_document_id: int = Query(...),
    new_document_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.services.change_analysis import analyze_document_changes
    result = await analyze_document_changes(old_document_id, new_document_id, db)
    return {
        "summary": result.summary,
        "added": [{"req_code": c.req_code, "new_title": c.new_title} for c in result.added],
        "modified": [{"req_code": c.req_code, "old_title": c.old_title, "new_title": c.new_title, "similarity": c.similarity, "affected_testcases": c.affected_testcase_ids} for c in result.modified],
        "deleted": [{"req_code": c.req_code, "old_title": c.old_title, "affected_testcases": c.affected_testcase_ids} for c in result.deleted],
        "affected_testcases": result.affected_testcases,
    }
