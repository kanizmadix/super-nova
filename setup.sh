#!/usr/bin/env bash
set -e
echo "installing portaudio"
if [[ "$OSTYPE" == "darwin"* ]]; then
  brew install portaudio
else
  sudo apt-get install -y portaudio19-dev
fi
