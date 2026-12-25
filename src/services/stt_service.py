"""Speech-to-text service with multiple engine support.

Engines (in preference order):
- Whisper (local, via faster-whisper or openai-whisper)
- Moonshine (local, ultra-fast edge model)
- The computer's own dictation (LF.31: macOS listens, not this service; own_speech.py)
- Google Speech Recognition (online, via speech_recognition)

Only ONE local model is loaded at a time. Switching engine or model size
unloads the previous model first to avoid overrunning memory.
"""

import gc
import importlib.util
import threading
import logging
from enum import Enum
from typing import Optional, Callable

from src.services import own_speech

logger = logging.getLogger(__name__)

try:
    import speech_recognition as sr
    _SR_AVAILABLE = True
except ImportError:
    _SR_AVAILABLE = False


class STTEngine(str, Enum):
    AUTO = "auto"
    WHISPER_LOCAL = "whisper_local"
    MOONSHINE = "moonshine"
    COMPUTER = "computer"
    GOOGLE = "google"


def _installed(name: str) -> bool:
    """Looked for, not imported: this is asked on the window's thread, and
    importing a speech engine can take seconds."""
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _detect_best_engine() -> STTEngine:
    if _installed("faster_whisper") or _installed("whisper"):
        return STTEngine.WHISPER_LOCAL
    if _installed("moonshine"):
        return STTEngine.MOONSHINE
    if own_speech.has():
        return STTEngine.COMPUTER
    return STTEngine.GOOGLE


def engine_for(chosen: str) -> STTEngine:
    """The engine that Settings' choice comes to on this computer. "computer"
    where there is none, and a word not known here, are Auto-detect."""
    try:
        engine = STTEngine(chosen)
    except ValueError:
        engine = STTEngine.AUTO
    if engine == STTEngine.AUTO or (engine == STTEngine.COMPUTER and not own_speech.has()):
        return _detect_best_engine()
    return engine


class _Stopped(Exception):
    """Listening was stopped while the microphone was open."""


class _UntilStopped:
    """The microphone's sound, a small piece at a time, until listening is
    stopped: ``listen`` alone would hold the microphone up to 70 s more."""

    def __init__(self, stream, stop: threading.Event):
        self._stream, self._stop = stream, stop

    def read(self, size):
        if self._stop.is_set():
            raise _Stopped()
        return self._stream.read(size)

    def close(self):
        self._stream.close()


