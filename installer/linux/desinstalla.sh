#!/usr/bin/env bash
# Desinstal·lador de Moviola Pro per a Linux.
set -euo pipefail
D="${XDG_DATA_HOME:-$HOME/.local/share}"
if [ -t 1 ]; then T=$'\e[38;5;208m'; G=$'\e[32m'; B=$'\e[1m'; R=$'\e[0m'; else T=; G=; B=; R=; fi
echo; echo "  ${T}${B}▶ Moviola Pro${R} — desinstal·lador"; echo
read -r -p "  Segur que vols desinstal·lar Moviola Pro? [s/N] " r
case "${r:-n}" in s|S|si|Si|sí|Sí) ;; *) echo "  No s'ha canviat res."; exit 0;; esac
rm -rf "$D/moviola" "$HOME/.local/bin/moviola" "$D/applications/moviola.desktop" \
       "$D/icons/hicolor/512x512/apps/moviola.png" "$D/mime/packages/application-x-moviola.xml"
command -v update-mime-database >/dev/null && update-mime-database "$D/mime" >/dev/null 2>&1 || true
command -v update-desktop-database >/dev/null && update-desktop-database "$D/applications" >/dev/null 2>&1 || true
echo "  ${G}✔${R} Moviola Pro s'ha desinstal·lat."
if [ -d "$HOME/.moviola" ]; then
  read -r -p "  Vols esborrar també les dades (registre, recuperació i models de subtítols) a ~/.moviola? [s/N] " r
  case "${r:-n}" in s|S|si|Si|sí|Sí) rm -rf "$HOME/.moviola"; echo "  ${G}✔${R} Dades esborrades.";; esac
fi
echo "  ${B}Els teus projectes .moviola no s'han tocat.${R}"; echo
