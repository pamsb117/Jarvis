# J.A.R.V.I.S.

Asistente personal de voz para tu PC, con **Claude** como cerebro.
Dices **"hey Jarvis"**, le hablas en español y te responde en voz alta, abre apps y webs,
busca en internet, guarda notas y pone temporizadores.

Funciona en **Windows, macOS y Linux**: instálalo en cada PC con los mismos pasos.

```
micrófono ─► "hey Jarvis" (openWakeWord, local)
          ─► voz a texto (Whisper, local)
          ─► Claude + herramientas (abrir apps, web, notas, búsqueda...)
          ─► texto a voz (Edge TTS, o voz del sistema sin internet)
```

## Instalación (en cada PC)

**Necesitas:** [Python 3.12](https://www.python.org/downloads/) (sirve de 3.10 a 3.13; las versiones más nuevas aún no son compatibles con las librerías de voz). En Windows puedes instalarlo con `winget install Python.Python.3.12` o, si usas el instalador web, marca
*"Add python.exe to PATH"*), [Git](https://git-scm.com/downloads) y un micrófono.

### 1. Descargar el repo

```bash
git clone https://github.com/pamsb117/Jarvis.git
```

```bash
cd Jarvis
```

### 2. Instalar

**Windows** (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install.ps1
```

**macOS / Linux:**

```bash
bash scripts/install.sh
```

El instalador crea un entorno aislado (`.venv`), instala todo y crea un archivo `.env`.
En Windows además pone un acceso directo **Jarvis** en el escritorio.

### 3. Conectar con Claude

Opción A, la más sencilla, sin copiar claves: instala la [CLI `ant`](https://platform.claude.com/docs)
y ejecuta:

```bash
ant auth login
```

Opción B: crea una API key en [platform.claude.com](https://platform.claude.com) → *API Keys* y
pégala en el archivo `.env`:

```
ANTHROPIC_API_KEY=sk-ant-...
```

> El `.env` **no se sube a GitHub** (está en `.gitignore`). Cada PC tiene el suyo.

### 4. Usarlo

| Comando | Qué hace |
|---|---|
| `jarvis` | Modo normal: di **"hey Jarvis"** y luego tu petición |
| `jarvis --ptt` | Pulsa Enter para hablar (si la palabra de activación falla) |
| `jarvis --texto` | Chatear escribiendo |
| `jarvis --mudo` | Sin voz, solo texto en pantalla |

Si no activaste el entorno, el comando es `.venv\Scripts\jarvis` (Windows) o `.venv/bin/jarvis`
(Mac/Linux). La primera vez descarga los modelos de voz (unos cientos de MB).

Frases especiales: **"nueva conversación"** (olvida el contexto) y **"adiós"** (apaga Jarvis).
Tras 15 minutos sin hablarle, empieza una conversación nueva solo.

## Ejemplos

- "Hey Jarvis… ¿qué tiempo hace hoy en Ciudad de México?" (busca en internet)
- "Abre Spotify" / "Abre YouTube"
- "Pon un temporizador de 10 minutos para sacar la pizza"
- "Apunta que tengo que llamar al dentista el viernes" → "¿Qué notas tengo?"
- "¿Cómo va el PC de memoria y batería?"

## Configuración (`.env`)

| Variable | Por defecto | Para qué |
|---|---|---|
| `JARVIS_MODEL` | `claude-opus-5-5` | Modelo de Claude |
| `JARVIS_EFFORT` | `low` | `low` responde más rápido, `medium`/`high` piensa más |
| `JARVIS_USER_NAME` | `señor` | Cómo te llama |
| `JARVIS_TTS` | `edge` | `edge` (voz natural, con internet) u `offline` |
| `JARVIS_VOICE` | `es-MX-JorgeNeural` | Otras: `es-ES-AlvaroNeural`, `es-MX-DaliaNeural`… |
| `JARVIS_WHISPER_MODEL` | `small` | `base` si tu PC es lento, `medium` si quieres más precisión |
| `JARVIS_WAKE_THRESHOLD` | `0.5` | Bájalo (0.3) si no te oye, súbelo (0.7) si se activa solo |

## Actualizar los dos PCs

Cuando cambies algo en un PC, súbelo con `git push`. En el otro, ejecuta:

```bash
git pull
```

Si cambiaron las dependencias, vuelve a ejecutar el instalador.

## Añadir habilidades

Las herramientas están en `jarvis/tools.py`. Para crear una nueva, escribe una función y
decórala con `@tool(...)`, indicando su descripción y sus parámetros. Claude aprende a usarla
sola. Ideas: controlar el volumen, Spotify, domótica (Home Assistant), leer tu calendario.

## Estructura

```
jarvis/
  main.py    bucle principal y modos (voz, push-to-talk, texto)
  brain.py   conversación con Claude y ejecución de herramientas
  tools.py   herramientas del PC (añade aquí las tuyas)
  ears.py    micrófono, "hey Jarvis" y Whisper
  voice.py   texto a voz
  config.py  lectura del .env
```

Las notas se guardan en `~/.jarvis/notas.md` (una por PC).

## Problemas frecuentes

- **No detecta el micrófono:** revisa que sea el micrófono predeterminado del sistema.
  En macOS, da permiso de micrófono a la Terminal.
- **"PortAudio library not found" (Linux):** `sudo apt install libportaudio2`.
- **No me oye decir "hey Jarvis":** pronúncialo en inglés ("jei yárvis"), baja
  `JARVIS_WAKE_THRESHOLD` o usa `jarvis --ptt`.
- **Coste:** cada petición usa la API de Claude (de pago por uso). Con `JARVIS_EFFORT=low` y
  respuestas cortas el gasto es bajo; puedes ponerle un límite en la consola de Claude.
