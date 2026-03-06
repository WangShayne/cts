from datetime import datetime
from pydantic import BaseModel


class TestStepBase(BaseModel):
    step_order: int
    action: str
    expected_result: str
    signal_name: str | None = None
    signal_value: str | None = None
    wait_time_ms: int | None = None


class TestStepCreate(TestStepBase):
    pass


class TestStepResponse(TestStepBase):
    id: int
    testcase_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class TestCaseBase(BaseModel):
    tc_code: str
    title: str
    precondition: str | None = None
    test_type: str = "functional"
    priority: str | None = None
    asil_level: str | None = None


class TestCaseCreate(TestCaseBase):
    project_id: int
    requirement_ids: list[int] = []
    steps: list[TestStepCreate] = []


class TestCaseUpdate(BaseModel):
    tc_code: str | None = None
    title: str | None = None
    precondition: str | None = None
    test_type: str | None = None
    priority: str | None = None
    asil_level: str | None = None
    status: str | None = None
    review_comment: str | None = None


class TestCaseResponse(TestCaseBase):
    id: int
    project_id: int
    status: str
    generated_by: str
    created_by_id: int | None = None
    reviewed_by_id: int | None = None
    review_comment: str | None = None
    sort_order: int
    created_at: datetime
    updated_at: datetime
    steps: list[TestStepResponse] = []
    requirement_ids: list[int] = []

    model_config = {"from_attributes": True}


class TestCaseListResponse(BaseModel):
    items: list[TestCaseResponse]
    total: int


class GenerateTestCaseRequest(BaseModel):
    requirement_ids: list[int]
    test_types: list[str] = ["functional", "abnormal", "boundary", "signal"]
    include_signal_steps: bool = True
    max_cases_per_requirement: int = 5


class GenerateTestCaseResponse(BaseModel):
    task_id: str
    message: str
