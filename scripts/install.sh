#!/usr/bin/env bash
# Instalador de JARVIS para macOS y Linux. Ejecutar desde la carpeta del repo:
#   bash scripts/install.sh
set -euo pipefail
cd "$(dirname "$0")/.."

# Las librerías de voz solo funcionan con Python 3.10 a 3.13 (3.12 es la recomendada).
PY=""
for c in python3.12 python3.11 python3.13 python3.10 python3; do
  if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(not (3,10) <= sys.version_info[:2] <= (3,13))'; then
    PY="$c"; break
  fi
done
if [[ -z "$PY" ]]; then
  echo "Necesitas Python 3.10-3.13 (las versiones más nuevas aún no son compatibles)." >&2
  echo "En macOS: brew install python@3.12   ·   En Ubuntu: sudo apt install python3.12-venv" >&2
  exit 1
fi
echo "Usando $($PY --version)"

# Linux: PortAudio es necesario para el micrófono
if [[ "$(uname)" == "Linux" ]] && ! ldconfig -p 2>/dev/null | grep -q libportaudio; then
  echo "Instalando PortAudio (pedirá tu contraseña)..."
  if command -v apt-get >/dev/null; then sudo apt-get install -y libportaudio2 espeak-ng
  elif command -v dnf >/dev/null; then sudo dnf install -y portaudio espeak-ng
  elif command -v pacman >/dev/null; then sudo pacman -S --noconfirm portaudio espeak-ng
  fi
fi

rm -rf .venv
"$PY" -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
.venv/bin/python -m pip install --no-deps openwakeword==0.6.0

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Creado .env: ábrelo y pon tu ANTHROPIC_API_KEY."
fi

echo
echo "Listo. Ejecuta: .venv/bin/jarvis   (o añade $(pwd)/.venv/bin a tu PATH)"
