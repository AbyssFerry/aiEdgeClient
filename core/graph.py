"""状态图构建模块"""

from typing import Any

from langchain_openai import ChatOpenAI
from langchain.messages import HumanMessage, ToolMessage
from langchain_core.messages import SystemMessage
from langchain_core.messages.utils import count_tokens_approximately
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, StateGraph

from api.models.state import State
from core.config import get_llm_config, get_summary_config
from core.tools import current_time, tools_by_name


# ============ 模型配置与加载 =============


def load_model(api_key: str | None = None):
    """从配置加载模型,支持在运行时指定 API Key"""
    config = get_llm_config()
    key = api_key if api_key is not None else config.api_key
    key = key.strip() if isinstance(key, str) else ""
    if not key:
        raise ValueError("LLM API Key 未设置,请先通过配置接口初始化模型。")

    llm_kwargs = {
        "model": config.model,
        "base_url": config.base_url,
        "api_key": key,
        "max_tokens": config.max_tokens,
    }
    if config.temperature is not None:
        llm_kwargs["temperature"] = config.temperature

    return ChatOpenAI(**llm_kwargs)


# ============ 状态图节点函数 =============


def tool_node(state: dict) -> dict[str, list]:
    """执行工具调用节点"""
    result = []

    for tool_call in state["messages"][-1].tool_calls:
        tool_name = tool_call["name"]
        t = tools_by_name.get(tool_name)
        if t is None:
            observation = f"未找到名为 '{tool_name}' 的工具。"
        else:
            try:
                observation = t.invoke(tool_call["args"])
            except Exception as e:
                observation = f"调用工具 '{tool_name}' 失败: {e}"
        result.append(
                ToolMessage(content=observation, tool_call_id=tool_call["id"]) 
        )

    return {"messages": result}


async def summarize_conversation(state: State, model: Any) -> dict:
    """总结对话历史
    
    当消息数量超过阈值时,生成对话摘要并删除旧消息
    """
    # 获取现有摘要
    summary = state.get("summary", "")
    
    # 创建总结提示
    if summary:
        # 已有摘要,扩展摘要
        summary_message = (
            f"之前的对话摘要: {summary}\n\n"
            "请根据上面的新消息更新摘要。要求:\n"
            "1. 用简洁的要点形式列出主要讨论内容\n"
            "2. 只保留关键信息,去除详细解释\n"
            "3. 不要包含'对话摘要'等标题\n"
            "4. 直接输出摘要内容"
        )
    else:
        # 创建新摘要
        summary_message = (
            "请为上述对话创建简洁摘要。要求:\n"
            "1. 用简洁的要点形式列出主要讨论内容\n"
            "2. 只保留关键信息,去除详细解释\n"
            "3. 不要包含'对话摘要'等标题\n"
            "4. 直接输出摘要内容"
        )
    
    # 将提示添加到历史记录中
    messages = state["messages"] + [HumanMessage(content=summary_message)]
    response = await model.ainvoke(messages)
    
    # 摘要后注入系统提示, 不再移除历史消息
    current_time_info = current_time.invoke({})
    system_msg = _build_system_message(current_time_info)
    
    return {
        "summary": response.content,
        "messages": [system_msg],
    }


def should_continue(state: State) -> str:
    """决定是否继续执行工具节点或总结节点"""
    last_message = state["messages"][-1]

    # 如果最后的消息中有工具调用,则继续执行工具节点
    if last_message.tool_calls:
        return "tool_node"

    return END


def should_summarize(state: State) -> str:
    """决定是否需要总结对话历史
    
    当消息数量超过阈值时,触发总结
    """
    config = get_summary_config()
    message_count = len(state["messages"])
    
    # 统计token数量(可选,更精确的控制)
    token_count = count_tokens_approximately(state["messages"])
    
    # 根据配置的阈值判断是否需要总结
    if message_count > config.message_threshold or token_count > config.token_threshold:
        return "summarize"
    
    return "call_model"


def _build_system_message(current_time_info: str) -> SystemMessage:
    """Construct consistent system guidance with current temporal context."""
    return SystemMessage(
        content=(
            f"当前时间: {current_time_info}\n\n"
            "角色设定:\n"
            "1. 你是一个友好、有帮助的中文 AI 助手, 优先直接回答问题。\n"
            "2. 如需更精准答案可调用可用工具; 没有工具时也要尽力作答, 不要推脱。\n"
            "3. 回答必须基于当前时间, 明确现在不是 2025 年之前。\n"
        )
    )


async def build_graph(
        model_with_tools: Any, model: Any, checkpointer: AsyncSqliteSaver
) -> Any:
    """构建状态图"""

    async def call_model(state: State) -> dict[str, Any]:
        # 确保每轮调用前系统提示位于消息首位,并仅暴露摘要+最近窗口
        config = get_summary_config()
        raw_messages = list(state["messages"])
        system_indices = [idx for idx, msg in enumerate(raw_messages) if msg.type == "system"]
        if system_indices:
            system_msg = raw_messages.pop(system_indices[-1])
        else:
            current_time_info = current_time.invoke({})
            system_msg = _build_system_message(current_time_info)

        window_candidates = [msg for msg in raw_messages if msg.type != "system"]
        keep_count = max(1, config.keep_recent_messages)
        recent_messages = window_candidates[-keep_count:]

        final_messages = [system_msg]
        summary_text = state.get("summary", "").strip()
        if summary_text:
            final_messages.append(SystemMessage(content=f"对话摘要:\n{summary_text}"))
        final_messages.extend(recent_messages)
        
        response = await model_with_tools.ainvoke(final_messages)
        return {"messages": response}
    
    async def summarize_node(state: State) -> dict:
        return await summarize_conversation(state, model)

    builder = StateGraph(State)
    builder.add_node("call_model", call_model)
    builder.add_node("tool_node", tool_node)
    builder.add_node("summarize", summarize_node)
    
    # 从START开始,先检查是否需要总结
    builder.add_conditional_edges(
        START, should_summarize, ["summarize", "call_model"]
    )
    
    # 总结后继续调用模型
    builder.add_edge("summarize", "call_model")
    
    builder.add_conditional_edges(
        "call_model", should_continue, ["tool_node", END]
    )
    builder.add_edge("tool_node", "call_model")

    return builder.compile(checkpointer=checkpointer)


__all__ = [
    "load_model",
    "build_graph",
    "tool_node",
    "summarize_conversation",
    "should_continue",
    "should_summarize",
]
