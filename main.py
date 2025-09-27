import os
import json
import queue
import sounddevice as sd
import soundfile as sf
from vosk import Model, KaldiRecognizer
from openai import OpenAI

# ======== CONFIG =========
SAMPLE_RATE = 16000
BLOCK_SIZE = 8000
CHANNELS = 1
RECORD_SECONDS = 5
MODEL_PATH = "models/vosk-model-small-ru-0.22"

# OpenAI
OPENAI_VOICE = os.getenv("OPENAI_VOICE", "alloy")
# =========================

client = OpenAI()


def record_audio(seconds: int, samplerate: int, channels: int) -> bytes:
    """Record PCM audio from default microphone and return as bytes."""
    print(f"Recording {seconds} seconds...")
    q = queue.Queue()

    def callback(indata, frames, time, status):
        if status:
            print(status, flush=True)
        q.put(bytes(indata))

    audio_bytes = b""
    with sd.RawInputStream(
        samplerate=samplerate,
        blocksize=BLOCK_SIZE,
        dtype="int16",
        channels=channels,
        callback=callback,
    ):
        blocks = int(seconds * samplerate / BLOCK_SIZE)
        for _ in range(blocks):
            audio_bytes += q.get()
    return audio_bytes


def transcribe(audio_bytes: bytes, model_path: str) -> str:
    """Run offline ASR with Vosk and return transcript string."""
    if not os.path.exists(model_path):
        raise RuntimeError(f"Vosk model not found: {model_path}")

    model = Model(model_path)
    rec = KaldiRecognizer(model, SAMPLE_RATE)
    rec.AcceptWaveform(audio_bytes)
    result = json.loads(rec.FinalResult())
    return result.get("text", "")


def speak(text: str, voice: str = OPENAI_VOICE, filename: str = "out.mp3"):
    """Generate speech via OpenAI gpt-4o-mini-tts and play it."""
    print(f"Generating speech with gpt-4o-mini-tts ({voice})...")
    resp = client.audio.speech.create(
        model="gpt-4o-mini-tts",
        voice=voice,
        input=text,
    )
    # Save to file
    with open(filename, "wb") as f:
        f.write(resp.read())
    # Play (soundfile + sounddevice)
    data, sr = sf.read(filename, dtype="float32")
    sd.play(data, sr)
    sd.wait()


def main():
    # audio = record_audio(RECORD_SECONDS, SAMPLE_RATE, CHANNELS)
    #
    # try:
    #     transcript = transcribe(audio, MODEL_PATH)
    # except Exception as e:
    #     print("ASR error:", e)
    #     transcript = ""
    # print("Recognized:", transcript)

    speak("Привет, это тест голоса через gpt-4o-mini-tts.")


if __name__ == "__main__":
    main()
