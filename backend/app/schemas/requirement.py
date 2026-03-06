from datetime import datetime
from pydantic import BaseModel


class RequirementBase(BaseModel):
    req_code: str
    title: str
    description: str | None = None
    module: str | None = None
    priority: str | None = None
    asil_level: str | None = None
    parent_id: int | None = None


class RequirementCreate(RequirementBase):
    project_id: int
    document_id: int | None = None


class RequirementUpdate(BaseModel):
    req_code: str | None = None
    title: str | None = None
    description: str | None = None
    module: str | None = None
    priority: str | None = None
    asil_level: str | None = None
    status: str | None = None
    parent_id: int | None = None


class RequirementResponse(RequirementBase):
    id: int
    project_id: int
    document_id: int | None = None
    status: str
    version: str
    sort_order: int
    created_at: datetime
    updated_at: datetime
    children: list["RequirementResponse"] = []

    model_config = {"from_attributes": True}


class RequirementTreeResponse(BaseModel):
    items: list[RequirementResponse]
    total: int


class RequirementListResponse(BaseModel):
    items: list[RequirementResponse]
    total: int
