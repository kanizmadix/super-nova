#!/usr/bin/env bash
set -e
echo "installing portaudio"
if [[ "$OSTYPE" == "darwin"* ]]; then
  brew install portaudio
else
  sudo apt-get install -y portaudio19-dev
fi
echo "creating venv"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
