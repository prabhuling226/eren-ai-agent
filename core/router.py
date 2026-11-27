from enum import Enum
from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from config import ROUTER_MODEL

class Intent(str, Enum):
    LAUNCH_APP = "LAUNCH_APP"
    OPEN_URL = "OPEN_URL"
    WEB_SEARCH = "WEB_SEARCH"
    SYSTEM_ACTION = "SYSTEM_ACTION"
    SPOTIFY_PLAY = "SPOTIFY_PLAY"
    CHAT = "CHAT"

class PlanStep(BaseModel):
    intent: Intent
    target: str = Field(description="App name, URL, search query, file path, or chat response topic")
    params: dict[str, str] = Field(default_factory=dict)
    depends_on: int | None = Field(default=None, description="Index of a step that must finish first")

class Plan(BaseModel):
    steps: list[PlanStep] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    clarification_needed: bool = False
    clarification_question: str = ""

ROUTER_PROMPT = """You are the intent router for a laptop assistant called Jarvis.
Decompose the user's utterance into an ordered plan of steps.

INTENT DEFINITIONS — follow these strictly:

1. LAUNCH_APP: Launch a native desktop application.
   Target = app name. "open spotify" → LAUNCH_APP spotify.

2. OPEN_URL: Open a specific website in a browser.
   Target = the domain or URL. "open youtube on chrome" → OPEN_URL youtube.com, params {"browser":"chrome"}.
   NEVER use LAUNCH_APP for a website. NEVER search the Start menu for a website.

3. WEB_SEARCH: Search the web for a query and optionally summarize.
   Target = the query. "search naukri on chrome" → WEB_SEARCH naukri, params {"browser":"chrome"}.
   "open naukri on chrome" → WEB_SEARCH naukri (naukri is a job site, not a native app).

4. SYSTEM_ACTION: File/folder operations (open folder, rename, play local movie).
   Target = path or file name.

5. SPOTIFY_PLAY: Play a specific song/artist on Spotify.
   Target = song name. Use params {"song": "<name>"}.

6. CHAT: General conversation that needs no tool.
   Target = the topic.

MULTI-INTENT RULES:
- "open spotify and play malang and open leetcode on chrome" → THREE steps:
  0: LAUNCH_APP spotify
  1: SPOTIFY_PLAY Malang, depends_on 0
  2: OPEN_URL leetcode.com, params {"browser":"chrome"}
- Independent steps MUST have depends_on = null (they run in parallel).
- Only set depends_on when a step genuinely requires a previous step's side effect.

CONFIDENCE:
- 0.9+ when the intent is clear.
- Below 0.6 when ambiguous (e.g. "open that thing"). Set clarification_needed=true and ask a short question.

Return JSON matching the Plan schema exactly. No prose."""


def route_query(user_input: str) -> Plan:
    llm = ChatOllama(model=ROUTER_MODEL, temperature=0)
    structured = llm.with_structured_output(Plan)
    return structured.invoke([
        SystemMessage(content=ROUTER_PROMPT),
        HumanMessage(content=user_input),
    ])