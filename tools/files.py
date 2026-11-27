import os
import subprocess
from langchain_core.tools import tool
from config import DEFAULT_MOVIES_DIR, SYSTEM
from core.approval import ask_approval


def _open_default(path: str):
    if SYSTEM == "Windows":
        os.startfile(path)
    elif SYSTEM == "Darwin":
        subprocess.run(["open", path])
    else:
        subprocess.run(["xdg-open", path])


@tool
def open_file(path: str) -> str:
    """Open a file with the default application."""
    path = os.path.expanduser(path)
    if not os.path.isfile(path):
        return "File not found sir."
    if not ask_approval(f"open file '{path}'"):
        return "Action denied sir."
    _open_default(path)
    return f"Opening: {path}"


@tool
def rename_file(old_path: str, new_name: str) -> str:
    """Rename a file or folder."""
    old_path = os.path.expanduser(old_path)
    if not os.path.exists(old_path):
        return "File not found sir."
    new_path = os.path.join(os.path.dirname(old_path), new_name)
    if os.path.exists(new_path):
        return f"'{new_name}' already exists sir."
    if not ask_approval(f"rename to '{new_name}'"):
        return "Action denied sir."
    os.rename(old_path, new_path)
    return f"Renamed to: {new_name}"


@tool
def play_movie(title: str) -> str:
    """Play a movie from ~/Movies by partial title match."""
    if not DEFAULT_MOVIES_DIR.is_dir():
        return f"Movies folder not found sir: {DEFAULT_MOVIES_DIR}"
    exts = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v"}
    for f in DEFAULT_MOVIES_DIR.rglob("*"):
        if f.is_file() and f.suffix.lower() in exts and title.lower() in f.name.lower():
            if not ask_approval(f"play '{f.name}'"):
                return "Action denied sir."
            _open_default(str(f))
            return f"Playing: {f.name}"
    return f"Movie not found sir: '{title}'"