from tools.system import launch_app, open_folder, search_files
from tools.browser import open_url
from tools.search import web_search
from tools.spotify import spotify_play
from tools.files import open_file, rename_file, play_movie
from tools.memory_tools import remember_fact, recall_facts

TOOL_REGISTRY = {
    "LAUNCH_APP": launch_app,
    "OPEN_URL": open_url,
    "WEB_SEARCH": web_search,
    "SPOTIFY_PLAY": spotify_play,
    "SYSTEM_ACTION": None,  # dispatched by target inspection
    "CHAT": None,
}

ALL_TOOLS = [
    launch_app, open_url, web_search, spotify_play,
    open_folder, search_files, open_file, rename_file, play_movie,
    remember_fact, recall_facts,
]