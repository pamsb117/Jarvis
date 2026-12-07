"""La voz de Jarvis: texto a voz con Edge TTS (natural) o la voz del sistema (offline)."""

from __future__ import annotations

import asyncio
import threading

import numpy as np
import sounddevice as sd


class Voice:
    def __init__(self, engine: str, voice: str):
        self.engine = engine
        self.voice = voice
        self._lock = threading.Lock()  # evita que dos frases se pisen (p. ej. un temporizador)

    def say(self, text: str) -> None:
        if not text:
            return
        print(f"JARVIS: {text}")
        with self._lock:
            if self.engine == "edge":
                try:
                    self._say_edge(text)
                    return
                except Exception as e:  # sin internet, etc.: usa la voz del sistema
                    print(f"(Edge TTS no disponible: {e}; uso la voz del sistema)")
            self._say_offline(text)

    def _say_edge(self, text: str) -> None:
        import edge_tts
        import miniaudio

        async def synth() -> bytes:
            data = b""
            async for chunk in edge_tts.Communicate(text, self.voice).stream():
                if chunk["type"] == "audio":
                    data += chunk["data"]
            return data

        mp3 = asyncio.run(synth())
        decoded = miniaudio.decode(mp3, output_format=miniaudio.SampleFormat.SIGNED16,
                                   nchannels=1, sample_rate=24000)
        sd.play(np.frombuffer(decoded.samples, dtype=np.int16), 24000)
        sd.wait()

    def _say_offline(self, text: str) -> None:
        import pyttsx3

        engine = pyttsx3.init()
        for v in engine.getProperty("voices"):
            langs = " ".join(str(x) for x in (getattr(v, "languages", []) or []))
            if "es" in (v.id + v.name + langs).lower():
                engine.setProperty("voice", v.id)
                break
        engine.say(text)
        engine.runAndWait()
