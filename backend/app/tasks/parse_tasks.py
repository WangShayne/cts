import asyncio
import logging
from app.tasks.celery_app import celery_app
from app.database import async_session_factory
from app.models.document import Document, ParseStatus
from sqlalchemy import select

logger = logging.getLogger(__name__)


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, name="app.tasks.parse_tasks.parse_document_task")
def parse_document_task(self, document_id: int):
    """Parse a document and extract requirements."""
    return _run_async(_parse_document_async(self, document_id))


async def _parse_document_async(task, document_id: int):
    from app.services.parse.orchestrator import parse_document
    from app.services.ai.rag_retriever import batch_update_embeddings
    from app.services.ai.signal_mapper import batch_link_signals

    async with async_session_factory() as db:
        try:
            result = await db.execute(select(Document).where(Document.id == document_id))
            doc = result.scalar_one_or_none()
            if not doc:
                return {"status": "error", "message": "文档不存在"}

            doc.parse_status = ParseStatus.PARSING
            await db.commit()

            task.update_state(state="PARSING", meta={"progress": 10, "message": "开始解析文档..."})

            requirements = await parse_document(doc, db)
            task.update_state(state="PARSING", meta={"progress": 50, "message": f"解析完成，提取到 {len(requirements)} 条需求"})

            if requirements:
                await batch_update_embeddings(requirements, db)
                task.update_state(state="PARSING", meta={"progress": 70, "message": "向量化完成"})

                await batch_link_signals(requirements, db)
                task.update_state(state="PARSING", meta={"progress": 90, "message": "信号关联完成"})

            doc.parse_status = ParseStatus.PARSED
            await db.commit()

            return {
                "status": "success",
                "document_id": document_id,
                "requirements_count": len(requirements),
                "message": f"成功解析 {len(requirements)} 条需求",
            }

        except Exception as e:
            logger.exception(f"Failed to parse document {document_id}")
            doc.parse_status = ParseStatus.FAILED
            doc.parse_error = str(e)
            await db.commit()
            return {"status": "error", "message": str(e)}
