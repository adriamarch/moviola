# Componentes de terceros

Moviola Pro usa (y los ejecutables empaquetados incluyen) estos componentes. Cada uno mantiene su propia licencia.

| Componente | Licencia | Notas |
|---|---|---|
| Qt for Python (PySide6) | LGPLv3 | Se distribuye como librerías dinámicas; el usuario puede sustituirlas. |
| FFmpeg (vía imageio-ffmpeg) | LGPL/GPL según la compilación | El binario lo descarga/incluye imageio-ffmpeg. Código fuente en https://ffmpeg.org |
| faster-whisper / CTranslate2 | MIT | |
| Modelos Whisper (OpenAI) | MIT | Se descargan en el primer uso a `~/.moviola/models`. |
| Pillow | HPND | |
| NumPy | BSD-3-Clause | |
