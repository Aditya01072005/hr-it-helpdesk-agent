from typing import TypedDict


class AgentState(TypedDict, total=False):
    question: str
    identity: str
    route: str
    field: str
    answer: str
    sources: list[dict]
    blocked: bool
