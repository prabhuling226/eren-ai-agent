import queue
import threading
import numpy as np
import sounddevice as sd
from etm_tts import TTS


class VoiceSpeaker:
    def __init__(self):
        self._queue = queue.Queue()
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    def _worker(self):
        tts = TTS()  # cross-platform ONNX, ~150 MB model fetched once[reference:1]
        while True:
            text = self._queue.get()
            if text is None:
                break
            try:
                for chunk in tts.stream(text):
                    sd.play(np.asarray(chunk, dtype="float32"), samplerate=tts.sample_rate)
                    sd.wait()
            except Exception as e:
                print(f"[TTS error] {e}")

    def speak(self, text: str):
        if text and text.strip():
            self._queue.put(text.strip())

    def stop(self):
        self._queue.put(None)