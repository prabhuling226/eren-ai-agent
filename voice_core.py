import os
import sys
import json
import struct
import subprocess
import platform
import time
import numpy as np
import sounddevice as sd
from langchain_ollama import ChatOllama

# =========================================================================
# STT: persistent subprocess worker
# =========================================================================

_STT_WORKER = os.path.join(os.path.dirname(__file__), "_stt_worker.py")

_WORKER_CODE = r'''
import sys, json, struct, numpy as np
from faster_whisper import WhisperModel

model = WhisperModel("small", device="cpu", compute_type="int8")
sys.stdout.write(json.dumps({"ready": True}) + "\n")
sys.stdout.flush()

while True:
    header = sys.stdin.buffer.read(4)
    if not header or len(header) < 4:
        break
    length = struct.unpack(">I", header)[0]
    audio = np.frombuffer(sys.stdin.buffer.read(length), dtype="float32")
    if np.abs(audio).mean() < 0.0005:
        sys.stdout.write(json.dumps({"text": ""}) + "\n")
        sys.stdout.flush()
        continue
    segments, _ = model.transcribe(audio, beam_size=5, language="en", vad_filter=True)
    text = " ".join(seg.text.strip() for seg in segments).strip()
    sys.stdout.write(json.dumps({"text": text}) + "\n")
    sys.stdout.flush()
'''

with open(_STT_WORKER, "w", encoding="utf-8") as f:
    f.write(_WORKER_CODE)


class STTWorker:
    def __init__(self):
        self.proc = subprocess.Popen(
            [sys.executable, _STT_WORKER],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0,
        )
        line = self.proc.stdout.readline()
        try:
            ok = json.loads(line).get("ready", False)
        except Exception:
            ok = False
        print(f"[STT] Worker loaded: {'yes' if ok else 'FAILED'}")

    def transcribe(self, audio: np.ndarray) -> str:
        data = audio.astype("float32").tobytes()
        try:
            self.proc.stdin.write(struct.pack(">I", len(data)))
            self.proc.stdin.write(data)
            self.proc.stdin.flush()
            line = self.proc.stdout.readline()
            if not line:
                return ""
            return json.loads(line).get("text", "")
        except Exception as e:
            print(f"[STT] pipe error: {e}")
            return ""

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.terminate()
        except Exception:
            pass


_stt = None

def _get_stt() -> STTWorker:
    global _stt
    if _stt is None:
        print("[STT] Spawning persistent worker (one-time load ~10s)...")
        _stt = STTWorker()
    return _stt


# =========================================================================
# LLM
# =========================================================================

_LLM_MODEL = "qwen2.5:3b"

try:
    _llm = ChatOllama(model=_LLM_MODEL, temperature=0.2, num_predict=120, keep_alive="30m")
except TypeError:
    _llm = ChatOllama(model=_LLM_MODEL, temperature=0.2)


# =========================================================================
# TTS
# =========================================================================

_piper_voice = None
_voices_dir = os.path.join(os.path.dirname(__file__), "voices")
_model_path = os.path.join(_voices_dir, "en_US-lessac-medium.onnx")
if os.path.exists(_model_path):
    try:
        from piper import PiperVoice
        _piper_voice = PiperVoice.load(_model_path)
        print("[TTS] Piper ready.")
    except Exception as e:
        print(f"[TTS] Piper load failed ({e}), using system TTS.")
else:
    print("[TTS] No Piper model -- using system TTS.")


# =========================================================================
# Bubble callback
# =========================================================================

_bubble_callback = None

def set_bubble_callback(fn):
    global _bubble_callback
    _bubble_callback = fn


# =========================================================================
# VAD recording
# =========================================================================

SAMPLE_RATE = 16000
CHUNK_MS = 100
CHUNK_SIZE = SAMPLE_RATE * CHUNK_MS // 1000

def listen(max_seconds=10, silence_seconds=0.8, threshold=0.015):
    print(f"\n[MIC] Listening (up to {max_seconds}s)...")
    chunks = []
    silent_chunks = 0
    speech_started = False
    silence_needed = int(silence_seconds * 1000 / CHUNK_MS)
    max_chunks = int(max_seconds * 1000 / CHUNK_MS)

    start = time.time()
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32") as stream:
        for _ in range(max_chunks):
            chunk, _ = stream.read(CHUNK_SIZE)
            chunk = chunk.flatten()
            rms = float(np.sqrt(np.mean(chunk ** 2)))

            if rms > threshold:
                speech_started = True
                silent_chunks = 0
                chunks.append(chunk)
            elif speech_started:
                silent_chunks += 1
                chunks.append(chunk)
                if silent_chunks >= silence_needed:
                    break

    if not chunks:
        print("[MIC] no speech detected")
        return ""

    duration = time.time() - start
    audio = np.concatenate(chunks)
    print(f"[MIC] captured {duration:.1f}s of audio")

    if np.abs(audio).mean() < 0.0005:
        return ""

    return _get_stt().transcribe(audio)


# =========================================================================
# TTS helpers
# =========================================================================

def _system_speak(text):
    system = platform.system()
    if system == "Windows":
        safe = text.replace("'", "''")
        ps = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.Speak('{safe}')"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
    elif system == "Darwin":
        subprocess.run(["say", text.replace('"', '\\"')], capture_output=True)
    else:
        for cmd in (["espeak", text], ["spd-say", text]):
            try:
                subprocess.run(cmd, capture_output=True, check=True)
                return
            except (FileNotFoundError, subprocess.CalledProcessError):
                continue


def speak(text):
    if not text or not text.strip():
        return
    print(f"Jarvis: {text}")
    if _bubble_callback:
        _bubble_callback(text)
    if _piper_voice:
        try:
            chunks = []
            for chunk in _piper_voice.synthesize(text):
                chunks.append(np.frombuffer(chunk.audio_int16_bytes, dtype=np.int16))
            if chunks:
                sd.play(np.concatenate(chunks), samplerate=_piper_voice.config.sample_rate)
                sd.wait()
                return
        except Exception as e:
            print(f"[Piper error] {e}; falling back.")
    _system_speak(text)


def ask_ollama(user_text, persona="Mikasa from Attack on Titan"):
    prompt = (
        f"You are {persona}, a personal AI assistant on the user's laptop. "
        f"Stay in character. Reply in one or two short, natural sentences. "
        f"User says: {user_text}"
    )
    try:
        return _llm.invoke(prompt).content
    except Exception as e:
        return f"LLM error: {e}"