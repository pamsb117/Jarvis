#!/usr/bin/env bash
# Instalador de JARVIS para macOS y Linux. Ejecutar desde la carpeta del repo:
#   bash scripts/install.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v python3 >/dev/null; then
  echo "Necesitas Python 3.10 o superior." >&2; exit 1
fi

# Linux: PortAudio es necesario para el micrófono
if [[ "$(uname)" == "Linux" ]] && ! ldconfig -p 2>/dev/null | grep -q libportaudio; then
  echo "Instalando PortAudio (pedirá tu contraseña)..."
  if command -v apt-get >/dev/null; then sudo apt-get install -y libportaudio2 espeak-ng
  elif command -v dnf >/dev/null; then sudo dnf install -y portaudio espeak-ng
  elif command -v pacman >/dev/null; then sudo pacman -S --noconfirm portaudio espeak-ng
  fi
fi

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
.venv/bin/python -m pip install --no-deps openwakeword==0.6.0

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Creado .env: ábrelo y pon tu ANTHROPIC_API_KEY."
fi

echo
echo "Listo. Ejecuta: .venv/bin/jarvis   (o añade $(pwd)/.venv/bin a tu PATH)"
