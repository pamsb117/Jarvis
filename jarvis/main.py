"""Punto de entrada: `jarvis` (voz con "hey Jarvis"), `jarvis --ptt` o `jarvis --texto`."""

from __future__ import annotations

import argparse
import re

from . import tools
from .brain import Brain
from .config import Config

GOODBYE = re.compile(r"\b(adiós|adios|apágate|apagate|hasta luego|desconéctate)\b", re.I)
RESET = re.compile(r"\b(nueva conversación|olvida (esto|la conversación))\b", re.I)


def main() -> None:
    parser = argparse.ArgumentParser(description="JARVIS, tu asistente personal")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--texto", action="store_true", help="chatear escribiendo, sin micrófono")
    mode.add_argument("--ptt", action="store_true", help="pulsa Enter para hablar (sin palabra de activación)")
    parser.add_argument("--mudo", action="store_true", help="no hablar en voz alta, solo mostrar el texto")
    args = parser.parse_args()

    config = Config.load()
    brain = Brain(config)

    if args.mudo:
        say = lambda text: print(f"JARVIS: {text}")  # noqa: E731
    else:
        from .voice import Voice

        say = Voice(config.tts, config.voice).say
    tools.notify = say

    if args.texto:
        text_loop(brain, say)
    else:
        voice_loop(brain, say, config, push_to_talk=args.ptt)


def handle(brain: Brain, say, text: str) -> bool:
    """Procesa una petición. Devuelve False si hay que salir."""
    if GOODBYE.search(text):
        say("Hasta luego. Aquí estaré si me necesita.")
        return False
    if RESET.search(text):
        brain.reset()
        say("Hecho, empezamos de cero.")
        return True
    say(brain.ask(text))
    return True


def text_loop(brain: Brain, say) -> None:
    print("Modo texto. Escribe 'adiós' para salir.\n")
    while True:
        try:
            text = input("Tú: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if text and not handle(brain, say, text):
            return


def voice_loop(brain: Brain, say, config: Config, push_to_talk: bool) -> None:
    from .ears import Microphone, Transcriber, WakeWord, record_utterance

    print("Cargando reconocimiento de voz (la primera vez descarga los modelos)...")
    stt = Transcriber(config.whisper_model, config.language)
    wake = None if push_to_talk else WakeWord(config.wake_threshold)

    say(f"Sistemas en línea. A su servicio, {config.user_name}.")
    with Microphone() as mic:
        try:
            while True:
                if wake:
                    print('\nEscuchando... di "hey Jarvis"')
                    wake.wait(mic)
                else:
                    input("\nPulsa Enter y habla...")
                    mic.flush()
                print("Te escucho.")
                audio = record_utterance(mic)
                if audio is None:
                    continue
                text = stt.transcribe(audio)
                if not text:
                    continue
                print(f"Tú: {text}")
                keep_going = handle(brain, say, text)
                mic.flush()  # ignora lo que el micrófono captó mientras Jarvis hablaba
                if not keep_going:
                    return
        except KeyboardInterrupt:
            print("\nApagando.")


if __name__ == "__main__":
    main()
