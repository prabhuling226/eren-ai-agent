import platform
import shutil
import subprocess
import webbrowser
from langchain_core.tools import tool
from core.approval import ask_approval

SYSTEM = platform.system()

_CHROME_CANDIDATES = {
    "Windows": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
    "Darwin": ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"],
    "Linux": ["google-chrome", "google-chrome-stable", "chromium"],
}


def _find_browser(binary_name: str) -> str | None:
    which = shutil.which(binary_name)
    if which:
        return which
    for p in _CHROME_CANDIDATES.get(SYSTEM, []):
        if shutil.which(p) or (SYSTEM != "Linux" and __import__("os").path.exists(p)):
            return p
    return None


def _open_in_chrome(url: str):
    chrome = _find_browser("chrome") or _find_browser("google-chrome")
    if not chrome:
        webbrowser.open(url)
        return
    if SYSTEM == "Darwin":
        subprocess.Popen(["open", "-a", "Google Chrome", url])
    elif SYSTEM == "Windows":
        subprocess.Popen(["cmd", "/c", "start", "", chrome, url], shell=False)
    else:
        subprocess.Popen([chrome, url])


@tool
def open_url(url: str, browser: str = "default") -> str:
    """Open a URL in a specific browser (chrome, edge, firefox, default)."""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    browser = browser.lower().strip()
    if not ask_approval(f"open {url} in {browser}"):
        return "Action denied sir."
    if browser in ("chrome", "google chrome"):
        _open_in_chrome(url)
    elif browser in ("edge", "microsoft edge"):
        webbrowser.open(url)
    else:
        webbrowser.open_new_tab(url)
    return f"Opened {url} in {browser}."