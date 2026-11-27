from typing import TypedDict, Annotated, Any
from operator import add


class JarvisState(TypedDict):
    user_input: str
    plan: dict | None
    needs_clarification: bool
    clarification_question: str
    step_results: Annotated[list[dict], add]
    final_response: str
    chat_history: Annotated[list[dict], add]


class StepInput(TypedDict):
    step: dict
    user_input: str
    dependency_results: list[dict]