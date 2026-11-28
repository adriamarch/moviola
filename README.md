# Moviola Pro

Editor de vídeo d'escriptori amb línia de temps multipista (3 de vídeo + 3 d'àudio), retalls, efectes, textos, subtítols automàtics amb IA i exportació amb FFmpeg. Funciona a Windows, macOS i Linux.

## Instal·lació
Baixa l'instal·lador del teu sistema des de **Releases**:

| Sistema | Fitxer | Com instal·lar-lo |
|---|---|---|
| Windows | `Moviola-Installador-Windows.exe` | Doble clic i segueix l'assistent (en català; no cal ser administrador). |
| macOS | `Moviola-Installador-macOS.dmg` | Obre'l i arrossega Moviola a *Aplicacions*. |
| Linux | `Moviola-Linux.tar.gz` | Descomprimeix i executa `./installa.sh`. Per treure'l: `./desinstalla.sh`. |
| Windows (portàtil) | `Moviola-Portatil-Windows.zip` | Descomprimeix i obre `Moviola.exe`, sense instal·lar. |

- **Windows:** si SmartScreen avisa, prem *Més informació → Executa igualment* (l'instal·lador no està signat).
- **macOS:** la primera vegada, clic dret sobre Moviola → *Obre*. Si diu que està malmès, al Terminal: `xattr -cr /Applications/Moviola.app`.

## Executar des del codi
Cal Python 3.10 o posterior.

```bash
pip install -r requirements.txt
python moviola.py          # o: python -m moviola_app
```

Opcions: `--no-intro` (sense animació d'entrada). Variables: `MOVIOLA_HOME` (carpeta de dades, per defecte `~/.moviola`), `MOVIOLA_NOINTRO`.

## Subtítols automàtics
Fan servir faster-whisper. El model es descarrega la primera vegada que generes subtítols (cal internet) i es desa a `~/.moviola/models`. Tot es processa al teu ordinador: els vídeos no s'envien a cap servidor.

## Crear els instal·ladors
**A Windows, el més fàcil:** doble clic a `CREAR_EXE.bat`. Prepara l'entorn, passa les proves, compila i crea l'instal·lador a `release\` (si falta Inno Setup, t'explica com instal·lar-lo).

Manualment:
```bash
pip install -r requirements-build.txt
pyinstaller moviola_build.spec --noconfirm
# Windows: ISCC.exe /DAppVersion=7.5 installer\moviola.iss
# macOS:   bash installer/mac/crea_dmg.sh        (cal: brew install create-dmg)
# Linux:   vegeu .github/workflows/build.yml
```
A GitHub, en pujar una etiqueta `vX.Y.Z` el workflow compila les tres plataformes i publica la release. Les imatges dels instal·ladors es regeneren amb `python installer/make_assets.py`.

## Dades de l'usuari
Registre, còpia de recuperació i memòria cau a `~/.moviola/`. Els projectes són fitxers `.moviola`.

## Web de descàrregues
La carpeta `docs/` conté la web pública (`docs/index.html`), pensada per a Cloudflare Pages (directori de sortida: `docs`, sense ordre de compilació). Els instal·ladors **no** es pengen allà (Cloudflare Pages admet 25 MiB per fitxer): la web enllaça a les descàrregues de GitHub Releases.

## Llicència
MIT (vegeu `LICENSE`). Components de tercers a `THIRD_PARTY_NOTICES.md`.
