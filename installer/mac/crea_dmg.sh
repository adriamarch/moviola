#!/usr/bin/env bash
# Crea Moviola-Installador-macOS.dmg amb fons personalitzat en català. Cal macOS i:  brew install create-dmg
set -euo pipefail
cd "$(dirname "$0")/../.."
A=installer/assets
mkdir -p release
tiffutil -cathidpicheck "$A/dmg_background.png" "$A/dmg_background@2x.png" -out "$A/dmg_background.tiff"
rm -f release/Moviola-Installador-macOS.dmg
create-dmg \
  --volname "Moviola Pro" \
  --volicon "$A/moviola.icns" \
  --background "$A/dmg_background.tiff" \
  --window-pos 200 120 --window-size 660 400 \
  --icon-size 112 --text-size 13 \
  --icon "Moviola.app" 165 200 \
  --hide-extension "Moviola.app" \
  --app-drop-link 495 200 \
  --no-internet-enable \
  release/Moviola-Installador-macOS.dmg dist/Moviola.app
echo "Fet: release/Moviola-Installador-macOS.dmg"
