from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from config import OLLAMA_MODEL, TEMPERATURE
from core.state import JarvisState, StepInput
from core.router import route_query, Plan
from tools import TOOL_REGISTRY
from tools.system import open_folder, search_files, launch_app
from tools.files import open_file, rename_file, play_movie
from tools.memory_tools import remember_fact, recall_facts


# ---------- Nodes ----------

def router_node(state: JarvisState):
    plan = route_query(state["user_input"])
    return {
        "plan": plan.model_dump(),
        "needs_clarification": plan.clarification_needed or plan.confidence < 0.6,
        "clarification_question": plan.clarification_question,
    }


def clarify_node(state: JarvisState):
    question = state.get("clarification_question") or "Could you clarify what you want me to do sir?"
    return {"final_response": question}


def _dispatch(step: dict, dependency_results: list[dict]) -> str:
    intent = step["intent"]
    target = step["target"]
    params = step.get("params", {})

    if intent == "LAUNCH_APP":
        return launch_app.invoke({"app_name": target})
    if intent == "OPEN_URL":
        return TOOL_REGISTRY["OPEN_URL"].invoke({
            "url": target, "browser": params.get("browser", "default")
        })
    if intent == "WEB_SEARCH":
        return TOOL_REGISTRY["WEB_SEARCH"].invoke({
            "query": target,
            "browser": params.get("browser", "default"),
            "summarize": params.get("summarize", "false").lower() == "true",
        })
    if intent == "SPOTIFY_PLAY":
        return TOOL_REGISTRY["SPOTIFY_PLAY"].invoke({"song": target})
    if intent == "SYSTEM_ACTION":
        t = target.lower()
        if any(k in t for k in ("folder", "directory", "dir")):
            return open_folder.invoke({"path": target})
        if "rename" in t:
            return rename_file.invoke({"old_path": target, "new_name": params.get("new_name", "")})
        if "movie" in t or "play" in t:
            return play_movie.invoke({"title": target})
        if "search" in t:
            return search_files.invoke({"name": target})
        return open_file.invoke({"path": target})
    if intent == "CHAT":
        llm = ChatOllama(model=OLLAMA_MODEL, temperature=0.3)
        reply = llm.invoke([SystemMessage(content="You are Jarvis, a polite concise laptop assistant. Reply in one or two sentences."),
                            HumanMessage(content=target)])
        return reply.content
    return f"Unknown intent sir: {intent}"


def execute_step_node(state: StepInput):
    result = _dispatch(state["step"], state.get("dependency_results", []))
    return {"step_results": [{"step": state["step"], "result": result}]}


def execute_sequential_node(state: JarvisState):
    plan = state["plan"]
    steps = plan["steps"]
    results = []
    for i, step in enumerate(steps):
        deps = [results[d] for d in ([step["depends_on"]] if step.get("depends_on") is not None else []) if d < len(results)]
        result = _dispatch(step, deps)
        results.append(result)
    return {"step_results": [{"step": s, "result": r} for s, r in zip(steps, results)]}


def aggregate_node(state: JarvisState):
    results = state.get("step_results", [])
    if not results:
        return {"final_response": "I didn't do anything sir."}
    lines = [r["result"] for r in results if r.get("result")]
    return {"final_response": " ".join(lines)}


# ---------- Routing ----------

def route_after_router(state: JarvisState):
    if state["needs_clarification"]:
        return "clarify"
    plan = state["plan"]
    steps = plan.get("steps", []) if plan else []
    if not steps:
        return "aggregate"
    if any(s.get("depends_on") is not None for s in steps):
        return "execute_sequential"
    # Fan out independent steps in parallel
    return [
        Send("execute_step", {"step": s, "user_input": state["user_input"], "dependency_results": []})
        for s in steps
    ]


# ---------- Graph ----------

def build_graph():
    g = StateGraph(JarvisState)
    g.add_node("router", router_node)
    g.add_node("clarify", clarify_node)
    g.add_node("execute_step", execute_step_node)
    g.add_node("execute_sequential", execute_sequential_node)
    g.add_node("aggregate", aggregate_node)

    g.add_edge(START, "router")
    g.add_conditional_edges("router", route_after_router, {
        "clarify": "clarify",
        "execute_sequential": "execute_sequential",
        "aggregate": "aggregate",
    })
    g.add_edge("clarify", END)
    g.add_edge("execute_step", "aggregate")
    g.add_edge("execute_sequential", "aggregate")
    g.add_edge("aggregate", END)
    return g.compile()