import os
import platform
from pathlib import Path

OLLAMA_MODEL = "qwen3.5:4b"
ROUTER_MODEL = "qwen3.5:4b"  # upgrade to qwen2.5:7b if decomposition is unreliable
TEMPERATURE = 0.0

PROJECT_ROOT = Path(__file__).parent
MEMORY_FILE = PROJECT_ROOT / "memory.json"
LEARNED_APPS_FILE = PROJECT_ROOT / "learned_apps.json"
DEFAULT_MOVIES_DIR = Path.home() / "Movies"

SYSTEM = platform.system()

APP_MAP = {
    "notepad": {"Windows": "notepad", "Darwin": "open -a TextEdit", "Linux": "gedit"},
    "vs code": {"Windows": "code", "Darwin": "code", "Linux": "code"},
    "vscode": {"Windows": "code", "Darwin": "code", "Linux": "code"},
    "code": {"Windows": "code", "Darwin": "code", "Linux": "code"},
    "calculator": {"Windows": "calc", "Darwin": "open -a Calculator", "Linux": "gnome-calculator"},
    "calc": {"Windows": "calc", "Darwin": "open -a Calculator", "Linux": "gnome-calculator"},
    "file explorer": {"Windows": "explorer", "Darwin": "open -a Finder", "Linux": "nautilus"},
    "explorer": {"Windows": "explorer", "Darwin": "open -a Finder", "Linux": "nautilus"},
    "finder": {"Windows": "explorer", "Darwin": "open -a Finder", "Linux": "nautilus"},
    "chrome": {"Windows": "start chrome", "Darwin": "open -a 'Google Chrome'", "Linux": "google-chrome"},
    "edge": {"Windows": "start msedge", "Darwin": "open -a 'Microsoft Edge'", "Linux": "microsoft-edge"},
    "terminal": {"Windows": "start cmd", "Darwin": "open -a Terminal", "Linux": "gnome-terminal"},
    "cmd": {"Windows": "start cmd", "Darwin": "open -a Terminal", "Linux": "gnome-terminal"},
    "powershell": {"Windows": "start powershell", "Darwin": "open -a Terminal", "Linux": "bash"},
    "spotify": {"Windows": "start spotify", "Darwin": "open -a Spotify", "Linux": "spotify"},
    "vlc": {"Windows": "start vlc", "Darwin": "open -a VLC", "Linux": "vlc"},
}

ALIASES = {
    "browser": "chrome", "web browser": "chrome",
    "editor": "vs code", "code editor": "vs code", "text editor": "notepad",
    "notes": "notepad", "files": "file explorer", "my files": "file explorer",
    "music": "spotify", "video player": "vlc", "media player": "vlc",
    "shell": "terminal", "console": "terminal", "command prompt": "cmd",
}

# Strings that look like websites — launch_app must refuse these
WEBSITE_PATTERNS = (".com", ".org", ".net", ".io", ".dev", ".ai", ".co", ".in", ".edu", ".gov")


def load_env():
    try:
        from dotenv import load_dotenv
        load_dotenv(PROJECT_ROOT / ".env")
    except ImportError:
        pass