import os
import io
import json
import queue
import time
import threading
from collections import deque
from typing import Optional
import sounddevice as sd
import soundfile as sf
import numpy as np
from vosk import Model, KaldiRecognizer
from openai import OpenAI

# ======== CONFIG =========
SAMPLE_RATE = 16000
BLOCK_SIZE = 8000
CHANNELS = 1
MODEL_PATH = "models/vosk-model-small-ru-0.22"

# Wake word settings
WAKE_WORDS = ["привет", "слушай", "алиса", "ассистент"]  # Add your wake words here
BUFFER_DURATION = 3.0  # seconds of audio buffer for wake word detection
COMMAND_TIMEOUT = 5.0  # seconds to wait for command after wake word

# OpenAI
OPENAI_VOICE = os.getenv("OPENAI_VOICE", "alloy")
# =========================

client = OpenAI()


class VoiceAssistant:
    def __init__(self):
        self.model = None
        self.recognizer = None
        self.audio_queue = queue.Queue()
        self.audio_buffer = deque(maxlen=int(BUFFER_DURATION * SAMPLE_RATE))
        self.listening_for_command = False
        self.command_audio = []
        self.command_start_time = None
        self.running = False

    def initialize_vosk(self):
        """Initialize Vosk model and recognizer."""
        if not os.path.exists(MODEL_PATH):
            raise RuntimeError(f"Vosk model not found: {MODEL_PATH}")

        print("Loading Vosk model...")
        self.model = Model(MODEL_PATH)
        self.recognizer = KaldiRecognizer(self.model, SAMPLE_RATE)
        print("Vosk model loaded successfully")

    def audio_callback(self, indata, frames, time, status):
        """Callback for audio input stream."""
        if status:
            print(f"Audio status: {status}")

        # Convert CFFI buffer to numpy array first, then flatten
        audio_data = np.frombuffer(indata, dtype=np.int16).copy()
        self.audio_queue.put(audio_data.tobytes())

        # Add to circular buffer for wake word detection
        for sample in audio_data:
            self.audio_buffer.append(sample)

    def detect_wake_word(self, audio_bytes: bytes) -> bool:
        """Check if wake word is present in audio using Vosk."""
        try:
            if self.recognizer.AcceptWaveform(audio_bytes):
                result = json.loads(self.recognizer.Result())
                text = result.get("text", "").lower()

                for wake_word in WAKE_WORDS:
                    if wake_word in text:
                        print(f"Wake word detected: '{wake_word}' in '{text}'")
                        return True
        except Exception as e:
            print(f"Wake word detection error: {e}")

        return False

    def transcribe_with_openai(self, audio_data: np.ndarray) -> str:
        """Send audio to OpenAI Whisper for transcription."""
        try:
            from pydub import AudioSegment

            # Convert numpy array to AudioSegment
            # First normalize to int16 range if needed
            if audio_data.dtype != np.int16:
                audio_int16 = (audio_data * 32767).astype(np.int16)
            else:
                audio_int16 = audio_data

            # Create AudioSegment from raw audio data
            audio_segment = AudioSegment(
                audio_int16.tobytes(),
                frame_rate=SAMPLE_RATE,
                sample_width=2,  # 2 bytes for int16
                channels=1
            )

            # Export to MP3 in memory
            buffer = io.BytesIO()
            audio_segment.export(buffer, format="mp3", bitrate="64k")
            buffer.seek(0)
            buffer.name = "audio.mp3"

            print("Sending audio to OpenAI Whisper...")
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=buffer,
                response_format="text"
            )

            return transcript.strip()
        except Exception as e:
            print(f"OpenAI transcription error: {e}")
            return ""

    def process_command(self, command_text: str):
        """Process the recognized command."""
        if not command_text:
            self.speak("Извините, я не расслышал команду.")
            return

        print(f"Processing command: {command_text}")

        # Here you can add your command processing logic
        # For now, just echo back the command
        response = f"Вы сказали: {command_text}"
        self.speak(response)

    def speak(self, text: str, voice: str = OPENAI_VOICE, filename: str = "out.mp3"):
        """Generate speech via OpenAI and play it."""
        print(f"Speaking: {text}")
        try:
            resp = client.audio.speech.create(
                model="tts-1",
                voice=voice,
                input=text,
            )

            # Save to file
            with open(filename, "wb") as f:
                f.write(resp.read())

            # Play audio
            data, sr = sf.read(filename, dtype="float32")
            sd.play(data, sr)
            sd.wait()
        except Exception as e:
            print(f"Speech synthesis error: {e}")

    def process_audio_stream(self):
        """Main audio processing loop."""
        while self.running:
            try:
                # Get audio data from queue with timeout
                audio_data = self.audio_queue.get(timeout=0.1)

                if not self.listening_for_command:
                    # Check for wake word using buffered audio
                    buffer_audio = np.array(list(self.audio_buffer), dtype=np.int16)
                    if len(buffer_audio) > SAMPLE_RATE:  # At least 1 second of audio
                        buffer_bytes = buffer_audio.tobytes()

                        if self.detect_wake_word(buffer_bytes):
                            print("Wake word detected! Listening for command...")
                            self.listening_for_command = True
                            self.command_audio = []
                            self.command_start_time = time.time()
                            # Reset recognizer for command detection
                            self.recognizer = KaldiRecognizer(self.model, SAMPLE_RATE)
                else:
                    # Collect audio for command
                    self.command_audio.append(audio_data)

                    # Check timeout
                    if time.time() - self.command_start_time > COMMAND_TIMEOUT:
                        print("Command timeout, processing collected audio...")
                        self.process_collected_command()
                        self.listening_for_command = False

                    # Check if we have enough audio or detected end of speech
                    if len(self.command_audio) > 10:  # Some minimum amount
                        # Convert collected audio to numpy array
                        command_bytes = b''.join(self.command_audio)
                        command_array = np.frombuffer(command_bytes, dtype=np.int16)

                        # Simple voice activity detection (very basic)
                        recent_audio = command_array[-SAMPLE_RATE//2:]  # Last 0.5 seconds
                        if len(recent_audio) > 0 and np.max(np.abs(recent_audio)) < 1000:  # Silence threshold
                            print("Silence detected, processing command...")
                            self.process_collected_command()
                            self.listening_for_command = False

            except queue.Empty:
                continue
            except Exception as e:
                print(f"Audio processing error: {e}")

    def process_collected_command(self):
        """Process the collected command audio."""
        if not self.command_audio:
            return

        try:
            # Convert collected audio to numpy array
            command_bytes = b''.join(self.command_audio)
            command_array = np.frombuffer(command_bytes, dtype=np.int16)

            # Send to OpenAI for better transcription
            command_text = self.transcribe_with_openai(command_array)

            if command_text:
                self.process_command(command_text)
            else:
                print("No command recognized")

        except Exception as e:
            print(f"Command processing error: {e}")

    def start(self):
        """Start the voice assistant."""
        print("Initializing voice assistant...")

        try:
            self.initialize_vosk()
            self.running = True

            # Start audio processing thread
            processing_thread = threading.Thread(target=self.process_audio_stream)
            processing_thread.daemon = True
            processing_thread.start()

            print(f"Voice assistant started. Say one of: {', '.join(WAKE_WORDS)}")
            print("Press Ctrl+C to stop.")

            # Start audio input stream
            with sd.RawInputStream(
                samplerate=SAMPLE_RATE,
                blocksize=BLOCK_SIZE,
                dtype="int16",
                channels=CHANNELS,
                callback=self.audio_callback,
            ):
                while self.running:
                    time.sleep(0.1)

        except KeyboardInterrupt:
            print("\nStopping voice assistant...")
            self.running = False
        except Exception as e:
            print(f"Error starting voice assistant: {e}")
            self.running = False


def main():
    assistant = VoiceAssistant()
    assistant.start()


if __name__ == "__main__":
    main()
