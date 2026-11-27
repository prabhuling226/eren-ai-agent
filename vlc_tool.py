import os
import vlc

_player = None

def _get_player():
    global _player
    if _player is None:
        _player = vlc.MediaPlayer()
    return _player

def play_video(path):
    if not os.path.isfile(path):
        return f"File not found: {path}"
    player = _get_player()
    player.set_media(vlc.Media(path))
    player.play()
    return f"Playing {os.path.basename(path)}."

def pause():
    _get_player().pause()
    return "VLC paused."

def stop():
    _get_player().stop()
    return "VLC stopped."