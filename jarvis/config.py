"""Configuración de Jarvis, leída de variables de entorno o de un archivo .env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Carpeta donde Jarvis guarda notas y datos en cada PC.
DATA_DIR = Path.home() / ".jarvis"
REPO_DIR = Path(__file__).resolve().parent.parent


def _load_env() -> None:
    # Prioridad: variables ya definidas > .env del repo > ~/.jarvis/.env
    load_dotenv(REPO_DIR / ".env")
    load_dotenv(DATA_DIR / ".env")


@dataclass
class Config:
    model: str
    effort: str
    user_name: str
    tts: str
    voice: str
    whisper_model: str
    language: str
    wake_threshold: float

    @classmethod
    def load(cls) -> "Config":
        _load_env()
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        return cls(
            model=os.getenv("JARVIS_MODEL", "claude-opus-5-5"),
            effort=os.getenv("JARVIS_EFFORT", "low"),
            user_name=os.getenv("JARVIS_USER_NAME", "señor"),
            tts=os.getenv("JARVIS_TTS", "edge"),
            voice=os.getenv("JARVIS_VOICE", "es-MX-JorgeNeural"),
            whisper_model=os.getenv("JARVIS_WHISPER_MODEL", "small"),
            language=os.getenv("JARVIS_LANGUAGE", "es"),
            wake_threshold=float(os.getenv("JARVIS_WAKE_THRESHOLD", "0.5")),
        )
