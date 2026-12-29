#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
source_dir="$(pwd -P)"
base="$HOME/.local/share/docode-standalone"
bin="$HOME/.local/bin"
[ "$(id -u)" != 0 ] || { echo 'Ohne sudo installieren.' >&2; exit 1; }
install_wrapper() {
  local temporary
  temporary="$(mktemp "$base/agent-wrapper.XXXXXXXX")"
  install -m 700 agent-wrapper "$temporary"
  mv -f "$temporary" "$base/agent-wrapper"
}
if [ "$#" = 1 ] && [ "$1" = --wrapper-only ]; then
  [ -f "$base/env-path" ] && [ -f "$base/agent-wrapper" ] || { echo 'Zuerst ./install.sh ausführen.' >&2; exit 1; }
  install_wrapper
  echo 'docode aktualisiert. Laufende Server bleiben aktiv.'
  exit 0
fi
[ "$#" = 0 ] || { echo 'Aufruf: ./install.sh [--wrapper-only]' >&2; exit 1; }
[ -f .env ] && [ ! -L .env ] || { echo 'Zuerst .env.example nach .env kopieren und bearbeiten.' >&2; exit 1; }
chmod 600 .env
mkdir -p "$base" "$bin"
if [ -e "$bin/docode" ] || [ -L "$bin/docode" ]; then
  [ "$(readlink "$bin/docode")" = "$base/agent-wrapper" ] || { echo 'Fremder Befehl ~/.local/bin/docode vorhanden.' >&2; exit 1; }
fi
docker build -t docker-agents-opencode:standalone .
install_wrapper
install -m 600 compose.yaml compose.tailscale.yaml "$base/"
printf '%s\n' "$source_dir/.env" > "$base/env-path"
[ -L "$bin/docode" ] || ln -s "$base/agent-wrapper" "$bin/docode"
echo 'Installation abgeschlossen. Bei Bedarf in ~/.zshrc ergänzen und Terminal neu öffnen:'
echo 'export PATH="$HOME/.local/bin:$PATH"'
