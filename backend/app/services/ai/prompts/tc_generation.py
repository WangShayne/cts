SYSTEM_PROMPT = """你是一位资深的汽车仪表测试工程师，精通ISO 26262功能安全标准和ASPICE流程。
你的任务是根据给定的需求，生成高质量的测试用例。

生成规则:
1. 每条测试用例必须可追溯到对应的需求
2. 测试步骤要具体、可执行，避免模糊描述
3. 信号级测试需要包含具体的信号名、Message ID和信号值
4. 需要覆盖：正常流（functional）、异常流（abnormal）、边界值（boundary）
5. 如果有关联信号，生成信号级测试用例（signal类型）
6. 优先级与需求保持一致

输出格式为JSON数组，严格遵循以下schema:
"""

TC_JSON_SCHEMA = """{
  "test_cases": [
    {
      "tc_code": "TC-XXX-001",
      "title": "测试用例标题",
      "test_type": "functional|abnormal|boundary|signal",
      "priority": "高|中|低",
      "precondition": "前置条件描述",
      "steps": [
        {
          "step_order": 1,
          "action": "操作描述",
          "expected_result": "预期结果",
          "signal_name": "可选-信号名",
          "signal_value": "可选-信号值",
          "wait_time_ms": 0
        }
      ]
    }
  ]
}"""

USER_PROMPT_TEMPLATE = """请为以下需求生成测试用例。

## 需求信息
- 需求编号: {req_code}
- 需求标题: {req_title}
- 需求描述: {req_description}
- 所属模块: {req_module}
- 优先级: {req_priority}
- ASIL等级: {req_asil}

{parent_context}

{signal_context}

{few_shot_context}

## 生成要求
- 测试类型: {test_types}
- 每种类型最多生成 {max_cases} 条
- {signal_instruction}

请直接输出JSON，不要其他解释。"""


def build_parent_context(parent_req: dict | None) -> str:
    if not parent_req:
        return ""
    return f"""## 父需求上下文
- 编号: {parent_req.get('req_code', '')}
- 标题: {parent_req.get('title', '')}
- 描述: {parent_req.get('description', '')}"""


def build_signal_context(signals: list[dict]) -> str:
    if not signals:
        return ""
    lines = ["## 关联信号定义"]
    for sig in signals:
        line = f"- {sig['signal_name']} ({sig['bus_type']})"
        if sig.get('message_id'):
            line += f" MsgID={sig['message_id']}"
        if sig.get('min_value') is not None and sig.get('max_value') is not None:
            line += f" 范围=[{sig['min_value']}, {sig['max_value']}]"
        if sig.get('unit'):
            line += f" 单位={sig['unit']}"
        if sig.get('value_table'):
            vt_str = ", ".join(f"{k}={v}" for k, v in sig['value_table'].items())
            line += f" 值表={{{vt_str}}}"
        lines.append(line)
    return "\n".join(lines)


def build_few_shot_context(similar_cases: list[dict]) -> str:
    if not similar_cases:
        return ""
    lines = ["## 参考测试用例（历史相似用例）"]
    for i, tc in enumerate(similar_cases, 1):
        lines.append(f"\n### 参考用例 {i}")
        lines.append(f"- 标题: {tc.get('title', '')}")
        lines.append(f"- 前置条件: {tc.get('precondition', '')}")
        if tc.get('steps'):
            lines.append("- 步骤:")
            for step in tc['steps'][:5]:
                lines.append(f"  {step['step_order']}. {step['action']} → {step['expected_result']}")
    return "\n".join(lines)
