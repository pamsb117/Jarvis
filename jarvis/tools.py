"""Herramientas que Jarvis puede usar en tu PC.

Para añadir una nueva: escribe una función y regístrala con @tool, dando su
descripción y el esquema JSON de sus parámetros. Claude decide cuándo usarla.
"""

from __future__ import annotations

import datetime as dt
import platform
import re
import shutil
import subprocess
import sys
import threading
import webbrowser
from typing import Any, Callable

import psutil

from .config import DATA_DIR

NOTES_FILE = DATA_DIR / "notas.md"

_REGISTRY: dict[str, tuple[Callable[..., str], dict[str, Any]]] = {}

# Función para avisar en voz alta (la asigna main.py, p. ej. para temporizadores).
notify: Callable[[str], None] = print


def tool(name: str, description: str, properties: dict | None = None, required: list[str] | None = None):
    def decorator(fn: Callable[..., str]):
        _REGISTRY[name] = (
            fn,
            {
                "name": name,
                "description": description,
                "strict": True,
                "input_schema": {
                    "type": "object",
                    "properties": properties or {},
                    "required": required or [],
                    "additionalProperties": False,
                },
            },
        )
        return fn

    return decorator


def definitions() -> list[dict[str, Any]]:
    return [schema for _, schema in _REGISTRY.values()]


def run(name: str, args: dict[str, Any]) -> tuple[str, bool]:
    """Ejecuta una herramienta. Devuelve (resultado, es_error)."""
    if name not in _REGISTRY:
        return f"Herramienta desconocida: {name}", True
    fn, _ = _REGISTRY[name]
    try:
        return fn(**args), False
    except Exception as e:  # el error vuelve a Claude para que lo explique
        return f"Error: {e}", True


# --------------------------------------------------------------------------- #
# Herramientas
# --------------------------------------------------------------------------- #

@tool("fecha_hora", "Devuelve la fecha y hora actuales del PC.")
def fecha_hora() -> str:
    now = dt.datetime.now()
    return f"{_DIAS[now.weekday()]} {now.day} de {_MESES[now.month - 1]} de {now.year}, {now:%H:%M}"


_DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
          "septiembre", "octubre", "noviembre", "diciembre"]


@tool(
    "abrir_web",
    "Abre una página web en el navegador predeterminado.",
    {"url": {"type": "string", "description": "URL completa, p. ej. https://youtube.com"}},
    ["url"],
)
def abrir_web(url: str) -> str:
    if not re.match(r"^https?://", url):
        url = "https://" + url
    webbrowser.open(url)
    return f"Abierto {url}"


@tool(
    "abrir_aplicacion",
    "Abre una aplicación instalada en el PC por su nombre (p. ej. 'notepad', 'Spotify', 'calc').",
    {"nombre": {"type": "string", "description": "Nombre de la aplicación"}},
    ["nombre"],
)
def abrir_aplicacion(nombre: str) -> str:
    if re.search(r"[&|<>^;`$\"]", nombre):
        raise ValueError("Nombre de aplicación no válido")
    system = platform.system()
    if system == "Windows":
        subprocess.Popen(["cmd", "/c", "start", "", nombre])
    elif system == "Darwin":
        subprocess.run(["open", "-a", nombre], check=True)
    else:
        exe = shutil.which(nombre) or shutil.which(nombre.lower())
        if not exe:
            raise FileNotFoundError(f"No encuentro '{nombre}'")
        subprocess.Popen([exe], start_new_session=True)
    return f"Abriendo {nombre}"


@tool("estado_sistema", "Uso de CPU, memoria, disco y batería del PC.")
def estado_sistema() -> str:
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("C:\\" if sys.platform == "win32" else "/")
    parts = [
        f"Sistema: {platform.system()} {platform.release()} ({platform.node()})",
        f"CPU: {psutil.cpu_percent(interval=0.5)}%",
        f"RAM: {mem.percent}% usada de {mem.total / 1e9:.1f} GB",
        f"Disco: {disk.percent}% usado, {disk.free / 1e9:.0f} GB libres",
    ]
    battery = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
    if battery:
        parts.append(f"Batería: {battery.percent:.0f}% ({'cargando' if battery.power_plugged else 'descargando'})")
    return "\n".join(parts)


@tool(
    "guardar_nota",
    "Guarda una nota o recordatorio permanente que el usuario pide recordar.",
    {"texto": {"type": "string"}},
    ["texto"],
)
def guardar_nota(texto: str) -> str:
    NOTES_FILE.parent.mkdir(parents=True, exist_ok=True)
    with NOTES_FILE.open("a", encoding="utf-8") as f:
        f.write(f"- [{dt.datetime.now():%Y-%m-%d %H:%M}] {texto}\n")
    return "Nota guardada"


@tool("leer_notas", "Lee las notas guardadas por el usuario.")
def leer_notas() -> str:
    if not NOTES_FILE.exists():
        return "No hay notas guardadas."
    return NOTES_FILE.read_text(encoding="utf-8")[-4000:]


@tool(
    "temporizador",
    "Pone un temporizador; cuando termina, Jarvis avisa en voz alta con el mensaje.",
    {
        "segundos": {"type": "integer", "description": "Duración en segundos"},
        "mensaje": {"type": "string", "description": "Qué decir al terminar"},
    },
    ["segundos", "mensaje"],
)
def temporizador(segundos: int, mensaje: str) -> str:
    if segundos <= 0:
        raise ValueError("La duración debe ser positiva")
    t = threading.Timer(segundos, lambda: notify(mensaje))
    t.daemon = True
    t.start()
    return f"Temporizador de {segundos} s activado"
