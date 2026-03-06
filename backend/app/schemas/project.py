from datetime import datetime
from pydantic import BaseModel


class ProjectBase(BaseModel):
    name: str
    vehicle_model: str | None = None
    description: str | None = None


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: str | None = None
    vehicle_model: str | None = None
    description: str | None = None
    status: str | None = None


class ProjectResponse(ProjectBase):
    id: int
    status: str
    owner_id: int
    created_at: datetime
    updated_at: datetime
    requirement_count: int = 0
    testcase_count: int = 0

    model_config = {"from_attributes": True}


class ProjectListResponse(BaseModel):
    items: list[ProjectResponse]
    total: int
