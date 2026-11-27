import yt_dlp
import vlc

_player = None

def _get_player():
    global _player
    if _player is None:
        _player = vlc.MediaPlayer()
    return _player

def play_song(query):
    query = (query or "").strip()
    if len(query) < 2 or not any(c.isalnum() for c in query):
        return "I didn't catch a song name. Say 'play <song name>'."
    ydl_opts = {
        'format': 'bestaudio/best',
        'quiet': True,
        'no_warnings': True,
        'socket_timeout': 15,
        'noplaylist': True,
    }
    try:
        print(f"[MUSIC] searching YouTube for: '{query}'")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch1:{query}", download=False)
            if not info.get('entries'):
                return f"Couldn't find '{query}' on YouTube."
            video = info['entries'][0]
            stream_url = video.get('url')
            title = video.get('title', query)
            if not stream_url:
                return f"Couldn't extract audio for '{query}'."
            player = _get_player()
            player.set_media(vlc.Media(stream_url))
            player.play()
            return f"Playing '{title}' via VLC."
    except Exception as e:
        print(f"[MUSIC] error: {e}")
        return f"YouTube error: {e}"

def pause():
    _get_player().pause()
    return "Paused."

def stop():
    _get_player().stop()
    return "Stopped."