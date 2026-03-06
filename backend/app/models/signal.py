import enum
from datetime import datetime
from sqlalchemy import String, Text, Enum, DateTime, Integer, Float, ForeignKey, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class BusType(str, enum.Enum):
    CAN = "CAN"
    LIN = "LIN"
    CANFD = "CANFD"
    ETHERNET = "Ethernet"


class Signal(Base):
    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    signal_name: Mapped[str] = mapped_column(String(200), index=True)
    bus_type: Mapped[BusType] = mapped_column(Enum(BusType), default=BusType.CAN)
    message_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    message_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    start_bit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    length: Mapped[int | None] = mapped_column(Integer, nullable=True)
    byte_order: Mapped[str | None] = mapped_column(String(20), nullable=True)
    value_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    factor: Mapped[float | None] = mapped_column(Float, nullable=True)
    offset: Mapped[float | None] = mapped_column(Float, nullable=True)
    min_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    value_table: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project", back_populates="signals")
    requirements = relationship("Requirement", secondary="requirement_signal", back_populates="signals")
