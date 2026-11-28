# Moviola Pro — estructura del código

Arranca igual que antes: `python moviola.py` (o `python -m moviola_app`).
Todo el código vive en `moviola_app/`. Cada archivo tiene una sola responsabilidad y empieza con un docstring que la explica.

## ¿Dónde toco para…?

| Quiero cambiar… | Archivo |
|---|---|
| Colores, tipografías, estilo (QSS), iconos | `ui/theme.py` |
| Un menú de la barra superior (Fitxer, Edita, Clip, Visualitza, Reproducció, Marcadors, Ajuda) | `window/ui_build.py` → `_menu_<nombre>` |
| El menú **Text** | `window/menu_text.py` |
| El menú **Efectes** | `window/menu_fx.py` |
| Herramientas comunes de Text/Efectes (submenús de valores, colores, aplicar a selección) | `window/menu_helpers.py` |
| La barra de herramientas, paneles, barra de estado | `window/ui_build.py` → `_build_toolbar`, `_build_media_panel`, `_build_preview_panel`, `_build_inspector_panel`, `_build_statusbar` |
| Añadir/quitar un campo del inspector | `ui/inspector_spec.py` (lista `INSPECTOR`) y, si es especial, `window/ui_build.py` → `_build_section_extras` |
| Un valor por defecto de clip / una propiedad nueva | `core/clip_model.py` (`CLIP_DEF`, `RESETTABLE`, `CHECKS`) |
| Looks, estilos de texto, fuentes, animaciones (listas) | `core/presets.py` |
| Resoluciones, códecs, presets de exportación | `core/export_formats.py` |
| Cómo se construye el vídeo exportado (filtergraph FFmpeg) | `core/export_graph.py` |
| Texto en FFmpeg (drawtext, fuentes del sistema) | `core/text_tools.py` |
| Diálogos de exportación | `ui/export_dialogs.py` |
| Deshacer / rehacer | `window/history.py` |
| Cortar, copiar, pegar, dividir, fundidos, silencios, marca de agua | `window/clip_edit.py` |
| Selección de clips | `window/selection.py` |
| Inspector (leer/escribir propiedades del clip) | `window/inspector.py` |
| Importar medios, lista de medios, añadir clips y títulos | `window/media_import.py` |
| Marcadores, rango In/Out, bucle | `window/markers.py` |
| Reproducción, cabezal, scroll de la línea de tiempo | `window/playback_ctrl.py` |
| Guardar / abrir proyecto, autoguardado, exportar | `window/project_io.py` |
| Preferencias, carpetas recientes, ajustes del proyecto | `window/settings.py` |
| Zoom, imán, volumen, controles del visor | `window/view_controls.py` |
| Subtítulos (acciones del menú) | `window/subtitle_actions.py` |
| Subtítulos: cómo se cortan, reparten y temporizan | `core/subtitle_text.py` (con tests en `tests/`) |
| Subtítulos: Whisper (modelos, opciones, idiomas) | `subtitles/workers.py` |
| Subtítulos: diálogo de generación | `subtitles/dialogs.py` |
| Subtítulos: memoria de transcripciones | `subtitles/cache.py` |
| Subtítulos: leer/escribir .srt / .vtt | `core/subtitle_files.py` |
| Cómo se dibuja la imagen del visor (capas, color, texto) | `preview/render.py` |
| Ratón, tiradores, arrastrar en el visor | `preview/interaction.py` |
| Cómo se dibuja la línea de tiempo | `timeline/drawing.py` |
| Ratón / arrastre / drops en la línea de tiempo | `timeline/widget.py` |
| Reproductores de vídeo/audio | `engine/playback.py` |
| Intro animada | `ui/splash.py` |
| Ayuda (F1) | `ui/help_text.py` |
| Constantes (pistas, rutas, límites, extensiones) | `core/config.py` |
| Arranque, registro de errores | `app.py` |

## Mapa

```
moviola.py                 lanzador (no hace falta tocarlo)
moviola_app/
  app.py                   main(): arranque
  core/                    lógica sin interfaz
    config  clip_model  presets  export_formats  export_graph
    media_tools  subtitle_files  text_tools
  ui/                      piezas visuales comunes
    theme  widgets  inspector_spec  help_text  media_pool  export_dialogs  splash
  engine/playback.py       reproducción
  preview/                 visor: widget (estado) · render (dibujo) · interaction (ratón) · imaging
  timeline/                línea de tiempo: widget (ratón) · drawing (dibujo)
  subtitles/               workers (Whisper) · dialogs
  window/                  ventana principal
    main_window.py         clase Main: __init__ y eventos de ventana
    *.py                   un mixin por tema (ver tabla)
tools/check_names.py       detecta imports que faltan
tests/                     python -m unittest discover tests  (segmentación de subtítulos)
```

## Cómo funciona la ventana principal

`Main` (en `window/main_window.py`) hereda de varios *mixins*, uno por tema. Los métodos se siguen llamando igual
(`self.split()`, `self.save()`…) y el estado (`self.clips`, `self.sel`, `self.t`…) sigue creándose en `Main.__init__`.
Para añadir una función nueva: escribe el método en el mixin del tema que corresponda; no hace falta registrar nada.
Si creas un tema nuevo: crea `window/mi_tema.py` con `class MiTemaMixin:` y añádelo a la lista de bases de `Main`.

## Imports

Cada archivo importa explícitamente lo que usa. Si usas un nombre nuevo y no lo importas, Python solo falla al
ejecutar esa línea. Para detectarlo antes:

```
python tools/check_names.py
```

(No necesita instalar nada.) Alternativa: `pip install pyflakes` y `pyflakes moviola_app`.

## Compatibilidad

- Los proyectos `.moviola`, las preferencias y la carpeta `~/.moviola` no cambian.
- Los métodos y funciones son idénticos al original; solo se han movido de sitio. La única excepción es
  `build_ui`, que se ha dividido en `_build_*` y `_menu_*` (mismo código, mismo orden).

## Instal·ladors i publicació

- `installer/` – instal·ladors en català: `moviola.iss` (Windows, Inno Setup), `mac/crea_dmg.sh` (macOS), `linux/` (scripts), `assets/` (imatges; es regeneren amb `python installer/make_assets.py`).
- `moviola_build.spec` – configuració de PyInstaller (carpeta `dist/Moviola/`, inclou faster-whisper perquè els subtítols funcionin a l'app empaquetada).
- `CREAR_EXE.bat` – a Windows ho fa tot: entorn, proves, compilació i instal·lador.
- `.github/workflows/build.yml` – en pujar una etiqueta `vX.Y.Z` compila els tres sistemes i publica la release.
- `docs/index.html` – web pública de descàrregues (Cloudflare Pages; `_headers` = capçaleres de seguretat). Cal posar el teu `USUARI/repositori` a la constant `REPO` del final del fitxer.
