import os
import uuid
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import get_settings
from app.database import get_db
from app.models.user import User
from app.models.document import Document, DocType, ParseStatus
from app.schemas.document import DocumentResponse, DocumentListResponse
from app.utils.auth import get_current_user

router = APIRouter()
settings = get_settings()

DOC_TYPE_MAP = {
    ".xlsx": DocType.EXCEL, ".xls": DocType.EXCEL,
    ".docx": DocType.WORD, ".doc": DocType.WORD,
    ".pdf": DocType.PDF,
}


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: int = Query(...),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    base = select(Document).where(Document.project_id == project_id)
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar()
    result = await db.execute(base.order_by(Document.created_at.desc()).offset(skip).limit(limit))
    items = [DocumentResponse.model_validate(d) for d in result.scalars().all()]
    return DocumentListResponse(items=items, total=total)


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(
    project_id: int,
    file: Annotated[UploadFile, File()],
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    version: str = "1.0",
):
    ext = os.path.splitext(file.filename)[1].lower()
    doc_type = DOC_TYPE_MAP.get(ext)
    if not doc_type:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式: {ext}")

    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件大小超出限制")

    project_dir = os.path.join(settings.UPLOAD_DIR, str(project_id))
    os.makedirs(project_dir, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(project_dir, stored_name)
    with open(file_path, "wb") as f:
        f.write(content)

    doc = Document(
        project_id=project_id,
        filename=stored_name,
        original_filename=file.filename,
        doc_type=doc_type,
        file_path=file_path,
        file_size=len(content),
        version=version,
        parse_status=ParseStatus.PENDING,
    )
    db.add(doc)
    await db.flush()
    await db.refresh(doc)
    return DocumentResponse.model_validate(doc)


@router.post("/{document_id}/parse")
async def trigger_parse(
    document_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    from app.tasks.parse_tasks import parse_document_task
    task = parse_document_task.delay(document_id)
    doc.parse_status = ParseStatus.PARSING
    await db.flush()
    return {"task_id": task.id, "message": "解析任务已提交"}


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    return DocumentResponse.model_validate(doc)


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)
    await db.delete(doc)