class STTService:
    """Microphone speech-to-text with single-model memory management."""

    def __init__(self):
        self._recognizer = sr.Recognizer() if _SR_AVAILABLE else None
        self._listening = False
        self._stop_event = threading.Event()      # one for each listening
        self._ending = threading.RLock()          # stopped, or finished: whichever is first
        self._thread: Optional[threading.Thread] = None

        # Engine config
        self._engine = STTEngine.AUTO
        self._whisper_model_size = "base"

        # Loaded model state — only ONE at a time
        self._loaded_model = None
        self._loaded_model_type = None
        self._loaded_model_size = None

        # Callbacks
        self.on_result: Optional[Callable[[str], None]] = None
        self.on_error: Optional[Callable[[str], None]] = None
        self.on_listening: Optional[Callable[[bool], None]] = None

        # Register cleanup on interpreter shutdown
        import atexit
        atexit.register(self.shutdown)

    @staticmethod
    def is_available() -> bool:
        return _SR_AVAILABLE

    @staticmethod
    def get_available_engines() -> list:
        engines = []
        try:
            import faster_whisper
            engines.append(("Whisper (faster-whisper)", STTEngine.WHISPER_LOCAL, True))
        except ImportError:
            try:
                import whisper
                engines.append(("Whisper (openai)", STTEngine.WHISPER_LOCAL, True))
            except ImportError:
                engines.append(("Whisper (not installed)", STTEngine.WHISPER_LOCAL, False))
        try:
            import moonshine
            engines.append(("Moonshine (edge)", STTEngine.MOONSHINE, True))
        except ImportError:
            engines.append(("Moonshine (not installed)", STTEngine.MOONSHINE, False))
        if own_speech.has():                      # LF.33: named only where the computer has it
            engines.append(("The computer's own dictation", STTEngine.COMPUTER, True))
        engines.append(("Google (online)", STTEngine.GOOGLE, _SR_AVAILABLE))
        return engines

    def set_engine(self, engine: STTEngine):
        if engine != self._engine:
            self._engine = engine
            # Unload current model if switching away from it
            if engine in (STTEngine.GOOGLE, STTEngine.COMPUTER):
                self._unload_model()

    def set_whisper_model_size(self, size: str):
        if size != self._whisper_model_size:
            old_size = self._whisper_model_size
            self._whisper_model_size = size
            # Unload if we had a different whisper model loaded
            if (self._loaded_model_type in ("faster_whisper", "whisper")
                    and self._loaded_model_size != size):
                logger.info(f"Whisper model size changed {old_size} → {size}, unloading old model")
                self._unload_model()

    def _unload_model(self):
        """Unload the current STT model to free memory."""
        if self._loaded_model is not None:
            logger.info(f"Unloading STT model: {self._loaded_model_type} ({self._loaded_model_size})")
            del self._loaded_model
            self._loaded_model = None
            self._loaded_model_type = None
            self._loaded_model_size = None
            gc.collect()

    def is_listening(self) -> bool:
        return self._listening

    def start(self):
        if not _SR_AVAILABLE:
            if self.on_error:
                self.on_error("speech_recognition not installed. Run: pip install SpeechRecognition PyAudio")
            return
        if self._listening:
            return

        self._listening = True
        self._stop_event = threading.Event()
        before = self._thread
        if self.on_listening:
            self.on_listening(True)

        self._thread = threading.Thread(target=self._listen, args=(self._stop_event, before), daemon=True)
        self._thread.start()

    def stop(self):
        """Stop listening immediately."""
        with self._ending:
            self._listening = False
            self._stop_event.set()
            if self.on_listening:
                self.on_listening(False)

    def shutdown(self):
        """Clean shutdown — stop listening and unload model."""
        self.stop()
        # Wait briefly for thread to exit
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)
        self._unload_model()

    def _listen(self, stop: threading.Event, before: Optional[threading.Thread]):
        """In its own thread. ``before`` is the listening before this one."""
        try:
            mic = sr.Microphone()
            with mic as source:
                source.stream = _UntilStopped(source.stream, stop)
                self._recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self._recognizer.listen(
                    source, timeout=10, phrase_time_limit=60
                )

            if before is not None:      # stopped while it transcribed: one model at a time
                before.join()
            if stop.is_set():
                return

            engine = self._engine
            if engine == STTEngine.AUTO:
                engine = _detect_best_engine()

            print(f"[STT] Transcribing with engine: {engine.value}")

            if engine == STTEngine.WHISPER_LOCAL:
                text = self._transcribe_whisper(audio)
            elif engine == STTEngine.MOONSHINE:
                text = self._transcribe_moonshine(audio)
            elif engine == STTEngine.COMPUTER:      # never to Google in its place
                raise RuntimeError("the computer's own dictation is not heard here")
            else:
                text = self._transcribe_google(audio)
            self._finish(stop, text=text)

        except _Stopped:
            pass
        except sr.WaitTimeoutError:
            self._finish(stop, error="No speech detected. Try again.")
        except sr.UnknownValueError:
            self._finish(stop, error="Could not understand audio. Try again.")
        except sr.RequestError as e:
            self._finish(stop, error=f"Speech recognition service error: {e}")
        except Exception as e:
            self._finish(stop, error=f"Microphone error: {e}")

    def _finish(self, stop: threading.Event, text: str = "", error: str = ""):
        """Listening has ended, and what came of it. Nothing when it was stopped."""
        with self._ending:
            if stop.is_set():
                return
            self._listening = False
            if self.on_listening:
                self.on_listening(False)
            if error and self.on_error:
                self.on_error(error)
            elif text and self.on_result:
                self.on_result(text)

    def _ensure_whisper_model(self):
        """Load the whisper model if not already loaded (or if size changed).

        Unloads any other model type first. Downloads from HuggingFace
        on first use of a given model size.
        """
        target_size = self._whisper_model_size

        # Check if we already have the right model loaded
        if (self._loaded_model is not None
                and self._loaded_model_type in ("faster_whisper", "whisper")
                and self._loaded_model_size == target_size):
            return

        # Unload any existing model first (only one model at a time)
        self._unload_model()

        # Try faster-whisper first
        try:
            from faster_whisper import WhisperModel

            logger.info(f"Loading faster-whisper model: {target_size} "
                        f"(will download from HuggingFace if not cached)")
            print(f"[STT] Loading faster-whisper '{target_size}'...")

            self._loaded_model = WhisperModel(
                target_size,
                device="auto",
                compute_type="int8"
            )
            self._loaded_model_type = "faster_whisper"
            self._loaded_model_size = target_size
            print(f"[STT] faster-whisper '{target_size}' ready")
            return
        except ImportError:
            pass

        # Try standard whisper
        try:
            import whisper

            logger.info(f"Loading whisper model: {target_size} "
                        f"(will download from OpenAI if not cached)")
            print(f"[STT] Loading whisper '{target_size}'...")

            self._loaded_model = whisper.load_model(target_size)
            self._loaded_model_type = "whisper"
            self._loaded_model_size = target_size
            print(f"[STT] whisper '{target_size}' ready")
            return
        except ImportError:
            pass

        raise RuntimeError(
            "No Whisper library installed. Run:\n"
            "  pip install faster-whisper   (recommended)\n"
            "  pip install openai-whisper   (alternative)"
        )

    def _ensure_moonshine_model(self):
        """Load the moonshine model if not already loaded."""
        if self._loaded_model_type == "moonshine" and self._loaded_model is not None:
            return

        self._unload_model()

        try:
            import moonshine
            # Moonshine doesn't need explicit loading — it loads on first transcribe
            self._loaded_model = moonshine
            self._loaded_model_type = "moonshine"
            self._loaded_model_size = "default"
            print("[STT] Moonshine ready")
        except ImportError:
            raise RuntimeError("Moonshine not installed. Run: pip install moonshine")

    def _transcribe_whisper(self, audio) -> str:
        import tempfile
        import os

        self._ensure_whisper_model()
        wav_data = audio.get_wav_data()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(wav_data)
            tmp_path = f.name

        try:
            if self._loaded_model_type == "faster_whisper":
                segments, _ = self._loaded_model.transcribe(tmp_path)
                return " ".join(seg.text for seg in segments).strip()
            else:
                # Standard whisper
                result = self._loaded_model.transcribe(tmp_path)
                return result["text"].strip()
        finally:
            os.unlink(tmp_path)

    def _transcribe_moonshine(self, audio) -> str:
        import tempfile
        import os

        self._ensure_moonshine_model()
        wav_data = audio.get_wav_data()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(wav_data)
            tmp_path = f.name

        try:
            text = self._loaded_model.transcribe(tmp_path)
            if isinstance(text, list):
                text = " ".join(text)
            return text.strip()
        finally:
            os.unlink(tmp_path)

    def _transcribe_google(self, audio) -> str:
        return self._recognizer.recognize_google(audio)


# Singleton
_stt_instance: Optional[STTService] = None


def get_stt_service() -> STTService:
    global _stt_instance
    if _stt_instance is None:
        _stt_instance = STTService()
    return _stt_instance
