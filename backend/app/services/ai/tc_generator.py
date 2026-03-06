import json
import logging
from anthropic import Anthropic
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select
from app.config import get_settings
from app.models.requirement import Requirement
from app.models.testcase import TestCase, TestType, TestCaseStatus, GeneratedBy
from app.models.teststep import TestStep
from app.services.ai.rag_retriever import retrieve_similar_testcases, retrieve_related_signals
from app.services.ai.prompts.tc_generation import (
    SYSTEM_PROMPT, TC_JSON_SCHEMA, USER_PROMPT_TEMPLATE,
    build_parent_context, build_signal_context, build_few_shot_context,
)

logger = logging.getLogger(__name__)
settings = get_settings()

TEST_TYPE_MAP = {
    "functional": TestType.FUNCTIONAL,
    "abnormal": TestType.ABNORMAL,
    "boundary": TestType.BOUNDARY,
    "signal": TestType.SIGNAL,
    "performance": TestType.PERFORMANCE,
}


async def generate_testcases_for_requirement(
    requirement_id: int,
    db: AsyncSession,
    test_types: list[str] | None = None,
    include_signal_steps: bool = True,
    max_cases_per_type: int = 5,
    user_id: int | None = None,
) -> list[TestCase]:
    """Generate test cases for a single requirement using Claude API + RAG."""
    result = await db.execute(
        select(Requirement)
        .where(Requirement.id == requirement_id)
        .options(selectinload(Requirement.signals))
    )
    requirement = result.scalar_one_or_none()
    if not requirement:
        raise ValueError(f"Requirement {requirement_id} not found")

    if not test_types:
        test_types = ["functional", "abnormal", "boundary"]
        if include_signal_steps:
            test_types.append("signal")

    similar_cases = await retrieve_similar_testcases(requirement, db, top_k=3)
    related_signals = await retrieve_related_signals(requirement, db)

    parent_ctx = ""
    if requirement.parent_id:
        parent_result = await db.execute(select(Requirement).where(Requirement.id == requirement.parent_id))
        parent = parent_result.scalar_one_or_none()
        if parent:
            parent_ctx = build_parent_context({
                "req_code": parent.req_code, "title": parent.title, "description": parent.description,
            })

    signal_dicts = [
        {
            "signal_name": s.signal_name, "bus_type": s.bus_type.value,
            "message_id": s.message_id, "min_value": s.min_value, "max_value": s.max_value,
            "unit": s.unit, "value_table": s.value_table,
        }
        for s in related_signals
    ]
    signal_ctx = build_signal_context(signal_dicts)

    case_dicts = [
        {
            "title": tc.title, "precondition": tc.precondition,
            "steps": [{"step_order": s.step_order, "action": s.action, "expected_result": s.expected_result} for s in tc.steps],
        }
        for tc in similar_cases
    ]
    few_shot_ctx = build_few_shot_context(case_dicts)

    signal_instruction = "需要生成信号级测试步骤（含信号名、信号值）" if include_signal_steps and related_signals else "不需要信号级步骤"

    user_prompt = USER_PROMPT_TEMPLATE.format(
        req_code=requirement.req_code,
        req_title=requirement.title,
        req_description=requirement.description or "无详细描述",
        req_module=requirement.module or "未指定",
        req_priority=requirement.priority or "中",
        req_asil=requirement.asil_level.value if requirement.asil_level else "未指定",
        parent_context=parent_ctx,
        signal_context=signal_ctx,
        few_shot_context=few_shot_ctx,
        test_types=", ".join(test_types),
        max_cases=max_cases_per_type,
        signal_instruction=signal_instruction,
    )

    generated = await _call_claude(user_prompt)
    testcases = await _save_generated_testcases(generated, requirement, db, user_id)
    return testcases


async def _call_claude(user_prompt: str) -> list[dict]:
    if not settings.CLAUDE_API_KEY:
        logger.warning("Claude API key not set, returning empty results")
        return []

    client = Anthropic(api_key=settings.CLAUDE_API_KEY)
    response = client.messages.create(
        model=settings.CLAUDE_MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT + "\n" + TC_JSON_SCHEMA,
        messages=[{"role": "user", "content": user_prompt}],
    )

    try:
        text = response.content[0].text
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(text[start:end])
            return data.get("test_cases", [])
    except (json.JSONDecodeError, IndexError) as e:
        logger.error(f"Failed to parse Claude response: {e}")
    return []


async def _save_generated_testcases(
    tc_dicts: list[dict],
    requirement: Requirement,
    db: AsyncSession,
    user_id: int | None,
) -> list[TestCase]:
    testcases = []
    for tc_data in tc_dicts:
        test_type_str = tc_data.get("test_type", "functional")
        test_type = TEST_TYPE_MAP.get(test_type_str, TestType.FUNCTIONAL)

        tc = TestCase(
            project_id=requirement.project_id,
            tc_code=tc_data.get("tc_code", ""),
            title=tc_data.get("title", ""),
            precondition=tc_data.get("precondition"),
            test_type=test_type,
            priority=tc_data.get("priority"),
            status=TestCaseStatus.DRAFT,
            generated_by=GeneratedBy.AI,
            created_by_id=user_id,
        )
        tc.requirements = [requirement]
        db.add(tc)
        await db.flush()

        for step_data in tc_data.get("steps", []):
            step = TestStep(
                testcase_id=tc.id,
                step_order=step_data.get("step_order", 0),
                action=step_data.get("action", ""),
                expected_result=step_data.get("expected_result", ""),
                signal_name=step_data.get("signal_name"),
                signal_value=step_data.get("signal_value"),
                wait_time_ms=step_data.get("wait_time_ms"),
            )
            db.add(step)

        await db.flush()
        await db.refresh(tc)
        testcases.append(tc)

    return testcases
