from langgraph.graph import MessagesState
from pydantic import Field

class State(MessagesState):
    """扩展的状态,包含对话摘要"""
    summary: str = Field(..., description="对话摘要")
