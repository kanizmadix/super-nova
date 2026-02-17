#!/usr/bin/env bash
set -e

echo "🚀 Setting up Nova..."

# --- Python check ---
if ! command -v python3 &>/dev/null; then
    echo "❌ python3 not found. Install Python 3.10+ first."
    exit 1
fi
PY_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "🐍 Python ${PY_VERSION}"

# --- portaudio (sounddevice dep) ---
if [[ "$(uname)" == "Darwin" ]]; then
    if command -v brew &>/dev/null; then
        if ! brew list portaudio &>/dev/null; then
            echo "📦 Installing portaudio (via Homebrew)..."
            brew install portaudio
        else
            echo "✅ portaudio already installed."
        fi
    else
        echo "⚠️  Homebrew not found. Please install portaudio manually:"
        echo "    https://www.portaudio.com/"
    fi
fi

# --- venv ---
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}"

if [[ ! -d ".venv" ]]; then
    echo "📦 Creating virtualenv .venv ..."
    python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

# --- pip deps ---
echo "📦 Upgrading pip..."
pip install --upgrade pip

echo "📦 Installing requirements..."
pip install -r requirements.txt

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next:"
echo "  source .venv/bin/activate"
echo "  python quickstart.py     # verify everything works"
echo "  python nova.py           # start the voice assistant"
