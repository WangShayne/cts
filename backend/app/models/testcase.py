import enum
from datetime import datetime
from sqlalchemy import String, Text, Enum, DateTime, Integer, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector
from app.database import Base


class TestType(str, enum.Enum):
    FUNCTIONAL = "functional"
    ABNORMAL = "abnormal"
    BOUNDARY = "boundary"
    SIGNAL = "signal"
    PERFORMANCE = "performance"


class TestCaseStatus(str, enum.Enum):
    DRAFT = "draft"
    REVIEW = "review"
    APPROVED = "approved"
    REJECTED = "rejected"


class GeneratedBy(str, enum.Enum):
    AI = "ai"
    MANUAL = "manual"


class TestCase(Base):
    __tablename__ = "testcases"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    tc_code: Mapped[str] = mapped_column(String(100), index=True)
    title: Mapped[str] = mapped_column(String(500))
    precondition: Mapped[str | None] = mapped_column(Text, nullable=True)
    test_type: Mapped[TestType] = mapped_column(Enum(TestType), default=TestType.FUNCTIONAL)
    priority: Mapped[str | None] = mapped_column(String(20), nullable=True)
    asil_level: Mapped[str | None] = mapped_column(String(20), nullable=True)
    status: Mapped[TestCaseStatus] = mapped_column(Enum(TestCaseStatus), default=TestCaseStatus.DRAFT)
    generated_by: Mapped[GeneratedBy] = mapped_column(Enum(GeneratedBy), default=GeneratedBy.MANUAL)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    review_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    embedding = mapped_column(Vector(1024), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project", back_populates="testcases")
    created_by = relationship("User", foreign_keys=[created_by_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_id])
    steps = relationship("TestStep", back_populates="testcase", cascade="all, delete-orphan", order_by="TestStep.step_order")
    requirements = relationship("Requirement", secondary="requirement_testcase", back_populates="testcases")
