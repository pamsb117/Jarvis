"""El cerebro de Jarvis: una conversación con Claude que puede usar herramientas."""

from __future__ import annotations

import time

import anthropic

from . import tools
from .config import Config

SYSTEM_PROMPT = """Eres JARVIS, el asistente personal de voz de {user}, inspirado en el \
mayordomo digital de las películas: educado, eficiente, con un toque de humor británico seco.

Tus respuestas se leen en voz alta, así que:
- Responde en español, de forma breve y natural (1-3 frases salvo que te pidan detalle).
- No uses markdown, listas, emojis ni URLs largas; escribe como se habla.
- Dirígete al usuario como "{user}" de vez en cuando, sin abusar.

Puedes actuar en el PC con tus herramientas (abrir apps y webs, notas, temporizadores, \
estado del sistema) y buscar en internet información actual. Úsalas cuando ayuden; \
si algo no se puede hacer, dilo con claridad en vez de inventar."""

# Tras este tiempo sin hablar, Jarvis empieza una conversación nueva.
IDLE_RESET_SECONDS = 15 * 60
MAX_TOOL_ROUNDS = 8


class Brain:
    def __init__(self, config: Config):
        self.config = config
        self.client = anthropic.Anthropic()
        self.system = SYSTEM_PROMPT.format(user=config.user_name)
        self.tools = tools.definitions() + [
            {"type": "web_search_20260318", "name": "web_search", "max_uses": 3},
        ]
        self.messages: list = []
        self.last_turn = 0.0

    def reset(self) -> None:
        self.messages = []

    def _call(self):
        return self.client.beta.messages.create(
            model=self.config.model,
            max_tokens=4096,
            system=self.system,
            tools=self.tools,
            messages=self.messages,
            output_config={"effort": self.config.effort},
            cache_control={"type": "ephemeral"},
            # Si el modelo rechaza algo por política, la API reintenta con otro modelo.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )

    def ask(self, text: str) -> str:
        if time.time() - self.last_turn > IDLE_RESET_SECONDS:
            self.reset()
        self.last_turn = time.time()

        start = len(self.messages)
        self.messages.append({"role": "user", "content": text})
        try:
            return self._loop(start)
        except anthropic.AuthenticationError:
            self.messages = self.messages[:start]
            return "No tengo credenciales válidas para Claude. Revisa tu clave en el archivo .env."
        except anthropic.RateLimitError:
            self.messages = self.messages[:start]
            return "Estoy recibiendo demasiadas peticiones. Inténtalo en un momento."
        except anthropic.APIConnectionError:
            self.messages = self.messages[:start]
            return "No consigo conectarme a internet."
        except anthropic.APIStatusError as e:
            self.messages = self.messages[:start]
            return f"Ha fallado la petición a Claude, código {e.status_code}."

    def _loop(self, start: int) -> str:
        for _ in range(MAX_TOOL_ROUNDS):
            response = self._call()

            if response.stop_reason == "refusal":
                # Quitamos este turno para que la conversación siga siendo válida.
                self.messages = self.messages[:start]
                return "Lo siento, con eso no puedo ayudarte."

            # Se guarda el contenido completo (incluido el razonamiento) tal cual.
            self.messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "pause_turn":
                continue  # la búsqueda web necesita otra vuelta

            tool_uses = [b for b in response.content if b.type == "tool_use"]
            if response.stop_reason != "tool_use" or not tool_uses:
                return _text_of(response) or "Hecho."

            results = []
            for block in tool_uses:
                output, is_error = tools.run(block.name, block.input)
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": output,
                    "is_error": is_error,
                })
            self.messages.append({"role": "user", "content": results})

        self.messages = self.messages[:start]
        return "Me he liado con demasiados pasos. ¿Puedes pedírmelo de otra forma?"


def _text_of(response) -> str:
    return " ".join(b.text for b in response.content if b.type == "text").strip()
