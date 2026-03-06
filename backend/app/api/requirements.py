from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.user import User
from app.models.requirement import Requirement, RequirementStatus
from app.schemas.requirement import (
    RequirementCreate, RequirementUpdate, RequirementResponse,
    RequirementListResponse, RequirementTreeResponse,
)
from app.utils.auth import get_current_user

router = APIRouter()


@router.get("", response_model=RequirementListResponse)
async def list_requirements(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: int = Query(...),
    module: str | None = None,
    status: str | None = None,
    search: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    query = select(Requirement).where(Requirement.project_id == project_id)
    if module:
        query = query.where(Requirement.module == module)
    if status:
        query = query.where(Requirement.status == RequirementStatus(status))
    if search:
        query = query.where(Requirement.title.ilike(f"%{search}%") | Requirement.description.ilike(f"%{search}%"))
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar()
    result = await db.execute(query.order_by(Requirement.sort_order, Requirement.id).offset(skip).limit(limit))
    items = [RequirementResponse.model_validate(r) for r in result.scalars().all()]
    return RequirementListResponse(items=items, total=total)


@router.get("/tree", response_model=RequirementTreeResponse)
async def get_requirement_tree(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: int = Query(...),
):
    result = await db.execute(
        select(Requirement)
        .where(Requirement.project_id == project_id)
        .order_by(Requirement.sort_order, Requirement.id)
    )
    all_reqs = result.scalars().all()

    req_map = {}
    roots = []
    for r in all_reqs:
        resp = RequirementResponse.model_validate(r)
        resp.children = []
        req_map[r.id] = resp
    for r in all_reqs:
        resp = req_map[r.id]
        if r.parent_id and r.parent_id in req_map:
            req_map[r.parent_id].children.append(resp)
        else:
            roots.append(resp)
    return RequirementTreeResponse(items=roots, total=len(all_reqs))


@router.post("", response_model=RequirementResponse, status_code=201)
async def create_requirement(
    req_in: RequirementCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    req = Requirement(**req_in.model_dump())
    db.add(req)
    await db.flush()
    await db.refresh(req)
    return RequirementResponse.model_validate(req)


@router.get("/{requirement_id}", response_model=RequirementResponse)
async def get_requirement(
    requirement_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Requirement).where(Requirement.id == requirement_id))
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="需求不存在")
    return RequirementResponse.model_validate(req)


@router.put("/{requirement_id}", response_model=RequirementResponse)
async def update_requirement(
    requirement_id: int,
    req_in: RequirementUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Requirement).where(Requirement.id == requirement_id))
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="需求不存在")
    for field, value in req_in.model_dump(exclude_unset=True).items():
        if field == "status" and value:
            value = RequirementStatus(value)
        setattr(req, field, value)
    await db.flush()
    await db.refresh(req)
    return RequirementResponse.model_validate(req)


@router.delete("/{requirement_id}", status_code=204)
async def delete_requirement(
    requirement_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Requirement).where(Requirement.id == requirement_id))
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="需求不存在")
    await db.delete(req)
