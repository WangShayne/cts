from sqlalchemy import Table, Column, Integer, ForeignKey
from app.database import Base

requirement_testcase = Table(
    "requirement_testcase",
    Base.metadata,
    Column("requirement_id", Integer, ForeignKey("requirements.id", ondelete="CASCADE"), primary_key=True),
    Column("testcase_id", Integer, ForeignKey("testcases.id", ondelete="CASCADE"), primary_key=True),
)

requirement_signal = Table(
    "requirement_signal",
    Base.metadata,
    Column("requirement_id", Integer, ForeignKey("requirements.id", ondelete="CASCADE"), primary_key=True),
    Column("signal_id", Integer, ForeignKey("signals.id", ondelete="CASCADE"), primary_key=True),
)
