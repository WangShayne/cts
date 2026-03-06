import logging
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.requirement import Requirement
from app.models.testcase import TestCase
from app.models.signal import Signal
from app.services.ai.embedding_service import generate_embedding

logger = logging.getLogger(__name__)


async def retrieve_similar_requirements(
    query_text: str,
    project_id: int,
    db: AsyncSession,
    top_k: int = 5,
    threshold: float = 0.6,
) -> list[Requirement]:
    """Retrieve requirements similar to query using vector similarity."""
    query_embedding = generate_embedding(query_text)

    stmt = (
        select(Requirement)
        .where(Requirement.project_id == project_id)
        .where(Requirement.embedding.isnot(None))
        .order_by(Requirement.embedding.cosine_distance(query_embedding))
        .limit(top_k)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def retrieve_similar_testcases(
    requirement: Requirement,
    db: AsyncSession,
    top_k: int = 3,
) -> list[TestCase]:
    """Retrieve historical test cases similar to a given requirement (for few-shot)."""
    req_text = f"{requirement.title} {requirement.description or ''}"
    query_embedding = generate_embedding(req_text)

    stmt = (
        select(TestCase)
        .where(TestCase.embedding.isnot(None))
        .options(selectinload(TestCase.steps))
        .order_by(TestCase.embedding.cosine_distance(query_embedding))
        .limit(top_k)
    )
    result = await db.execute(stmt)
    return list(result.scalars().unique().all())


async def retrieve_related_signals(
    requirement: Requirement,
    db: AsyncSession,
) -> list[Signal]:
    """Retrieve signals linked to a requirement or matching signal names in text."""
    result = await db.execute(
        select(Signal)
        .where(Signal.project_id == requirement.project_id)
    )
    all_signals = result.scalars().all()

    related = []
    text_to_search = f"{requirement.title} {requirement.description or ''}".lower()
    for sig in all_signals:
        if sig in requirement.signals:
            related.append(sig)
        elif sig.signal_name.lower() in text_to_search:
            related.append(sig)
    return related


async def update_requirement_embedding(requirement: Requirement, db: AsyncSession):
    """Generate and store embedding for a requirement."""
    text = f"{requirement.req_code} {requirement.title}"
    if requirement.description:
        text += f" {requirement.description}"
    if requirement.module:
        text += f" 模块:{requirement.module}"
    requirement.embedding = generate_embedding(text)
    await db.flush()


async def update_testcase_embedding(testcase: TestCase, db: AsyncSession):
    """Generate and store embedding for a test case."""
    text = f"{testcase.tc_code} {testcase.title}"
    if testcase.precondition:
        text += f" 前置条件:{testcase.precondition}"
    step_texts = " ".join(f"步骤{s.step_order}:{s.action}" for s in testcase.steps) if testcase.steps else ""
    text += f" {step_texts}"
    testcase.embedding = generate_embedding(text)
    await db.flush()


async def batch_update_embeddings(requirements: list[Requirement], db: AsyncSession):
    """Batch update embeddings for multiple requirements."""
    from app.services.ai.embedding_service import generate_embeddings

    texts = []
    for req in requirements:
        text = f"{req.req_code} {req.title}"
        if req.description:
            text += f" {req.description}"
        texts.append(text)

    embeddings = generate_embeddings(texts)
    for req, emb in zip(requirements, embeddings):
        req.embedding = emb
    await db.flush()
