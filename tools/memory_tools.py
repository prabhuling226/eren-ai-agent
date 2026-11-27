from langchain_core.tools import tool
from core.memory import add_fact, get_facts

@tool
def remember_fact(fact: str) -> str:
    """Remember a fact about the host."""
    add_fact(fact)
    return f"Noted sir: {fact}"

@tool
def recall_facts() -> str:
    """Recall facts about the host."""
    facts = get_facts()
    if not facts:
        return "I don't know anything about you yet sir."
    return "I remember:\n" + "\n".join(f"- {f}" for f in facts)