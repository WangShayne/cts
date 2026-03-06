from datetime import datetime
from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: int
    project_id: int
    filename: str
    original_filename: str
    doc_type: str
    file_size: int
    version: str
    parse_status: str
    parse_error: str | None = None
    template_id: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int


class ParseResultResponse(BaseModel):
    document_id: int
    status: str
    requirements_count: int = 0
    signals_count: int = 0
    message: str = ""
