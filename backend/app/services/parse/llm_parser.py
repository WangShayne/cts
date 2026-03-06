import json
import logging
from anthropic import Anthropic
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


COLUMN_MAPPING_PROMPT = """你是一个汽车仪表领域的需求分析专家。给你一个文档表格的表头和前几行示例数据，请分析每列的语义含义。

表头: {headers}

示例数据（前3行）:
{sample_rows}

请将每个列头映射到以下标准语义字段（如果匹配的话）:
- req_code: 需求编号/ID
- title: 需求标题/名称
- description: 需求详细描述
- module: 所属模块/子系统
- priority: 优先级
- asil_level: ASIL安全等级
- signal_name: 关联信号名称
- precondition: 前置条件
- expected_result: 预期结果

返回JSON格式，key为标准字段名，value为对应的原始列头名。只映射你确信的列，不确定的跳过。
同时给出confidence（0-1）表示你对整体映射的置信度。

返回格式示例:
{{"mapping": {{"req_code": "需求编号", "title": "功能名称"}}, "confidence": 0.9, "unmapped_columns": ["备注"]}}
"""

REQUIREMENT_EXTRACTION_PROMPT = """你是一个汽车仪表领域的需求分析专家。请从以下文本内容中提取结构化的需求信息。

文本内容:
{content}

请提取每一条需求，返回JSON数组格式:
[
  {{
    "req_code": "需求编号（如无则生成 REQ-001 格式）",
    "title": "需求标题",
    "description": "需求详细描述",
    "module": "所属模块（如能识别）",
    "priority": "优先级（高/中/低）",
    "signals": ["关联的信号名称列表"],
    "children": []
  }}
]

注意:
1. 保持需求的层级关系
2. 如果某段文字不是需求（如目录、版本信息等），跳过
3. 尽量识别出关联的CAN/LIN信号名称
"""


async def llm_map_columns(headers: list[str], sample_rows: list[dict]) -> dict:
    if not settings.CLAUDE_API_KEY:
        logger.warning("Claude API key not configured, skipping LLM column mapping")
        return {"mapping": {}, "confidence": 0.0, "unmapped_columns": headers}

    client = Anthropic(api_key=settings.CLAUDE_API_KEY)
    sample_text = "\n".join(
        " | ".join(f"{k}: {v}" for k, v in row.items() if v)
        for row in sample_rows[:3]
    )

    response = client.messages.create(
        model=settings.CLAUDE_MODEL,
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": COLUMN_MAPPING_PROMPT.format(headers=headers, sample_rows=sample_text),
        }],
    )

    try:
        text = response.content[0].text
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(text[start:end])
    except (json.JSONDecodeError, IndexError) as e:
        logger.error(f"Failed to parse LLM response: {e}")

    return {"mapping": {}, "confidence": 0.0, "unmapped_columns": headers}


async def llm_extract_requirements(content: str) -> list[dict]:
    if not settings.CLAUDE_API_KEY:
        logger.warning("Claude API key not configured, skipping LLM extraction")
        return []

    client = Anthropic(api_key=settings.CLAUDE_API_KEY)
    response = client.messages.create(
        model=settings.CLAUDE_MODEL,
        max_tokens=4096,
        messages=[{
            "role": "user",
            "content": REQUIREMENT_EXTRACTION_PROMPT.format(content=content),
        }],
    )

    try:
        text = response.content[0].text
        start = text.find("[")
        end = text.rfind("]") + 1
        if start >= 0 and end > start:
            return json.loads(text[start:end])
    except (json.JSONDecodeError, IndexError) as e:
        logger.error(f"Failed to parse LLM requirement extraction: {e}")

    return []
