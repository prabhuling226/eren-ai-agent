import sys
import os
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from voice.listener import VoiceListener
from voice.speaker import VoiceSpeaker

_listener = None
_speaker = None
_lock = threading.Lock()


def _get_voice():
    global _listener, _speaker
    if _listener is None:
        _listener = VoiceListener(model_size="base")
    if _speaker is None:
        _speaker = VoiceSpeaker()
    return _listener, _speaker


def ask_approval(description: str) -> bool:
    with _lock:  # serialize approvals so parallel steps don't collide
        listener, speaker = _get_voice()
        prompt = f"Sir, I would like to {description}. Should I proceed?"
        print(f"\n⚠️  {prompt}")
        speaker.speak(prompt)
        answer = listener.record_and_transcribe(duration=3).lower().strip()
        if answer:
            print(f"   Heard: \"{answer}\"")
            if any(w in answer for w in ("yes", "yeah", "proceed", "okay", "sure", "do it")):
                speaker.speak("Proceeding sir.")
                return True
            if any(w in answer for w in ("no", "nope", "cancel", "stop", "don't")):
                speaker.speak("Cancelled sir.")
                return False
        print("   (Didn't catch that. Type y/n.)")
        return input("   Allow? (y/n): ").strip().lower() == "y"