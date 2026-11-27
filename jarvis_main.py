import os
import sys
import threading
import re
from pathlib import Path

from voice_core import listen, speak, ask_ollama
from PyQt5.QtWidgets import QApplication
from mikasa_window import MikasaPet

import gmail_tool
import music_tool
import vlc_tool
import web_tool


EXIT_SIGNAL = "__EXIT__"

# Session memory: remember the last file created/opened
SESSION = {"last_file": None, "last_query": None}


def _search_files(name: str, max_results: int = 3):
    name_lower = name.lower()
    search_roots = [
        Path.home() / "Documents",
        Path.home() / "Downloads",
        Path.home() / "Desktop",
    ]
    hits = []
    for root in search_roots:
        if not root.is_dir():
            continue
        for f in root.rglob("*"):
            if f.is_file() and name_lower in f.name.lower():
                hits.append(f)
                if len(hits) >= max_results:
                    return hits
    return hits


def _open_path(path: Path):
    if sys.platform == "win32":
        os.startfile(str(path))
    elif sys.platform == "darwin":
        os.system(f'open "{path}"')
    else:
        os.system(f'xdg-open "{path}"')


def intent_router(text: str) -> str:
    t = text.lower().strip().rstrip(".")
    print(f"[ROUTER] input: '{t}'")

    # ---- Exit ----
    if any(w in t for w in ("shut down", "shutdown", "exit", "quit", "goodbye", "stop listening")):
        print("[ROUTER] -> EXIT")
        return EXIT_SIGNAL

    # ---- Change / next song ----
    if any(w in t for w in ("change the song", "change song", "next song", "skip song",
                             "change it", "play something else", "another song")):
        print("[ROUTER] -> Change song")
        try:
            music_tool.stop()
        except Exception:
            pass
        return music_tool.play_song("top hits playlist")

    # ---- Google search (must come before generic "open") ----
    if any(w in t for w in ("google", "search for", "search the web", "look up", "find out", "find what")):
        query = t
        for prefix in ("google", "search for", "search the web", "look up", "find out", "find what"):
            if prefix in query:
                query = query.split(prefix, 1)[1]
                break
        query = query.strip(" .?,")
        if not query:
            return "What should I search for?"
        print(f"[ROUTER] -> Google search: '{query}'")
        return web_tool.google_search(query)

    # ---- Gmail ----
    if any(w in t for w in ("email", "gmail", "mail")):
        print("[ROUTER] -> Gmail")
        if any(w in t for w in ("read", "check", "any", "recent", "show")):
            return gmail_tool.read_recent_emails(5)
        if "send" in t:
            return "For sending, say: send email to address about subject."
        return "Do you want me to read your emails or send one?"

    # ---- Spotify ----
    if "spotify" in t:
        if "play" in t or "song" in t:
            print("[ROUTER] -> Spotify play")
            query = re.sub(r"\b(play|please|song|on|spotify|the|a)\b", "", t).strip()
            return music_tool.play_song(query or "lofi")
        print("[ROUTER] -> Open Spotify app")
        try:
            if sys.platform == "win32":
                os.system("start spotify")
            elif sys.platform == "darwin":
                os.system('open -a Spotify')
            else:
                os.system("spotify &")
            return "Opening Spotify."
        except Exception as e:
            return f"Couldn't open Spotify: {e}"

    # ---- Music ----
    if t.startswith("play ") or ("play" in t and any(w in t for w in ("song", "music", "track", "lofi"))):
        print("[ROUTER] -> Music")
        if any(w in t for w in ("pause", "stop")):
            return music_tool.pause()
        query = re.sub(r"\b(play|please|song|music|track|the|a|on|of|any|instead|this|one)\b", "", t).strip()
        return music_tool.play_song(query or "lofi")

    if any(w in t for w in ("pause", "resume", "stop")) and any(w in t for w in ("music", "song", "spotify", "vlc")):
        print("[ROUTER] -> Music control")
        return music_tool.pause()

    # ---- VLC ----
    if any(w in t for w in ("vlc", "video", "movie")):
        print("[ROUTER] -> VLC")
        if any(w in t for w in ("pause", "stop")):
            return vlc_tool.pause()
        movies = Path.home() / "Movies"
        if movies.is_dir():
            for f in movies.rglob("*"):
                if f.is_file() and f.suffix.lower() in {".mp4", ".mkv", ".avi", ".mov", ".webm"}:
                    if any(word in f.name.lower() for word in t.split()):
                        return vlc_tool.play_video(str(f))
        return "I couldn't find a matching video in your Movies folder."

    # ---- Create file ----
    if any(w in t for w in ("create file", "create a file", "make file", "make a file", "new file")):
        print("[ROUTER] -> Create file")
        fname = None
        for w in text.split():
            w_clean = w.strip('.,!?"\'')
            if "." in w_clean and len(w_clean.split(".")[-1]) in (2, 3, 4):
                fname = w_clean
                break
        if not fname:
            return "What should I name the file? Say 'create file notes.txt'."
        target = Path.home() / "Documents" / fname
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("", encoding="utf-8")
        SESSION["last_file"] = target
        print(f"[ROUTER] created and stored: {target}")
        # Open it immediately
        _open_path(target)
        return f"Created and opened {target}."

    # ---- Generate code ----
    if any(w in t for w in ("write a python", "write python", "write code", "write a program", "code for")):
        print("[ROUTER] -> Generate code")
        topic = t
        for prefix in ("write a python program for", "write a python program to",
                       "write python code for", "write code for", "write a program for",
                       "code for"):
            if prefix in topic:
                topic = topic.split(prefix, 1)[1].strip()
                break
        if not topic:
            return "What should the program do?"
        code = ask_ollama(
            f"Write clean Python 3 code for: {topic}. "
            f"Return ONLY the code, no explanation, no markdown fences."
        )
        safe_name = re.sub(r"[^a-z0-9_]+", "_", topic.lower())[:30] or "generated"
        target = Path.home() / "Documents" / f"{safe_name}.py"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code, encoding="utf-8")
        SESSION["last_file"] = target
        _open_path(target)
        return f"Saved and opened {target}."

    # ---- "Open that file" (uses session memory) ----
    if any(w in t for w in ("that file", "this file", "the file")) and SESSION["last_file"]:
        print(f"[ROUTER] -> Open last file: {SESSION['last_file']}")
        _open_path(SESSION["last_file"])
        return f"Opening {SESSION['last_file'].name}."

    # ---- Open website (Instagram, YouTube, etc.) ----
    if any(w in t for w in ("open", "go to", "launch")) and any(
        site in t for site in web_tool.SITE_ALIASES.keys()
    ):
        site_name = next(site for site in web_tool.SITE_ALIASES if site in t)
        print(f"[ROUTER] -> Open website: {site_name}")
        return web_tool.open_site(site_name)

    # ---- Open folders ----
    if any(w in t for w in ("open", "show", "launch", "go to")):
        print("[ROUTER] -> Open folder/file")
        folder_aliases = {
            "downloads": Path.home() / "Downloads",
            "documents": Path.home() / "Documents",
            "desktop": Path.home() / "Desktop",
            "pictures": Path.home() / "Pictures",
            "photos": Path.home() / "Pictures",
            "music": Path.home() / "Music",
            "videos": Path.home() / "Videos",
            "movies": Path.home() / "Videos",
        }
        for alias, folder_path in folder_aliases.items():
            if alias in t:
                print(f"[ROUTER] matched folder alias: {alias}")
                if folder_path.is_dir():
                    _open_path(folder_path)
                    return f"Opened {alias}."
                return f"{alias} folder not found."

        words = [w for w in re.findall(r"[a-z0-9]+", t) if w not in
                 ("open", "show", "launch", "the", "a", "my", "file", "go", "to", "in", "that", "this")]
        if words:
            target_name = " ".join(words)
            print(f"[ROUTER] searching files for: '{target_name}'")
            hits = _search_files(target_name)
            if hits:
                _open_path(hits[0])
                SESSION["last_file"] = hits[0]
                return f"Opening {hits[0].name}."

        for p in text.split():
            expanded = os.path.expanduser(p.strip('.,!?"\''))
            if os.path.exists(expanded):
                _open_path(Path(expanded))
                return f"Opened {expanded}."

        print("[ROUTER] no match found")
        return "I heard 'open' but didn't find that folder or file."

    # ---- Fallback ----
    print("[ROUTER] -> Fallback to Ollama chat")
    return ask_ollama(text)


def voice_loop():
    speak("Jarvis online. Mikasa is here.")
    while True:
        user_text = listen()
        print(f"[HEARD] '{user_text}'")
        if not user_text:
            continue
        try:
            reply = intent_router(user_text)
            if reply == EXIT_SIGNAL:
                speak("Goodbye.")
                break
            speak(reply)
        except Exception as e:
            print(f"[ERROR] {e}")
            speak(f"Something went wrong: {e}")


def main():
    print("[MAIN] creating QApplication")
    app = QApplication(sys.argv)
    pet = MikasaPet()
    pet.show()
    print("[MAIN] warming up STT worker...")
    from voice_core import _get_stt
    _get_stt()
    threading.Thread(target=voice_loop, daemon=True).start()
    print("[MAIN] voice thread started, entering Qt event loop")
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()