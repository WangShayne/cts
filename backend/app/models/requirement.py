import enum
from datetime import datetime
from sqlalchemy import String, Text, Enum, DateTime, Integer, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector
from app.database import Base


class RequirementStatus(str, enum.Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    CHANGED = "changed"
    DELETED = "deleted"


class ASILLevel(str, enum.Enum):
    QM = "QM"
    ASIL_A = "ASIL_A"
    ASIL_B = "ASIL_B"
    ASIL_C = "ASIL_C"
    ASIL_D = "ASIL_D"


class Requirement(Base):
    __tablename__ = "requirements"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id"), nullable=True)
    req_code: Mapped[str] = mapped_column(String(100), index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("requirements.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    module: Mapped[str | None] = mapped_column(String(200), nullable=True)
    priority: Mapped[str | None] = mapped_column(String(20), nullable=True)
    asil_level: Mapped[ASILLevel | None] = mapped_column(Enum(ASILLevel), nullable=True)
    status: Mapped[RequirementStatus] = mapped_column(Enum(RequirementStatus), default=RequirementStatus.DRAFT)
    version: Mapped[str] = mapped_column(String(50), default="1.0")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    embedding = mapped_column(Vector(1024), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project", back_populates="requirements")
    document = relationship("Document", back_populates="requirements")
    parent = relationship("Requirement", remote_side="Requirement.id", backref="children")
    testcases = relationship("TestCase", secondary="requirement_testcase", back_populates="requirements")
    signals = relationship("Signal", secondary="requirement_signal", back_populates="requirements")
