# 🎬 Video Translator AI

[Inglés](../../README.md) | [Todas las traducciones](README.md)

**Lea esta página en:** [Bahasa Indonesia](README.id.md) · [Čeština](README.cs.md) · [Dansk](README.da.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Magyar](README.hu.md) · [Nederlands](README.nl.md) · [Norsk](README.no.md) · [Polski](README.pl.md) · [Português](README.pt.md) · [Română](README.ro.md) · [Suomi](README.fi.md) · [Svenska](README.sv.md) · [Tiếng Việt](README.vi.md) · [Türkçe](README.tr.md) · [Ελληνικά](README.el.md) · [Русский](README.ru.md) · [Українська](README.uk.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

[![tests](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml/badge.svg)](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml)

Herramienta de doblaje de voz y video basada en inteligencia artificial que transcribe, traduce y vuelve a doblar videos automáticamente a 26 idiomas, con opciones de procesamiento local y sin necesidad de claves API de forma predeterminada. El reconocimiento de voz Whisper se ejecuta localmente; Edge-TTS, Google Translate y DeepL requieren una conexión a Internet. Las funciones opcionales (DeepL, identificación de personas que hablan (diarización)) pueden requerir una clave API o un token de acceso.

![La ventana principal de Video Translator AI: reproductor de vídeo y paneles de traducción](../../assets/screenshot.png)

> **v2.0**: paquete modular, traducción local de Ollama, orquestación de perfiles de calidad, metadatos de Python instalables y pruebas de integración opcionales con modelos reales. Consulte [Versiones de GitHub](https://github.com/HeartB1t/VideoTranslatorAI/releases) y el historial de confirmaciones para obtener la lista completa de cambios.

> **v2.1.0**: instalador de Windows reforzado (runtime de Microsoft Visual C++, un registro de instalación claro, autoactualización desde Versiones de GitHub), registros más limpios (una barra de progreso que avanza por cada descarga), decodificación de vídeo por software en equipos sin GPU y botones de transporte elevados. Consulte [Versiones de GitHub](https://github.com/HeartB1t/VideoTranslatorAI/releases).

## como funciona

1. **Transcripción** - [faster-Whisper](https://github.com/SYSTRAN/faster-whisper) transcribe el audio (acelerado por GPU)
2. **Separación de voz/música** - [Demucs](https://github.com/facebookresearch/demucs) aísla las voces de la música de fondo
3. **Traducción** - MarianMT (local, fuera de línea), Google Translate, DeepL Free o **Ollama LLM** (Qwen3, traducciones concisas que admiten ranuras)
4. **identificación de personas que hablan (diarización)** *(opcional)* - [pyannote-audio](https://github.com/pyannote/pyannote-audio) identifica quién habla en cada segmento
5. **doblaje de voz** - [Edge-TTS](https://github.com/rany2/edge-tts) (más de 400 voces) o [Coqui XTTS v2](https://github.com/coqui-ai/TTS) (clonación de voz, para cada hablante de la conversación)
6. **Mezcla**: voz doblada mezclada con música de fondo original
7. **Normalización**: audio final normalizado a -23 LUFS (estándar de transmisión EBU R128)
8. **Lip Sync** *(opcional)* - [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) sincroniza los movimientos de la boca con el audio doblado.

## Características

- 🖥️ GUI temática (Tkinter): no se necesita línea de comando; Temas Graphite, Slate, Light y Neon, colores de acento, tamaño de texto y paneles de configuración que puede reordenar arrastrando
- 🕹️ **Skins** - estilos divertidos en los ajustes: Dex y Handheld recuerdan a una consola de bolsillo (fuente pixelada, marcos gruesos), CRT y CRT Amber a un monitor de fósforo de los años 80, con curvatura y líneas de barrido también en el vídeo
- 🔊 **Escucha antes de elegir** - un icono de altavoz junto a la voz reproduce una frase de prueba en el idioma de destino (Edge-TTS) o la muestra gratuita de una voz de ElevenLabs
- 🌍 **26 idiomas de destino** con múltiples voces por idioma
- 🌐 **UI en 26 idiomas**: la interfaz se adapta a tu idioma
- 🎬 **Compatibilidad con YouTube y URL**: pegue cualquier enlace de YouTube y traduzca directamente (con tecnología de yt-dlp)
- ▶️ **Reproductor de vídeo integrado** (libmpv/mpv): controles de transporte codificados por colores, lista de reproducción, audio original A/B versus audio doblado, alternancia de subtítulos, instantánea, pantalla completa, carpeta abierta
- ⏱️ **Traducción en tiempo real** - mira un archivo local o un enlace de vídeo bajo demanda con subtítulos traducidos y un control deslizante de retraso; motores MarianMT / Google / DeepL / Ollama. El doblaje usa Edge-TTS u, opcionalmente, voces de ElevenLabs mediante una segunda instancia de mpv; las frases superpuestas esperan, se aceleran o se desvanecen. Las emisiones en directo aún no son compatibles.
- 🎵 Separación de voz/música a través de Demucs (mantiene la música de fondo)
- 🔇 **Silenciar audio original**, disponible antes y durante la traducción en vivo, silencia la banda sonora del video mientras mantiene audible la voz traducida. Desactívelo para restaurar el audio original; se reinicia cuando finaliza la sesión en vivo.
- 🧠 **MarianMT**: traducción neuronal fuera de línea totalmente local (Helsinki-NLP, sin límites de tasa de solicitudes, sin clave API)
- 🤖 **Traducción de Ollama LLM** *(nuevo en v2.0)* - LLM local (Qwen3, Llama, Mistral) produce traducciones concisas con reconocimiento de ranuras para doblaje de voz natural, detecta/instala/inicia/extrae automáticamente el modelo en el primer uso
- 🎙️ **Clonación de voz**: Coqui XTTS v2 clona a la persona que habla con la voz del audio original en el idioma de destino (modelo de ~1,8 GB), con velocidad adaptativa por segmento y reintento de múltiples semillas en alucinaciones.
- 👥 **identificación de personas que hablan (diarización)** - pyannote-audio 3.1 identifica varias personas que hablan; XTTS clona cada voz por separado
- 💋 **Lip Sync**: Wav2Lip GAN sincroniza los movimientos de la boca con el audio doblado (modelo de ~416 MB)
- 🔊 **Normalización de audio** - normalización automática de volumen de -23 LUFS (EBU R128)
- ✏️ Editor de subtítulos: revise y corrija los subtítulos antes del doblaje de voz
- 📦 Procesamiento por lotes: traduce varios videos o URL a la vez
- ⚡ Aceleración de GPU a través de CUDA (vuelve a la CPU automáticamente)
- 📄 Exportación de subtítulos opcional `.srt`
- 🔁 **DeepL Free** motor de traducción (opcional: 500 000 caracteres/mes, requiere una clave API gratuita)
- 🔧 **Instalación automática**: los paquetes de Python que faltan y ffmpeg se instalan automáticamente en el primer inicio
- 🧮 **Modelos para este PC** - detecta CPU, RAM, GPU, VRAM y disco libre, recomienda modelos de reconocimiento de voz, traducción y voz para velocidad, equilibrio o calidad, descarga y verifica los modelos Whisper y los mide con tu propio vídeo
- 🗣️ **Voces de ElevenLabs** *(opcionales, en línea, de pago)* - voces multilingües naturales para el doblaje en directo con tu propia clave API; si la clave o la cuota fallan, Edge-TTS toma el relevo
- 🧬 **Clonación de voz con Voicebox** *(opcional)* - clona la voz de quien habla mediante un servidor local [Voicebox](https://github.com/jamiepine/voicebox) independiente; si no está en marcha, el vídeo usa Edge-TTS

## Idiomas soportados

Árabe, chino, checo, danés, holandés, inglés, finlandés, francés, alemán, griego, hindi, húngaro, indonesio, italiano, japonés, coreano, noruego, polaco, portugués, rumano, ruso, español, sueco, turco, ucraniano, vietnamita

## Catálogo de voz

El catálogo de voz Edge-TTS se define en `LANGUAGES` cerca de la parte superior de `video_translator_gui.py`. Ese diccionario es la fuente de verdad para los nombres del idioma de destino, los botones de opción de voz de la GUI y la voz alternativa de CLI cuando se omite `--voice`.

Las notas de Claude/project-maintenance reflejan esta ubicación en `CLAUDE.md` en **Voice Catalog Source Of Truth**, para que los futuros agentes de código sepan dónde actualizar las voces y hacia dónde apunta el README a los usuarios.

## Motores de traducción

| motor | Configuración | Límites | Calidad |
|--------|-------|--------|---------|
| **Google Translate** *(predeterminado)* | Ninguno | Scraping no oficial: puede verse limitado en videos grandes | ★★★★ |
| **MarianMT** | Ninguno: descargas ~298 MB por par de idiomas en el primer uso | Ninguno: completamente fuera de línea después de la descarga | ★★★★ |
| **DeepL Free** | Clave API gratuita en [deepl.com](https://www.deepl.com/pro-api) | 500.000 caracteres/mes | ★★★★★ |
| **Ollama LLM** *(recomendado para doblaje de voz - nuevo en v2.0)* | Se instala automáticamente en el primer uso (~1 GB Ollama + modelo de 5 GB) | Ninguno - completamente local | ★★★★★ |

> **MarianMT** utiliza modelos [Helsinki-NLP/opus-mt](https://huggingface.co/Helsinki-NLP), almacenados en caché localmente después de la primera descarga. Requiere un idioma de origen explícito (no se admite la detección automática; seleccione el idioma de origen manualmente). Los paquetes de Python necesarios (`sacremoses`, `sentencepiece`) se instalan automáticamente en la primera selección si faltan.

> **Ollama LLM** *(nuevo en v2.0)* es el motor recomendado para el doblaje de voz porque produce traducciones que tienen en cuenta el intervalo de tiempo de destino. Mientras que MarianMT traduce literalmente y produce italiano/español/francés aproximadamente un 25% más que el inglés (lo que obliga a la compresión de audio audible en el TTS), se solicita al LLM que mantenga cada segmento conciso y natural para la entrega hablada, logrando una proporción de caracteres típica de 0,85-0,95 frente a la fuente. El modelo predeterminado es `qwen3:8b` (5,2 GB en disco, ~6 GB de VRAM); `qwen3:4b-instruct` (~3 GB) es la opción liviana, `qwen3:14b` la de mayor calidad. La canalización detecta automáticamente el binario de Ollama, lo instala automáticamente a través del instalador oficial en el primer uso (con una ventana emergente de consentimiento), inicia el demonio y extrae el modelo elegido; no se requiere configuración manual. Cambia automáticamente a Google Translate si falta algo.

## Clonación de voz (XTTS v2)

Cuando está habilitada, la aplicación extrae la voz del hablante del video original y la usa como referencia para clonar la voz en el idioma de destino.

- Idiomas admitidos: AR, ZH, CS, DE, EN, ES, FR, HI, HU, IT, JA, KO, NL, PL, PT, RU, TR (17/26)
- Para los 9 idiomas restantes, Edge-TTS se utiliza automáticamente como alternativa
- Modelo (~1,8 GB) descargado automáticamente en el primer uso en `~/.local/share/tts/`
- **Referencia filtrada por VAD** (v1.4): 10-15 s de voz continua seleccionada del audio original mediante [silero-vad](https://github.com/snakers4/silero-vad) para una mejor calidad de clonación de voz
- **Velocidad de generación** configurable (`xtts_speed`, predeterminado `1.25`): los valores más altos reducen los artefactos de compresión de audio de posprocesamiento cuando el texto traducido es más largo que la ranura de origen. Sintonice a través de `~/.config/videotranslatorai/config.json` o CLI `--xtts-speed`
- Se ejecuta en CUDA o CPU

## identificación de personas que hablan (diarización) (pyannote-audio)

Cuando está habilitada, la aplicación identifica quién habla en cada segmento. Combinado con Voice Cloning, la voz de cada hablante se clona por separado, ideal para entrevistas, podcasts y vídeos de varias personas.

- Requiere un [token HuggingFace](https://huggingface.co/settings/tokens) gratuito (registro único)
- **Token almacenado de forma segura** (v1.4) a través del conjunto de claves del sistema operativo: Windows Credential Manager, macOS Keychain, Linux Secret Service. Migración automática desde almacenamiento JSON de texto plano anterior
- Después de la primera descarga, funciona completamente sin conexión
- Modelo: `pyannote/speaker-diarization-3.1`

## Sincronización de labios (Wav2Lip)

Cuando está habilitada, la aplicación aplica Wav2Lip GAN para sincronizar los movimientos de la boca del sujeto con el audio doblado: la persona parece hablar el idioma traducido.

- Modelo (~416 MB) y repositorio clonados automáticamente en el primer uso en `~/.local/share/wav2lip/`
- Se ejecuta en CUDA (recomendado) o CPU
- Aumenta significativamente el tiempo de procesamiento
- Funciona mejor en vídeos con una sola cara claramente visible

## Modelos para este PC

Ajustes avanzados > Modelo > **Modelos para este PC** abre una ventana que lee el hardware (CPU, RAM, GPU y VRAM utilizable, disco libre) sin cambiar nada y recomienda un modelo para cada etapa: reconocimiento de voz para archivos y en directo, traducción y voz.

- Elige **Velocidad**, **Equilibrado** o **Calidad**: cada recomendación indica sus motivos.
- Las demás opciones siguen disponibles y se valoran para este PC: cabe, justo, demasiado grande, disco insuficiente o servicio en línea.
- **Descargar** obtiene un modelo Whisper que falte, con progreso y Cancelar, y verifica cada archivo con las sumas de comprobación de Hugging Face; no se descarga nada antes de pulsarlo.
- **Benchmark** mide el modelo elegido con el vídeo cargado (carga, primera frase, velocidad); el audio nunca sale del PC.
- **Aplicar** establece los modelos; **Restaurar anteriores** recupera la elección previa. Las GPU NVIDIA se usan mediante CUDA; las GPU AMD (ROCm) y Apple se muestran, pero allí los modelos de voz funcionan en la CPU.

## Voicebox (clonación de voz con un servidor local)

[Voicebox](https://github.com/jamiepine/voicebox) (MIT) es un programa aparte que clona voces. Instálalo e inícialo por separado; esta aplicación solo llama a su API local y nunca lo instala.

- Ajustes avanzados > Clonación de voz > **Voicebox**: indica la dirección (por defecto `http://127.0.0.1:17493`), el motor (`chatterbox` por defecto) y pulsa **Comprobar**.
- Para cada vídeo se clona una voz temporal a partir de una muestra limpia de quien habla (una por hablante con la diarización) y después se elimina.
- Solo se acepta una dirección de este PC, porque la API de Voicebox no tiene autenticación.
- Si Voicebox no responde o no admite el idioma de destino, el vídeo se dobla con Edge-TTS.

## Extracción de audio

Extrae el audio de un archivo local o de una URL en lugar de traducirlo. Elige un formato (MP3, M4A, Opus, OGG, FLAC o WAV) y, para los formatos con pérdida, una tasa de bits. El modo solo instrumental quita la voz con Demucs y conserva solo la música.

Desde la línea de comandos:

```bash
python video_translator_gui.py video.mp4 --extract-audio --audio-format mp3 --audio-bitrate 320
python video_translator_gui.py video.mp4 --extract-audio --instrumental --audio-format flac
```

En la interfaz gráfica, los controles de extracción de audio están en la tarjeta Entrada: elige un formato y una tasa de bits, activa la opción solo instrumental para conservar solo la música y pulsa Extraer.

## Requisitos

- Python 3.10+ (el instalador de Windows aprovisiona 3.11.9 automáticamente)
- Windows 10/11 (x64), Linux o macOS
- **Se recomienda encarecidamente la GPU NVIDIA**: consulte la tabla de GPU a continuación
- 20 GB de espacio libre en disco para una instalación completa (PyTorch CUDA, Whisper large-v3, XTTS, Wav2Lip)

> **ffmpeg y todos los paquetes de Python se instalan automáticamente** en el primer inicio si faltan. No se requiere configuración manual.

**Dependencia del sistema opcional** - `rubberband-cli` (Linux: `sudo apt install rubberband-cli`, macOS: `brew install rubberband`). Cuando se instala, se utiliza para preservar el tono y ampliar el tiempo en la banda de calidad controlada por perfil (predeterminado 1,15-1,50, hasta 1,65 para contenido duro), eliminando el efecto residual de "ardilla" en las voces XTTS clonadas. La canalización se ejecuta sin cambios sin él (retroceso automático a ffmpeg `atempo`). Los perfiles de calidad ahora prefieren reintentos de traducción más cortos que una aceleración extrema del audio.

### Soporte de GPU

La canalización utiliza cinco componentes acelerados por GPU (faster-whisper, Demucs, XTTS, Wav2Lip, pyannote). La cobertura de GPU no es uniforme entre proveedores:

| GPU | Windows | Linux | Notas |
|-----|---------|-------|-------|
| **NVIDIA** (RTX 20xx o posterior, controlador CUDA 12.4) | ✅ aceleración total | ✅ aceleración total | **Recomendado.** Los 5 componentes se ejecutan en GPU. |
| **AMD** (Radeón) | ⚠️ incompleto (DirectML no es compatible con XTTS y faster-whisper) | ⚠️ parcial (ROCm funciona para Demucs/XTTS/pyannote pero faster-whisper solo admite CUDA) | Funciona, pero la transcripción Whisper permanece en la CPU y domina el tiempo total. |
| **Intel Arc** | ⚠️ Compatibilidad inmadura con PyTorch XPU | ⚠️ mismo | No probado. |
| **Ninguno (solo CPU)** | ✅ funciona | ✅ funciona | Espere **10-20 veces más lento** que en tiempo real. Un clip de 5 minutos puede tardar más de 50 minutos en transcribirse con Whisper large-v3. |

**VRAM NVIDIA recomendada:**

| VRAM | Tarjetas gráficas habituales | Experiencia |
|------|---------------|-----------|
| 6GB | GTX 1660, RTX 2060 | Utilizable, no se puede ejecutar XTTS + Wav2Lip simultáneamente |
| 8GB | RTX 3060 Ti, 4060 | Pipeline completo, sin margen |
| **12GB+** | **RTX 3060 12GB, 4070, 4080** | **Recomendado - cómodo** |
| 24GB | RTX 3090, 4090 | Capacidad adicional para lotes grandes |

## Instalación

### Windows

Paso a paso, sin necesidad de línea de comandos. Probado en un PC con Windows 11 recién instalado.

1. **Descarga** el proyecto: el botón verde **Code** → **Download ZIP**, o el último zip desde [Versiones de GitHub](https://github.com/HeartB1t/VideoTranslatorAI/releases). Descomprímelo en cualquier carpeta, por ejemplo el escritorio.
2. **Instala**: haz clic derecho en `setup_windows.bat` → **Ejecutar como administrador** → pulsa `1` (Instalar). Si SmartScreen dice "Windows ha protegido tu PC", haz clic en **Más información** → **Ejecutar de todos modos**: el script es texto sin formato, puedes abrirlo con el Bloc de notas.
3. **Espera**: en un PC recién instalado con una conexión rápida tarda unos 15 minutos y 8 GB de disco. El instalador descarga y configura, en este orden:
   - Python 3.11 (en todo el sistema) y el runtime de Microsoft Visual C++, si faltan
   - los paquetes de Python: PyTorch (CUDA 12.4 con una GPU NVIDIA; si no, la versión para CPU), faster-whisper, Demucs, coqui-tts, pyannote y la pila de Wav2Lip
   - Git for Windows (para Wav2Lip), ffmpeg y el reproductor de vídeo integrado (libmpv en `mpv-runtime`; opcional, todo lo demás funciona sin él)
   - un **acceso directo de escritorio** para cada cuenta de Windows del PC y una carpeta del **menú Inicio** con la aplicación y **Actualizar Video Translator AI**
4. **Inicia** la aplicación desde el acceso directo de escritorio o el menú Inicio. Sin una GPU NVIDIA, la aplicación funciona en la CPU, solo que más lenta: elige un modelo Whisper pequeño.

> Todo se instala en todo el sistema bajo `%ProgramFiles%\VideoTranslatorAI`, así que cualquier usuario de Windows en el equipo encuentra el acceso directo listo. Cada ejecución de `setup_windows.bat` escribe un registro en `%USERPROFILE%\VideoTranslatorAI-setup.log`: adjúntalo cuando informes de un problema. Si el instalador termina con **INSTALACIÓN INCOMPLETA**, ejecútalo de nuevo y elige `[2] Repair / Update`. Las herramientas de compilación de VS C++ no son necesarias: la bifurcación mantenida de `coqui-tts` incluye ruedas precompiladas.

### Linux/macOS

```bash
# Se necesita Python 3.11 a 3.13 (PyTorch aún no tiene paquetes para 3.14): en una distribución cuyo python3 es 3.14, usa python3.13 en los comandos de abajo
# Clonar el repositorio
git clone https://github.com/HeartB1t/VideoTranslatorAI.git
cd VideoTranslatorAI

# Opcional: instale la pila PyTorch NVIDIA CUDA 12.4 probada por adelantado
pip install --break-system-packages --index-url https://download.pytorch.org/whl/cu124 -r requirements/gpu-cu124.txt

# Opcional: preinstale todos los paquetes de tiempo de ejecución de Python en lugar de dejar que la GUI
# instalar los paquetes faltantes en la primera ejecución
pip install --break-system-packages -r requirements.txt

# Opcional: el reproductor de vídeo integrado (libmpv de la distribución, python-mpv de PyPI)
sudo apt install libmpv2        # Fedora: mpv-libs, Arco: mpv, openSUSE: libmpv2
pip install --break-system-packages -r requirements/player.txt

# Opcional: instale el proyecto como un paquete Python editable
pip install --break-system-packages --no-deps -e .

# Lanzar desde la fuente
python video_translator_gui.py

# O, después de editar/instalar el paquete
videotranslatorai
videotranslatorai --preflight
```

> Para iniciar desde el código fuente, Python, Tkinter y pip deben estar instalados. La instalación automática de dependencias se realiza en la interfaz gráfica; la CLI indica cuáles faltan.

> En el primer inicio, la GUI detecta cualquier paquete faltante (faster-whisper, Demucs, Edge-TTS, etc.) y los instala automáticamente, transmitiendo la salida a la ventana de registro. ffmpeg también se instala automáticamente a través de `apt-get` / `dnf` / `pacman` (Linux) o se descarga desde GitHub (Windows). Si se inicia con un Python que PyTorch no admite, la aplicación se reinicia sola con uno compatible encontrado en el PC.

> El encabezado muestra una insignia de **Jugador**. Cuando falta libmpv o python-mpv, el panel izquierdo dice lo que falta y ofrece **Instalar reproductor**: en Linux usa el administrador de paquetes a través de pkexec (luego `sudo -n`) y muestra el comando manual cuando ninguno de los dos funciona; en Windows pregunta antes de descargar libmpv para el usuario actual (aproximadamente 32 MB).

### Perfiles de requisitos

Conserva `requirements/` junto a `requirements.txt` y `setup_windows.bat`. Estos perfiles son necesarios para la instalación y reparación. El archivo `requirements.txt` de la raíz incluye todos los perfiles de ejecución; `requirements/dev.txt` es solo para desarrollo y pruebas.

| Archivo | Propósito |
|------|---------|
| `requirements.txt` | Instalación en tiempo de ejecución completa y compatible con versiones anteriores. |
| `requirements/core.txt` | Paquetes de canalización predeterminados utilizados por GUI/CLI. |
| `requirements/optional.txt` | XTTS, tokenizadores MarianMT, diarización, VAD, llavero. |
| `requirements/wav2lip.txt` | Pila de detección de rostros y tiempo de ejecución de Wav2Lip (`new-basicsr`, `facexlib`, `dlib`). |
| `requirements/gpu-cu124.txt` | Pila de PyTorch probada con ruedas NVIDIA CUDA 12.4. |
| `requirements/player.txt` | Reproductor de vídeo integrado: python-mpv (necesita libmpv del sistema o del instalador de Windows). |
| `requirements/dev.txt` | Dependencias ligeras utilizadas por CI/pruebas unitarias. |

## Actualizar

### Windows

Menú Inicio → **Video Translator AI** → **Actualizar Video Translator AI** (pide permisos de administrador), o ejecuta `setup_windows.bat` como administrador y elige `[2] Repair / Update`. El instalador comprueba [Versiones de GitHub](https://github.com/HeartB1t/VideoTranslatorAI/releases): si existe una versión más reciente, descarga la versión, verifica su suma de comprobación SHA256 y la instala; en caso contrario, repara los archivos actuales. Tu configuración, las claves guardadas, los modelos descargados y los vídeos traducidos se conservan. Sin conexión a Internet, la actualización se omite y la reparación continúa.

### Linux/macOS

```bash
cd VideoTranslatorAI
git pull
pip install --break-system-packages -r requirements.txt
```

## Desinstalar

### Windows

Ejecute `setup_windows.bat` (haga clic derecho → **Ejecutar como administrador**) y seleccione `[3] Uninstall` en el menú. Se ofrecen tres submodos de desinstalación:

| Modo | Se requiere administrador | Alcance |
|------|----------------|-------|
| **[1] Desinstalación completa: un clic** | ✅ | Elimina la carpeta de la aplicación, el acceso directo del escritorio y las entradas del menú Inicio, ffmpeg de la RUTA de la máquina, el caché del modelo HF de cada usuario (Whisper/XTTS) y la configuración (`HF token`) y todos los paquetes de Python AI instalados por el instalador. Al final, también pregunta (optar por participar) si se desea desinstalar silenciosamente **Python 3.11** y **Git for Windows** a través de sus cadenas de desinstalación silenciosa del registro. Al desinstalar Python 3.11 también se eliminan los paquetes que pip instaló para él en la carpeta del usuario actual (`%APPDATA%\Python\Python311`), salvo que quede instalado otro Python 3.11. |
| **[2] Solo usuario actual** | ❌ | Elimina solo la configuración VTAI del usuario en ejecución, la caché HF/XTTS y la instalación heredada por usuario. **Deja intacta la instalación de todo el sistema** para que otras cuentas de Windows en la PC puedan seguir usando la aplicación. |
| **[3] Personalizado - granular** | ✅ para elementos del sistema, ❌ para elementos de usuario | Mensaje S/N para cada categoría: carpeta de aplicaciones, acceso directo, RUTA de la máquina, instalaciones heredadas por usuario, configuraciones/cachés por usuario, luego paquetes de Python agrupados (TTS, pila de PyTorch, Whisper+ctranslate2, Demucs, Wav2Lip deps, pyannote, utilidades de canalización) y, finalmente, Python 3.11 y Git opcionales. |

Cada modo elimina también lo que el programa guarda para el usuario: configuración y registros diarios (`%APPDATA%\VideoTranslatorAI`), datos del programa con los entornos de ejecución del reproductor, de JavaScript y de Wav2Lip (`%LOCALAPPDATA%\VideoTranslatorAI`), archivos temporales del tiempo real (`%TEMP%\VideoTranslatorAI`), los modelos MarianMT y las claves guardadas (token HF, ElevenLabs) del Administrador de credenciales de Windows. Las claves son de cada cuenta de Windows: cada cuenta elimina las suyas con `[2]`.

**Nunca se elimina automáticamente:** Las herramientas de compilación de Visual Studio C++ (si están presentes en ejecuciones anteriores) y el runtime de Microsoft Visual C++, que comparten otros programas. Utilice *Aplicaciones y características* en la configuración de Windows para eliminarlas manualmente si lo desea. El registro de instalación `%USERPROFILE%\VideoTranslatorAI-setup.log` se conserva a propósito.

### Linux/macOS

Sin desinstalador dedicado; elimínelo manualmente:

```bash
# Paquetes de Python instalados por el autoinstalador de la GUI
pip uninstall -y faster-whisper demucs soundfile edge-tts deep-translator pydub \
    yt-dlp pyloudnorm sentencepiece sacremoses pyannote.audio torchcodec \
    coqui-tts transformers torch torchaudio torchvision new-basicsr basicsr facexlib dlib ctranslate2 mpv

# Datos de usuario y cachés de modelos.
rm -rf ~/.cache/huggingface/hub/models--*whisper*
rm -rf ~/.cache/huggingface/hub/models--*XTTS* ~/.cache/huggingface/hub/models--*coqui*
rm -rf ~/.cache/huggingface/hub/models--*pyannote*
rm -rf ~/.local/share/tts ~/.local/share/wav2lip ~/.cache/wav2lip
rm -rf ~/.config/videotranslatorai          # config (temas, orden de los paneles, configuraciones)
rm -rf ~/.local/share/fonts/VideoTranslatorAI   # fuentes de las skins
rm -rf ~/.cache/huggingface/hub/models--Helsinki-NLP--opus-mt*   # modelos de traducción MarianMT
rm -rf ~/.local/share/VideoTranslatorAI                          # datos del programa (entorno JavaScript para yt-dlp)
rm -rf "${TMPDIR:-/tmp}/VideoTranslatorAI"                       # archivos temporales del tiempo real
# claves guardadas (token HF, ElevenLabs)
python3 -c "import keyring; [keyring.delete_password('VideoTranslatorAI', u) for u in ('hf_token', 'elevenlabs_api_key') if keyring.get_password('VideoTranslatorAI', u)]"
rm -f  ~/.videotranslatorai_config.json     # configuración heredada de versiones <= 1.9, si está presente
```

## Uso

### Diagnóstico

```bash
python video_translator_gui.py --preflight
python video_translator_gui.py --preflight --preflight-lipsync
python video_translator_gui.py --preflight --preflight-player
python -m videotranslator --preflight
```

Ejecuta diagnósticos del entorno local sin iniciar la traducción ni instalar nada. `--preflight-lipsync` trata los paquetes faciales Wav2Lip según sea necesario, lo cual resulta útil antes de habilitar **Lip Sync**. La GUI expone la misma verificación básica desde el botón **Diagnóstico** del panel de registro. `--preflight-player` trata el reproductor de vídeo integrado (python-mpv y un libmpv cargable) según sea necesario. `python -m videotranslator.libmpv_runtime check` prueba libmpv solo (salida 0 lista, 2 no disponibles).

**Archivo de registro:** todo lo que muestra el panel de registro (cada clic y elección, los resultados, los pasos del proceso, los errores con sus detalles) se guarda también en `logs/videotranslator.log` junto a la configuración: `~/.config/videotranslatorai/logs/` en Linux, `%APPDATA%\VideoTranslatorAI\logs\` en Windows. Un archivo por día, se conservan los últimos 7 días; el botón **Diagnóstico** muestra la ruta. Adjúntalo cuando informes de un problema. Las claves de API y el texto escrito en los campos nunca se registran. Cada línea muestra la hora, el nivel (info, aviso, error, en el idioma de la interfaz, con avisos y errores coloreados en el panel) y el área, por ejemplo [ui] para los clics, [job] para las traducciones, [live] para el tiempo real; cada inicio escribe una cabecera con versión, sistema, GPU y ajustes.

### GUI

```bash
python video_translator_gui.py
```

**Diseño:** las configuraciones de traducción por lotes se encuentran en la columna de la derecha, como una pila de paneles de configuración: **Entrada**, **Traducción**, **Perfil de flujo de trabajo**, **Inicio** y las secciones avanzadas plegables (modelo, motor de traducción, audio, clonación de voz, sincronización de labios, diario, opciones, palabras activas). El área grande a la izquierda es el **reproductor de video integrado** (transporte, lista de reproducción, original A/B versus audio doblado, subtítulos, instantánea, pantalla completa), con la barra de **traducción en tiempo real** debajo. Arrastre una tarjeta por su título o por el controlador **≡** para moverla hacia arriba o hacia abajo en la columna; el orden se guarda (`ui_panel_order`) y se restaura en el siguiente inicio. El panel de registro en la parte inferior se puede ocultar con **Ocultar registro**. Al iniciar, la ventana se abre centrada en el monitor actual (el que está debajo del puntero) y maximizada, por lo que se comporta bien en una configuración de varios monitores.

**Controles del reproductor de video:** los íconos usan colores funcionales consistentes en cada tema, independientemente del color de acento seleccionado:

| controlar | Color |
|---------|--------|
| Reproducir vídeo | Verde |
| Pausa (reemplaza Reproducir mientras se juega) | ámbar |
| Detener la reproducción | rojo coral |
| Anterior / atrás 10 s / adelante 10 s / siguiente | azul |
| Instantánea | violeta |
| Abrir carpeta | oro |

Al pasar el cursor se agrega un fondo teñido sutil. Los controles no disponibles son neutrales; La navegación de la lista de reproducción sigue siendo utilizable después de Detener. La información sobre herramientas y los indicadores de enfoque del teclado siguen estando disponibles, por lo que el color no es la única forma de identificar acciones.

**De archivos locales:**
1. Haga clic en **Agregar** para seleccionar uno o más archivos de video.
2. Elija el idioma de origen y de destino
3. Abra la sección **Modelo** y seleccione un modelo Whisper (`small` es un buen equilibrio entre velocidad y precisión)
4. Elija una voz y ajuste la velocidad de TTS si es necesario
5. *(Opcional)* En **Motor de traducción** seleccione **Google** (predeterminado), **MarianMT** (local/sin conexión), **DeepL Free** o **Ollama LLM** (local, recomendado para doblaje de voz).
6. *(Opcional)* Habilite **Clonación de voz** (XTTS v2) y/o **identificación de personas que hablan (diarización)**
7. *(Opcional)* Habilitar **Sincronización de labios** (Wav2Lip)
8. Haga clic en **Iniciar traducción**

**Desde YouTube (o cualquier sitio compatible):**
1. Pegue una o más URL en el campo **URL** (una por línea)
2. Configurar idioma, modelo y voz como siempre
3. Haga clic en **⬇ Descargar y traducir**

> yt-dlp es compatible con YouTube, Vimeo, Twitter/X, TikTok y [más de 1000 sitios más](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md).

> ⚠️ **Aviso de uso legítimo:** La descarga de videos a través de yt-dlp se considera acceso automatizado por parte de plataformas como YouTube y puede violar sus Términos de servicio. El uso intensivo o repetido de la misma dirección IP puede provocar bloqueos temporales (errores HTTP 429/requiere inicio de sesión). Utilice una VPN o rote su IP si encuentra fallas en la descarga. Esta herramienta está destinada únicamente para uso personal y no comercial. La redistribución del contenido traducido puede infringir los derechos de autor; respete siempre los derechos del creador original. Un 403 que persiste incluso con VPN y sesión iniciada en el navegador suele ser el PO token: consulta la nota bajo la tabla de solución de problemas más abajo.

### Traducción en tiempo real (subtítulos y doblaje de voz experimental)

Mire un archivo local o un enlace de video a pedido resuelto con subtítulos traducidos y traducción hablada opcional. Usa la barra debajo del reproductor:

**Desde un enlace:**

1. Pega un enlace en el campo **URL**
2. Establezca el idioma de origen y de destino, elija una voz y ajuste el control deslizante **Retraso**
3. Seleccione **Voz doblada** y/o **Subtítulos**
4. Para escuchar solo la voz traducida, seleccione **Silenciar audio original** antes de comenzar (en italiano: **Silenzia originale**, junto a la casilla de verificación de subtítulos)
5. Haga clic en **Traducir en tiempo real**: el enlace se resuelve y comienza la traducción.

**Desde un archivo cargado:** cargue un video en el reproductor (Entrada -> Agregar, luego selecciónelo), deje el campo URL vacío, elija la misma configuración en vivo y haga clic en **Traducir en tiempo real**. Una URL tiene prioridad cuando el campo no está vacío.

- **Motor:** MarianMT (sin conexión, predeterminado), Google, DeepL u Ollama. El reconocimiento de voz (Whisper) se ejecuta localmente. Los modelos sin conexión necesitan una descarga inicial.
- **Retraso:** en un archivo en modo diferido, cuántos segundos de traducción se acumulan antes de que la imagen continúe tras una pausa (al menos 8 s con voz, 4 s solo con subtítulos). Si la imagen sigue deteniéndose, el margen crece 4 s hasta 30 s y la barra lo indica.
- **Doblaje de voz:** Reproducción de voz experimental Edge-TTS a través de una segunda instancia mpv. Requiere acceso a Internet y es independiente de la clonación de voz por lotes.
- **Voz de ElevenLabs:** opcional, en Ajustes avanzados > Clonación de voz > **Voz en directo de ElevenLabs**. Introduce tu clave API, compruébala, elige un modelo que hable el idioma de destino y una voz. El texto traducido se envía a ElevenLabs (de pago por carácter); la clave queda en el llavero del sistema. Si la clave o la cuota fallan, continúa Edge-TTS. También se abre desde el botón **ElevenLabs…** de la barra en tiempo real, cuya línea indica qué voz usará el doblaje.
  - Plan gratuito de ElevenLabs (comprobado el 27 de septiembre de 2026): por la API solo funcionan las voces predeterminadas (Roger, Sarah, George, River...), con 10.000 caracteres al mes y como máximo 4 solicitudes a la vez. La ventana marca las voces que requieren un plan de pago.
  - Las voces de la biblioteca de ElevenLabs, las voces clonadas y más caracteres requieren una suscripción de pago a ElevenLabs, comprada a ElevenLabs según sus propios precios y condiciones ([ElevenLabs pricing](https://elevenlabs.io/pricing)). VideoTranslatorAI sigue siendo gratuito, no está afiliado a ElevenLabs ni lo necesita: Edge-TTS es la voz gratuita predeterminada.
  - Modelos para tiempo real, primer audio tras unos: Flash v2.5 0,2 s, Turbo v2.5 0,2 s, v3 Conversational 0,4 s. Multilingual v2 (0,9 s) y v3 (1-2 s) suenan más ricos pero se quedan atrás respecto al vídeo; Turbo v2 y Flash v2 solo hablan inglés.
  - Cuando ElevenLabs rechaza una frase (clave, plan, voz o modelo inexistente, idioma, caracteres agotados, demasiadas solicitudes), la barra en tiempo real indica el motivo y el registro guarda el mensaje original de ElevenLabs.
- **Silenciar audio original:** disponible tanto antes de comenzar como durante la traducción. Silencia toda la banda sonora original, incluida la música y los efectos, pero deja audible la voz traducida. No aísla a la persona que habla en el audio original. Desactívelo para restaurar la banda sonora; se reinicia cuando finaliza la sesión en vivo. El botón del altavoz del reproductor es el silencio general, no este control independiente.
- **Pausar y buscar:** los controles del reproductor de video están conectados a la sesión en vivo; La sincronización de audio de un extremo a otro aún necesita pruebas de aceptación específicas de la plataforma.
- **Límites actuales:** quedan pendientes la calibración de la sincronización del audio y la validación en Windows. Las emisiones en directo que siguen creciendo aún no son compatibles; la etiqueta del modo en directo no implica que se pueda ingerir una emisión mientras crece.

Para un video doblado guardado, use **Descargar y traducir** / **Iniciar traducción** en lugar de la vista previa en tiempo real.

### Bloques de motor de traducción y VPN

Pueden ocurrir dos bloqueos diferentes, con diferentes soluciones:

| Bloquear | Síntoma | Arreglar |
|-------|---------|-----|
| **Descargar** (yt-dlp) | "Inicia sesión para confirmar que no eres un bot", HTTP 429 / 403 | **VPN** / rotar IP, o iniciar sesión en YouTube en su navegador (las cookies se leen automáticamente); o define `yt_dlp_cookies_file` en config.json con un cookies.txt exportado del navegador |
| **Traducción** (punto final gratuito de Google) | "Google Translate no se pudo traducir... tasa de solicitud limitada/bloqueada" | Utilice **MarianMT** (fuera de línea) o **Ollama** (local): sin límite de tasa de solicitud. Una VPN también ayuda. El flujo por lotes ahora **vuelve a MarianMT automáticamente** cuando se bloquea Google. |

**PO token (un 403 que ni la VPN ni el inicio de sesión en el navegador resuelven).** YouTube está imponiendo por oleadas un token GVS Proof-of-Origin (PO) para los datos del vídeo: la página se extrae bien y luego cada stream responde HTTP 403, sea cual sea el cliente. El remedio es un proveedor de PO token para yt-dlp, `bgutil-ytdlp-pot-provider`: un contenedor Docker escuchando en `127.0.0.1:4416` más un plugin pip en el mismo entorno Python que usa la app. Con ambos en marcha, `yt-dlp -v` muestra `PO Token Providers: bgutil` y el 403 desaparece (comprobado en la práctica). Dos advertencias honestas. Primera, vence el bloqueo del token, no la comprobación anti-bot ligada a la IP: en una IP ya marcada puede que sigas necesitando las cookies del navegador descritas en la fila anterior. Segunda, el proveedor es software GPL-3.0 que instalas tú mismo en tiempo de ejecución (como el runtime JS); no viene incluido en esta app. Detalles de configuración, versiones de imagen y plugin: la [PO Token Guide de yt-dlp](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide) y el README del propio proveedor.

```bash
docker run -d --name bgutil-provider --restart unless-stopped -p 127.0.0.1:4416:4416 brainicism/bgutil-ytdlp-pot-provider
pip install bgutil-ytdlp-pot-provider
```

### Temas y apariencia

Haga clic en el ícono de ajustes en el encabezado para abrir **Configuración**:

- **Tema**: Automático (sigue el modo oscuro/claro del sistema operativo), Graphite (predeterminado), Slate, Light, Neon.
- **Skins**: Dex y Handheld (consola de bolsillo, fuente pixelada, marcos gruesos), CRT y CRT Amber (monitor de fósforo de los años 80; el vídeo también recibe curvatura y líneas de barrido mediante un shader de mpv). Graphite sigue siendo el predeterminado.
- **Color de acento**: predeterminado por tema, o azul, verde azulado, violeta, verde, ámbar, rosa.
- **Tamaño del texto**: pequeño, normal, grande, extra grande.
- **Idioma de la interfaz**: 26 idiomas.

Los cambios se aplican inmediatamente, sin reiniciar, y se guardan en el archivo de configuración (`ui_theme`, `ui_accent`, `ui_scale`, `ui_lang`). **Restaurar valores predeterminados** recupera el tema Graphite, el acento predeterminado, el tamaño de texto normal y el orden predeterminado de los paneles de configuración.

### línea de comando

```bash
python video_translator_gui.py video.mp4 --lang-target en
python -m videotranslator video.mp4 --lang-target en
videotranslatorai video.mp4 --lang-target en
```

**Todas las opciones:**

| Opción CLI | Descripción | Predeterminado |
|------|-------------|---------|
| `--output` / `-o` | Ruta de salida del archivo | auto |
| `--output-dir` | Carpeta para archivos traducidos (un lugar, Windows y Linux) | `<videos>/VideoTranslatorAI` |
| `--preflight` | Ejecutar diagnósticos locales y salir sin traducir | - |
| `--preflight-lipsync` | Con`--preflight`, requieren los paquetes Wav2Lip (dlib, facexlib, basicsr) | - |
| `--preflight-player` | Con`--preflight`, requieren el reproductor integrado (python-mpv + libmpv) | - |
| `--model` | Modelo de susurro (`tiny`a`large-v3-turbo`) | `small` |
| `--lang-source` | Lengua materna (`auto`para la detección automática) | `auto` |
| `--lang-target` | Código del idioma de destino (por ejemplo:`it`,`fr`,`de`) | `it` |
| `--voice` | Nombre de voz Edge-TTS | auto |
| `--tts-rate` | Ajuste de la velocidad TTS (por ejemplo:`+10%`,`-20%`) | `+0%` |
| `--subs-only` | Generar`.srt`solo, saltar el doblaje | - |
| `--no-subs` | Saltar`.srt`generación | - |
| `--no-demucs` | Saltar la separación voz/música | - |
| `--no-original-audio` | No añada el audio fuente como pista alternativa | - |
| `--translation-engine` | `google`,`deepl`,`marian`, o`llm_ollama` | `google` |
| `--deepl-key` | DeepL Free API key | - |
| `--ollama-model` | Etiqueta modelo Ollama | `qwen3:8b` |
| `--ollama-url` | URL del demonio de Ollama | `http://localhost:11434` |
| `--ollama-no-slot-aware` | Deshabilitar la indicación con conocimiento de ranura (más rápido, menos limitado) | - |
| `--ollama-thinking` | Habilitar el modo de pensamiento Qwen3 (inferior, menos errores de idioma/gramática) | off |
| `--no-document-context` | Desactivar el contexto a nivel de documento inyectado en las indicaciones Ollama | - |
| `--no-cove` | Desactivar el segundo pase de Cadena de Verificación (Ollama) | - |
| `--diarize` | Activar diarización del altavoz (pyannote) | - |
| `--hf-token` | Token HuggingFace para diarización (regresa al archivo de configuración) | - |
| `--lipsync` | Aplicar Wav2Lip lip sync después de doblaje (primera ejecución descargas ~416 MB) | - |
| `--xtts` | Utilice la clonación de voz Coqui XTTS v2 (~1,8 GB primera ejecución) | - |
| `--xtts-speed` | Factor de velocidad nativo de XTTS (0,5-2,0); sintonizado automáticamente por par de idiomas si se omite | auto |
| `--voicebox` | Clonar la voz a través de un servidor de buzón de voz en ejecución | - |
| `--voicebox-url` | Dirección del buzón de voz | `http://127.0.0.1:17493` |
| `--voicebox-engine` | Motor de buzón de voz (`chatterbox`,`qwen`, ...) | `chatterbox` |
| `--hotwords` | Palabras clave separadas por comas para sesgar la decodificación de Whisper | - |
| `--hotwords-file` | Archivo JSON con palabras calientes (lista plana o por idioma dict) | - |
| `--no-slot-expansion` | Deshabilitar expansión de ranura inteligente / tiempo de préstamo para segmentos apretados | - |
| `--no-sentence-repair` | Desactivar la reparación de límites de frase inteligente | - |
| `--no-whisper-sanity` | Desactivar el control de cordura post-supresor | - |
| `--no-overlap-fade` | Deshabilitar el solapamiento se desvanece, volver a la difícil truncada en TTS rebasar | - |
| `--difficulty-override` | Forzar el perfil de dificultad (`easy`,`medium`,`hard`) | auto |
| `--no-difficulty-profile` | Desactivar el orquestador de perfil de dificultad (utiliza MEDIUM) | - |
| `--batch` | Procesar varios archivos | - |
| `--extract-audio` | Extraer la pista de audio en lugar de traducir | - |
| `--audio-format` | Formato del producto para`--extract-audio`(`mp3`/`m4a`/`opus`/`ogg`/`flac`/`wav`) | `mp3` |
| `--audio-bitrate` | Bitrate (kbps) para una pérdida`--audio-format`(por ejemplo, 320) | auto |
| `--instrumental` | Con`--extract-audio`, mantener sólo el instrumental (Demucs) | - |

### pruebas de integración con modelos reales

El conjunto de pruebas predeterminado evita descargas de modelos reales y largos trabajos de GPU. Para ejecutar comprobaciones empíricas de suscripción voluntaria para la pila local instalada:

```bash
VTAI_RUN_HEAVY_SMOKE=1 python -m unittest discover -s tests -p "test_heavy_smoke.py" -v
```

Estas comprobaciones validan las importaciones reales de Wav2Lip, la disponibilidad de Torch CUDA, la disponibilidad del demonio Ollama y faster-Whisper en voz sintética. Fallan o se saltan intencionalmente cuando el estado del controlador/demonio/modelo local no está listo.

**Ejemplos:**

```bash
# Traduce videos italianos a inglés con MarianMT local
# (descarga el modelo de ~298 MB en el primer uso, luego completamente fuera de línea)
python video_translator_gui.py video.mp4 --lang-source it --lang-target en --translation-engine marian

# Traducir con clonación de voz + identificación de personas que hablan (diarización)
python video_translator_gui.py interview.mp4 --lang-target en --diarize --hf-token hf_xxx

# Traducir con sincronización de labios
python video_translator_gui.py video.mp4 --lang-target en --lipsync

# Solo subtítulos (sin doblaje de voz)
python video_translator_gui.py video.mp4 --lang-target fr --subs-only
```

## Modelos Whisper

| modelo | Tamaño | Velocidad | Precisión |
|-------|------|-------|----------|
| tiny | 75 megas | ⚡⚡⚡⚡ | ★☆☆☆ |
| base | 145 megas | ⚡⚡⚡ | ★★☆☆ |
| small | 465 megas | ⚡⚡ | ★★★☆ |
| medium | 1,5 GB | ⚡ | ★★★★ |
| large-v2/v3 | 3GB | 🐢 | ★★★★★ |
| large-v3-turbo | 1,6GB | ⚡⚡ | ★★★★½ |

> `large-v3-turbo` es una versión destilada de `large-v3` (4 capas de decodificador frente a 32): calidad casi alta a una velocidad aproximada del nivel `medium`. Valor predeterminado recomendado en una GPU moderna cuando la velocidad de transcripción importa; La caída de la calidad del material multilingüe es menor.

> Los modelos se descargan automáticamente en el primer uso.

> ¿No sabes qué modelo va bien en tu PC? Abre **Modelos para este PC** en los ajustes del modelo: recomienda uno según tu hardware y puede medirlo.

## CLI de módulo independiente

El paquete modular expone cuatro herramientas orientadas al usuario que se pueden invocar directamente sin iniciar el proceso completo:

```bash
# Realice una verificación previa de un video para detectar la presencia de rostros (Wav2Lip se omitirá si no está).
python3 -m videotranslator.face_detector path/to/video.mp4
# salida 0 = cara presente, salida 1 = sin cara

# Analice un *_metrics.csv producido por build_dubbed_track.
# Reportes P50/P75/P90/P95 de pre_stretch_ratio, avería de banda de audibilidad,
# ampliar el uso del motor y los N peores valores atípicos con su texto de destino.
python3 -m videotranslator.metrics_csv path/to/video_metrics.csv

# Desinfecta el texto para TTS (reescribe dos puntos, punto y coma, puntos suspensivos, guiones).
echo "alle 10:30 ho detto: andiamo!" | python3 -m videotranslator.tts_text_sanitizer

# Calcule la dificultad del doblaje de voz a partir de un archivo de segmentos .srt o .json ANTES de ejecutar TTS.
python3 -m videotranslator.difficulty_detector path/to/video_it.srt --target-lang it --expansion 1.25
```

Cada herramienta tiene `-h`/`--help` para opciones completas. Son autónomos y reutilizan los mismos módulos en los que se basa el proceso de doblaje de voz, por lo que su salida se mantiene coherente con el tiempo de ejecución.

## Licencia

MIT

### Componentes de terceros

El código del repositorio es MIT. Los instaladores descargan los siguientes componentes de sus propias fuentes en el momento de la instalación; el proyecto no los redistribuye.

- **libmpv** (https://github.com/mpv-player/mpv), el motor del reproductor de vídeo integrado. Windows: primero se prueba la compilación LGPL de zhongfly (https://github.com/zhongfly/mpv-winbuild); una compilación GPL fijada por shinchiro (https://sourceforge.net/projects/mpv-player-windows/files/libmpv/) es la alternativa. `mpv-runtime\BUILD.txt` registra la fuente, el tipo de licencia y la confirmación mpv, y el texto de la licencia se encuentra al lado de la DLL. Linux: el paquete de distribución (`libmpv2`, `libmpv1`, `mpv-libs` o `mpv`).
- **FFmpeg** dentro de libmpv (LGPL o GPL, siguiendo la compilación de libmpv).
- **python-mpv** (`mpv` en PyPI), GPLv2+ o LGPLv2.1+.
- **7-Zip `7zr.exe`** 26.03 (LGPL), utilizado por el instalador de Windows para extraer libmpv y eliminado posteriormente.
- **Vulkan Loader** (Khronos, MIT y Apache-2.0), descargado en Windows solo cuando falta `vulkan-1.dll`.
- **edge-tts** (LGPLv3), utilizado por el canal de doblaje de voz.
- **Modelos MarianMT** (Helsinki-NLP), descargados de Hugging Face Hub en el primer uso bajo sus propias licencias (Apache-2.0 para los modelos `opus-mt`, CC-BY-4.0 para `opus-mt-tc-big`).
- **Voicebox** (MIT, https://github.com/jamiepine/voicebox), opcional, lo instala aparte el usuario; sus motores tienen licencias propias (Chatterbox MIT con marca de agua de audio, pesos de TADA bajo la Llama 3.2 Community License).
- **ElevenLabs** (https://elevenlabs.io), servicio en línea opcional que se usa con la cuenta y la clave API del usuario, según sus propias condiciones.
- Fuentes **Pixelify Sans** y **VT323** (SIL Open Font License 1.1), usadas por las skins: los únicos archivos de terceros incluidos en el repositorio, en `assets/fonts` junto a sus textos de licencia.
