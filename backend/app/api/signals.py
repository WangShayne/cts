from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.signal import Signal, BusType
from app.schemas.signal import SignalCreate, SignalUpdate, SignalResponse, SignalListResponse
from app.utils.auth import get_current_user

router = APIRouter()


@router.get("", response_model=SignalListResponse)
async def list_signals(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: int = Query(...),
    bus_type: str | None = None,
    search: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    query = select(Signal).where(Signal.project_id == project_id)
    if bus_type:
        query = query.where(Signal.bus_type == BusType(bus_type))
    if search:
        query = query.where(Signal.signal_name.ilike(f"%{search}%") | Signal.description.ilike(f"%{search}%"))
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar()
    result = await db.execute(query.order_by(Signal.signal_name).offset(skip).limit(limit))
    items = [SignalResponse.model_validate(s) for s in result.scalars().all()]
    return SignalListResponse(items=items, total=total)


@router.post("", response_model=SignalResponse, status_code=201)
async def create_signal(
    signal_in: SignalCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    sig = Signal(**signal_in.model_dump())
    sig.bus_type = BusType(signal_in.bus_type)
    db.add(sig)
    await db.flush()
    await db.refresh(sig)
    return SignalResponse.model_validate(sig)


@router.post("/batch", response_model=list[SignalResponse], status_code=201)
async def batch_create_signals(
    signals_in: list[SignalCreate],
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    results = []
    for signal_in in signals_in:
        sig = Signal(**signal_in.model_dump())
        sig.bus_type = BusType(signal_in.bus_type)
        db.add(sig)
        await db.flush()
        await db.refresh(sig)
        results.append(SignalResponse.model_validate(sig))
    return results


@router.get("/{signal_id}", response_model=SignalResponse)
async def get_signal(
    signal_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Signal).where(Signal.id == signal_id))
    sig = result.scalar_one_or_none()
    if not sig:
        raise HTTPException(status_code=404, detail="信号不存在")
    return SignalResponse.model_validate(sig)


@router.put("/{signal_id}", response_model=SignalResponse)
async def update_signal(
    signal_id: int,
    signal_in: SignalUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Signal).where(Signal.id == signal_id))
    sig = result.scalar_one_or_none()
    if not sig:
        raise HTTPException(status_code=404, detail="信号不存在")
    for field, value in signal_in.model_dump(exclude_unset=True).items():
        if field == "bus_type" and value:
            value = BusType(value)
        setattr(sig, field, value)
    await db.flush()
    await db.refresh(sig)
    return SignalResponse.model_validate(sig)


@router.delete("/{signal_id}", status_code=204)
async def delete_signal(
    signal_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Signal).where(Signal.id == signal_id))
    sig = result.scalar_one_or_none()
    if not sig:
        raise HTTPException(status_code=404, detail="信号不存在")
    await db.delete(sig)
