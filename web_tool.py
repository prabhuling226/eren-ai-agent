import subprocess
import sys
import urllib.parse

CHROME_PATHS = {
    "win32": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
    "darwin": ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"],
}

def _find_chrome():
    import os
    for p in CHROME_PATHS.get(sys.platform, []):
        if os.path.exists(p):
            return p
    return None

def open_url(url: str, browser: str = "chrome"):
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    if browser.lower() == "chrome" and sys.platform in ("win32", "darwin"):
        chrome = _find_chrome()
        if chrome:
            subprocess.Popen([chrome, url])
            return f"Opened {url} in Chrome."
    if sys.platform == "win32":
        subprocess.Popen(["cmd", "/c", "start", "", url], shell=False)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", url])
    else:
        subprocess.Popen(["xdg-open", url])
    return f"Opened {url}."

def google_search(query: str):
    url = f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}"
    return open_url(url, "chrome")

SITE_ALIASES = {
    "instagram": "instagram.com",
    "facebook": "facebook.com",
    "youtube": "youtube.com",
    "twitter": "twitter.com",
    "x": "x.com",
    "gmail": "mail.google.com",
    "github": "github.com",
    "reddit": "reddit.com",
    "linkedin": "linkedin.com",
    "whatsapp": "web.whatsapp.com",
    "chatgpt": "chat.openai.com",
    "netflix": "netflix.com",
    "amazon": "amazon.in",
    "flipkart": "flipkart.com",
    "leetcode": "leetcode.com",
    "stackoverflow": "stackoverflow.com",
    "google": "google.com",
    "maps": "maps.google.com",
}

def open_site(name: str):
    key = name.lower().strip()
    for alias, url in SITE_ALIASES.items():
        if alias in key:
            return open_url(url, "chrome")
    if "." in key:
        return open_url(key, "chrome")
    return google_search(name)