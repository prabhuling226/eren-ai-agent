import os
import spotipy
from spotipy.oauth2 import SpotifyOAuth

_scope = "user-modify-playback-state user-read-playback-state"
_sp = None


def _client():
    global _sp
    if _sp is not None:
        return _sp
    cid = os.getenv("SPOTIFY_CLIENT_ID")
    secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    if not cid or not secret:
        return None
    _sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
        client_id=cid,
        client_secret=secret,
        redirect_uri="http://127.0.0.1:8888/callback",
        scope=_scope,
        cache_path=os.path.join(os.path.dirname(__file__), ".spotify_cache"),
        open_browser=True,
    ))
    return _sp


def play_song(query):
    sp = _client()
    if not sp:
        return "Spotify not configured. Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET."
    try:
        results = sp.search(q=query, type='track', limit=1)
        items = results['tracks']['items']
        if not items:
            return f"Couldn't find '{query}' on Spotify."
        track = items[0]
        sp.start_playback(uris=[track['uri']])
        return f"Playing '{track['name']}' by {track['artists'][0]['name']}."
    except Exception as e:
        return f"Spotify error: {e}. Is the Spotify app open on a device?"


def pause():
    sp = _client()
    if not sp:
        return "Spotify not configured."
    try:
        sp.pause_playback()
        return "Paused."
    except Exception as e:
        return f"Spotify error: {e}"


def resume():
    sp = _client()
    if not sp:
        return "Spotify not configured."
    try:
        sp.start_playback()
        return "Resumed."
    except Exception as e:
        return f"Spotify error: {e}"