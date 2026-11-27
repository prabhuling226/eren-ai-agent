import os
import subprocess
from langchain_core.tools import tool
from config import APP_MAP, ALIASES, SYSTEM, WEBSITE_PATTERNS
from core.approval import ask_approval
from tools.app_discovery import discover_app, learn_app, get_learned


def _launch(cmd):
    if isinstance(cmd, list):
        subprocess.Popen(cmd)
    else:
        subprocess.Popen(cmd, shell=True)


@tool
def launch_app(app_name: str) -> str:
    """Launch a native desktop application. Do NOT use for websites."""
    key = app_name.lower().strip()

    # Safety net: refuse website-like targets
    if any(p in key for p in WEBSITE_PATTERNS):
        return f"'{app_name}' looks like a website sir. Use open_url instead."

    if key in APP_MAP:
        cmd = APP_MAP[key].get(SYSTEM) or APP_MAP[key].get("Windows")
        if cmd:
            if not ask_approval(f"launch '{app_name}'"):
                return "Action denied sir."
            _launch(cmd)
            return f"Launching {app_name}."

    if key in ALIASES:
        return launch_app.invoke({"app_name": ALIASES[key]})

    learned = get_learned(key)
    if learned:
        if not ask_approval(f"launch '{app_name}'"):
            return "Action denied sir."
        _launch(learned)
        return f"Launching {app_name}."

    for known in APP_MAP:
        if known in key or key in known:
            return launch_app.invoke({"app_name": known})

    print(f"🔍 '{app_name}' not known — searching system...")
    cmd, display = discover_app(app_name)
    if cmd:
        if not ask_approval(f"launch '{display}' (discovered)"):
            return "Action denied sir."
        _launch(cmd)
        learn_app(key, cmd)
        return f"Launching {display}."

    return f"I couldn't find '{app_name}' on this system sir."


@tool
def open_folder(path: str) -> str:
    """Open a folder in the file manager."""
    path = os.path.expanduser(path)
    if not os.path.isdir(path):
        return "Folder not found sir."
    if not ask_approval(f"open folder '{path}'"):
        return "Action denied sir."
    if SYSTEM == "Windows":
        os.startfile(path)
    elif SYSTEM == "Darwin":
        subprocess.run(["open", path])
    else:
        subprocess.run(["xdg-open", path])
    return f"Opening folder: {path}"


@tool
def search_files(name: str, search_path: str = "") -> str:
    """Search for files or folders by partial name."""
    base = os.path.expanduser(search_path) if search_path else os.path.expanduser("~")
    if not os.path.isdir(base):
        return f"Search path not found sir: {base}"
    skip = {"AppData", "node_modules", "__pycache__", ".git", "venv", ".venv"}
    matches = []
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in skip]
        for item in dirs + files:
            if name.lower() in item.lower():
                matches.append(os.path.join(root, item))
                if len(matches) >= 10:
                    break
        if len(matches) >= 10:
            break
    if not matches:
        return f"No matches for '{name}' sir."
    return "Found:\n" + "\n".join(matches)