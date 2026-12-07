"""El oído de Jarvis: micrófono, palabra de activación y voz a texto (Whisper)."""

from __future__ import annotations

import queue

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000
FRAME = 1280  # 80 ms, el tamaño que espera openWakeWord


class Microphone:
    """Lee el micrófono en segundo plano y entrega bloques de audio int16."""

    def __init__(self):
        self._q: queue.Queue[np.ndarray] = queue.Queue()
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE, channels=1, dtype="int16", blocksize=FRAME,
            callback=lambda data, *_: self._q.put(data[:, 0].copy()),
        )

    def __enter__(self):
        self._stream.start()
        return self

    def __exit__(self, *exc):
        self._stream.stop()
        self._stream.close()

    def read(self) -> np.ndarray:
        return self._q.get()

    def flush(self) -> None:
        """Descarta el audio acumulado (p. ej. lo que se oyó mientras Jarvis hablaba)."""
        while not self._q.empty():
            self._q.get_nowait()


class WakeWord:
    """Detecta "hey Jarvis" con openWakeWord (funciona sin internet)."""

    def __init__(self, threshold: float):
        import openwakeword
        from openwakeword.model import Model

        openwakeword.utils.download_models(["hey_jarvis"])
        self.model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
        self.threshold = threshold

    def wait(self, mic: Microphone) -> None:
        self.model.reset()
        while True:
            scores = self.model.predict(mic.read())
            if max(scores.values()) >= self.threshold:
                self.model.reset()
                return


def record_utterance(mic: Microphone, max_seconds: float = 15, silence_seconds: float = 1.2,
                     start_timeout: float = 6) -> np.ndarray | None:
    """Graba hasta que dejas de hablar. Devuelve audio float32 o None si no hablaste."""
    frames_per_sec = SAMPLE_RATE / FRAME
    # Calibra el ruido ambiente con los primeros 240 ms.
    noise = np.mean([_rms(mic.read()) for _ in range(3)])
    threshold = max(noise * 2.5, 300)

    audio, speaking, silent, waited = [], False, 0, 0
    while len(audio) < max_seconds * frames_per_sec:
        frame = mic.read()
        loud = _rms(frame) > threshold
        if not speaking:
            waited += 1
            if loud:
                speaking = True
            elif waited > start_timeout * frames_per_sec:
                return None
            else:
                audio = audio[-3:]  # conserva un poco de audio previo
        if speaking:
            silent = 0 if loud else silent + 1
            if silent > silence_seconds * frames_per_sec:
                break
        audio.append(frame)

    if not speaking:
        return None
    return np.concatenate(audio).astype(np.float32) / 32768.0


def _rms(frame: np.ndarray) -> float:
    return float(np.sqrt(np.mean(frame.astype(np.float32) ** 2)))


class Transcriber:
    """Voz a texto con faster-whisper, en local."""

    def __init__(self, model_size: str, language: str):
        from faster_whisper import WhisperModel

        self.model = WhisperModel(model_size, device="auto", compute_type="int8")
        self.language = language

    def transcribe(self, audio: np.ndarray) -> str:
        segments, _ = self.model.transcribe(audio, language=self.language, vad_filter=True)
        return " ".join(s.text.strip() for s in segments).strip()
