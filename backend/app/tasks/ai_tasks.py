import asyncio
import logging
from app.tasks.celery_app import celery_app
from app.database import async_session_factory

logger = logging.getLogger(__name__)


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, name="app.tasks.ai_tasks.generate_testcases_task")
def generate_testcases_task(
    self,
    requirement_ids: list[int],
    test_types: list[str],
    include_signal_steps: bool = True,
    max_cases_per_requirement: int = 5,
    user_id: int | None = None,
):
    """Generate test cases for multiple requirements."""
    return _run_async(_generate_async(
        self, requirement_ids, test_types, include_signal_steps,
        max_cases_per_requirement, user_id,
    ))


async def _generate_async(
    task,
    requirement_ids: list[int],
    test_types: list[str],
    include_signal_steps: bool,
    max_cases_per_requirement: int,
    user_id: int | None,
):
    from app.services.ai.tc_generator import generate_testcases_for_requirement
    from app.services.ai.rag_retriever import update_testcase_embedding

    async with async_session_factory() as db:
        try:
            total = len(requirement_ids)
            all_testcases = []

            for idx, req_id in enumerate(requirement_ids):
                task.update_state(
                    state="GENERATING",
                    meta={
                        "progress": int((idx / total) * 100),
                        "message": f"正在生成需求 {req_id} 的测试用例 ({idx + 1}/{total})",
                        "current_requirement": req_id,
                    },
                )

                try:
                    testcases = await generate_testcases_for_requirement(
                        requirement_id=req_id,
                        db=db,
                        test_types=test_types,
                        include_signal_steps=include_signal_steps,
                        max_cases_per_type=max_cases_per_requirement,
                        user_id=user_id,
                    )

                    for tc in testcases:
                        await update_testcase_embedding(tc, db)
                    all_testcases.extend(testcases)

                except Exception as e:
                    logger.error(f"Failed to generate for requirement {req_id}: {e}")

            await db.commit()

            return {
                "status": "success",
                "total_generated": len(all_testcases),
                "requirement_count": total,
                "message": f"成功为 {total} 条需求生成 {len(all_testcases)} 条测试用例",
            }

        except Exception as e:
            logger.exception("Failed to generate test cases")
            return {"status": "error", "message": str(e)}
