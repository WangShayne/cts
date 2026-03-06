import re
import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.requirement import Requirement
from app.models.signal import Signal
from app.models.associations import requirement_signal

logger = logging.getLogger(__name__)

SIGNAL_PATTERN = re.compile(
    r'\b([A-Z][A-Za-z0-9_]*(?:_[A-Za-z0-9]+)+)\b'
)


def extract_signal_references(text: str) -> list[str]:
    """Extract potential signal name references from text using pattern matching."""
    if not text:
        return []
    matches = SIGNAL_PATTERN.findall(text)
    return list(set(matches))


async def auto_link_signals(requirement: Requirement, db: AsyncSession) -> list[Signal]:
    """Automatically link signals to a requirement based on text references."""
    text = f"{requirement.title} {requirement.description or ''}"
    signal_refs = extract_signal_references(text)

    if not signal_refs:
        return []

    result = await db.execute(
        select(Signal)
        .where(Signal.project_id == requirement.project_id)
        .where(Signal.signal_name.in_(signal_refs))
    )
    matched_signals = list(result.scalars().all())

    for signal in matched_signals:
        existing = await db.execute(
            select(requirement_signal).where(
                requirement_signal.c.requirement_id == requirement.id,
                requirement_signal.c.signal_id == signal.id,
            )
        )
        if not existing.first():
            await db.execute(
                requirement_signal.insert().values(
                    requirement_id=requirement.id, signal_id=signal.id,
                )
            )

    await db.flush()
    return matched_signals


async def batch_link_signals(requirements: list[Requirement], db: AsyncSession) -> dict[int, list[str]]:
    """Batch link signals for multiple requirements."""
    result_map: dict[int, list[str]] = {}
    for req in requirements:
        linked = await auto_link_signals(req, db)
        result_map[req.id] = [s.signal_name for s in linked]
    return result_map
