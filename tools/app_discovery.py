import json
import os
import shutil
import subprocess
from pathlib import Path
from config import SYSTEM, LEARNED_APPS_FILE

_start_apps_cache = None

def _load_learned() -> dict:
    if not LEARNED_APPS_FILE.exists():
        return {}
    try:
        return json.loads(LEARNED_APPS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}

def _save_learned(data: dict):
    LEARNED_APPS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

def get_learned(name: str):
    return _load_learned().get(name.lower())

def learn_app(name: str, cmd):
    learned = _load_learned()
    learned[name.lower()] = cmd
    _save_learned(learned)

def _get_windows_start_apps() -> list[dict]:
    global _start_apps_cache
    if _start_apps_cache is not None:
        return _start_apps_cache
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress"],
            capture_output=True, text=True, timeout=15,
        )
        apps = json.loads(result.stdout or "[]")
        if isinstance(apps, dict):
            apps = [apps]
        _start_apps_cache = apps
    except Exception:
        _start_apps_cache = []
    return _start_apps_cache

def _discover_windows(name: str):
    name_lower = name.lower()
    for app in _get_windows_start_apps():
        if name_lower in app.get("Name", "").lower():
            return ["explorer.exe", f"shell:AppsFolder\\{app['AppID']}"], app["Name"]
    for base in [
        Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
        Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
    ]:
        if base.exists():
            for lnk in base.rglob("*.lnk"):
                if name_lower in lnk.stem.lower():
                    return ["cmd", "/c", "start", "", str(lnk)], lnk.stem
    which = shutil.which(name)
    return ([which], name) if which else (None, None)

def _discover_macos(name: str):
    name_lower = name.lower()
    try:
        result = subprocess.run(
            ["mdfind", f"kMDItemKind == 'Application' && kMDItemDisplayName == '*{name}*'c"],
            capture_output=True, text=True, timeout=10,
        )
        for line in result.stdout.strip().split("\n"):
            if line.endswith(".app"):
                return ["open", "-a", line], Path(line).stem
    except Exception:
        pass
    for base in [Path("/Applications"), Path.home() / "Applications", Path("/System/Applications")]:
        if base.exists():
            for app in base.glob("*.app"):
                if name_lower in app.stem.lower():
                    return ["open", "-a", str(app)], app.stem
    return None, None

def _discover_linux(name: str):
    name_lower = name.lower()
    for base in [Path("/usr/share/applications"), Path("/usr/local/share/applications"),
                 Path.home() / ".local/share/applications"]:
        if base.exists():
            for desktop in base.glob("*.desktop"):
                if name_lower in desktop.stem.lower():
                    return ["gtk-launch", desktop.stem], desktop.stem
    which = shutil.which(name)
    return ([which], name) if which else (None, None)

def discover_app(name: str):
    if SYSTEM == "Windows":
        return _discover_windows(name)
    if SYSTEM == "Darwin":
        return _discover_macos(name)
    return _discover_linux(name)