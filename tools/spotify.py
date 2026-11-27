import yt_dlp
import vlc

_player = None

def _get_player():
    global _player
    if _player is None:
        _player = vlc.MediaPlayer()
    return _player

def play_song(query):
    """Search YouTube and play with VLC, no API key needed."""
    ydl_opts = {
        'format': 'bestaudio/best',
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Search YouTube, take the first result
            info = ydl.extract_info(f"ytsearch1:{query}", download=False)
            if not info['entries']:
                return f"Couldn't find '{query}' on YouTube."
            video = info['entries'][0]
            # Get the audio stream URL
            stream_url = video['url']
            title = video.get('title', query)
            
            # Play with VLC
            player = _get_player()
            player.set_media(vlc.Media(stream_url))
            player.play()
            return f"Playing '{title}' via VLC."
    except Exception as e:
        return f"YouTube playback error: {e}"