#!/usr/bin/env bash
# Instal·lador de Moviola Pro per a Linux (només per a l'usuari actual, no cal ser administrador).
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/moviola"
BIN="$HOME/.local/bin"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICONS="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/512x512/apps"
MIME="${XDG_DATA_HOME:-$HOME/.local/share}/mime/packages"

if [ -t 1 ]; then T=$'\e[38;5;208m'; G=$'\e[32m'; D=$'\e[2m'; B=$'\e[1m'; R=$'\e[0m'; else T=; G=; D=; B=; R=; fi
pas() { echo "  ${G}✔${R} $1"; }

echo
echo "  ${T}${B}▶ Moviola Pro${R}  ${D}— instal·lador${R}"
echo "  ${D}Editor de vídeo multipista${R}"
echo
echo "  S'instal·larà a: ${B}$DEST${R}"
echo "  ${D}(només per a tu; no cal ser administrador)${R}"
echo
if [ "${1:-}" != "--sí" ] && [ "${1:-}" != "-y" ]; then
  read -r -p "  Vols continuar? [S/n] " r
  case "${r:-s}" in n|N|no|No) echo "  S'ha cancel·lat la instal·lació."; exit 0;; esac
fi
echo

[ -x "$AQUI/Moviola/Moviola" ] || { echo "  ✘ No es troba la carpeta «Moviola». Executa aquest script des de la carpeta descomprimida."; exit 1; }

rm -rf "$DEST"; mkdir -p "$DEST" "$BIN" "$APPS" "$ICONS" "$MIME"
cp -r "$AQUI/Moviola/." "$DEST/"
pas "Fitxers copiats"

ln -sf "$DEST/Moviola" "$BIN/moviola"
pas "Ordre «moviola» creada a $BIN"

cp "$AQUI/moviola.png" "$ICONS/moviola.png"
sed "s|@EXEC@|$DEST/Moviola|" "$AQUI/moviola.desktop" > "$APPS/moviola.desktop"
chmod +x "$APPS/moviola.desktop"
pas "Entrada al menú d'aplicacions"

cat > "$MIME/application-x-moviola.xml" <<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
  <mime-type type="application/x-moviola">
    <comment>Projecte Moviola</comment>
    <comment xml:lang="ca">Projecte Moviola</comment>
    <glob pattern="*.moviola"/>
  </mime-type>
</mime-info>
XML
command -v update-mime-database >/dev/null && update-mime-database "$(dirname "$MIME")" >/dev/null 2>&1 || true
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t "${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor" >/dev/null 2>&1 || true
pas "Projectes .moviola associats"

echo
echo "  ${G}${B}Tot a punt!${R} Cerca «Moviola Pro» al menú d'aplicacions o escriu ${B}moviola${R} al terminal."
case ":$PATH:" in *":$BIN:"*) ;; *) echo "  ${D}Nota: afegeix $BIN al PATH per poder escriure «moviola».${R}";; esac
echo
