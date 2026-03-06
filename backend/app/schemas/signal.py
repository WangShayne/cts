from datetime import datetime
from pydantic import BaseModel


class SignalBase(BaseModel):
    signal_name: str
    bus_type: str = "CAN"
    message_name: str | None = None
    message_id: str | None = None
    start_bit: int | None = None
    length: int | None = None
    byte_order: str | None = None
    value_type: str | None = None
    factor: float | None = None
    offset: float | None = None
    min_value: float | None = None
    max_value: float | None = None
    unit: str | None = None
    value_table: dict | None = None
    description: str | None = None


class SignalCreate(SignalBase):
    project_id: int


class SignalUpdate(BaseModel):
    signal_name: str | None = None
    bus_type: str | None = None
    message_name: str | None = None
    message_id: str | None = None
    start_bit: int | None = None
    length: int | None = None
    description: str | None = None
    value_table: dict | None = None


class SignalResponse(SignalBase):
    id: int
    project_id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SignalListResponse(BaseModel):
    items: list[SignalResponse]
    total: int
