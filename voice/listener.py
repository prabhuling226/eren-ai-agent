import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel


class VoiceListener:
    def __init__(self, model_size="base", sample_rate=16000, duration=5):
        print("🧠 Loading speech-to-text model...")
        self.model = WhisperModel(model_size, device="cpu", compute_type="int8")
        self.sample_rate = sample_rate
        self.duration = duration
        print("✅ STT ready.")

    def record_and_transcribe(self, duration=None) -> str:
        dur = duration or self.duration
        print(f"\n🎤 Listening {dur}s...")
        audio = sd.rec(int(dur * self.sample_rate), samplerate=self.sample_rate,
                       channels=1, dtype="float32")
        sd.wait()
        audio = audio.flatten()
        if np.abs(audio).mean() < 0.001:
            return ""
        segments, _ = self.model.transcribe(audio, beam_size=5, language="en")
        return " ".join(seg.text.strip() for seg in segments).strip()