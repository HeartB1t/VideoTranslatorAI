# 🎬 Video Translator AI

[English](README.md) | [All translations](docs/i18n/README.md)

**Read this page in:** [Bahasa Indonesia](docs/i18n/README.id.md) · [Čeština](docs/i18n/README.cs.md) · [Dansk](docs/i18n/README.da.md) · [Deutsch](docs/i18n/README.de.md) · [Español](docs/i18n/README.es.md) · [Français](docs/i18n/README.fr.md) · [Italiano](docs/i18n/README.it.md) · [Magyar](docs/i18n/README.hu.md) · [Nederlands](docs/i18n/README.nl.md) · [Norsk](docs/i18n/README.no.md) · [Polski](docs/i18n/README.pl.md) · [Português](docs/i18n/README.pt.md) · [Română](docs/i18n/README.ro.md) · [Suomi](docs/i18n/README.fi.md) · [Svenska](docs/i18n/README.sv.md) · [Tiếng Việt](docs/i18n/README.vi.md) · [Türkçe](docs/i18n/README.tr.md) · [Ελληνικά](docs/i18n/README.el.md) · [Русский](docs/i18n/README.ru.md) · [Українська](docs/i18n/README.uk.md) · [العربية](docs/i18n/README.ar.md) · [हिन्दी](docs/i18n/README.hi.md) · [中文](docs/i18n/README.zh.md) · [日本語](docs/i18n/README.ja.md) · [한국어](docs/i18n/README.ko.md)

[![tests](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml/badge.svg)](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml)

AI-powered video dubbing tool that automatically transcribes, translates, and re-dubs videos into 26 languages, with local processing options and no API keys required by default. Whisper speech recognition runs locally; Edge-TTS, Google Translate and DeepL require an internet connection. Optional features (DeepL, Speaker Diarization) may require an API key or access token.

![The Video Translator AI main window: video player and translation panels](assets/screenshot.png)

> **v2.0** - modular package, local Ollama translation, quality-profile orchestration, installable Python metadata, and opt-in heavy smoke tests. See [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases) and the commit history for the full list of changes.

> **v2.1.0** - Windows installer hardened (Microsoft Visual C++ runtime, a clear setup log, self-update from GitHub Releases), cleaner logs (one advancing progress bar per download), software video decoding on machines without a GPU, and raised transport buttons. See [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases).

## How it works

1. **Transcription** - [faster-Whisper](https://github.com/SYSTRAN/faster-whisper) transcribes the audio (GPU accelerated)
2. **Voice/music separation** - [Demucs](https://github.com/facebookresearch/demucs) isolates vocals from background music
3. **Translation** - MarianMT (local, offline), Google Translate, DeepL Free, or **Ollama LLM** (Qwen3, slot-aware concise translations)
4. **Speaker diarization** *(optional)* - [pyannote-audio](https://github.com/pyannote/pyannote-audio) identifies who is speaking in each segment
5. **Dubbing** - [Edge-TTS](https://github.com/rany2/edge-tts) (400+ voices) or [Coqui XTTS v2](https://github.com/coqui-ai/TTS) (voice cloning, per-speaker)
6. **Mixing** - dubbed voice mixed back with original background music
7. **Normalization** - final audio normalized to -23 LUFS (EBU R128 broadcast standard)
8. **Lip Sync** *(optional)* - [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) synchronizes mouth movements to the dubbed audio

## Features

- 🖥️ Themed GUI (Tkinter) - no command line needed; Graphite, Slate, Light and Neon themes, accent colours, text size, and cards you can reorder by dragging
- 🕹️ **Skins** - playful looks from the settings: Dex and Handheld recall a pocket console (pixel font, thick frames), CRT and CRT Amber an 80s phosphor monitor, with curvature and scanlines on the video too
- 🔊 **Listen before choosing** - a speaker icon next to the voice plays a sample sentence in the target language (Edge-TTS) or the free sample of an ElevenLabs voice
- 🌍 **26 target languages** with multiple voices per language
- 🌐 **UI in 26 languages** - the interface itself adapts to your language
- 🎬 **YouTube & URL support** - paste any YouTube link and translate directly (powered by yt-dlp)
- ▶️ **Integrated video player** (libmpv/mpv) - colour-coded transport controls, playlist, A/B original vs dubbed audio, subtitles toggle, snapshot, fullscreen, open folder
- ⏱️ **Real-time translation** - watch a local file or a resolved on-demand video link with translated subtitles and a delay slider; engines MarianMT / Google / DeepL / Ollama. Dubbing uses Edge-TTS or, optionally, ElevenLabs voices through a second mpv instance; overlapping lines wait, speed up or fade. Growing live broadcasts are not supported yet.
- 🎵 Voice/music separation via Demucs (keeps background music)
- 🔇 **Mute original audio**, available before and during live translation, silences the video's soundtrack while keeping the translated voice audible. Toggle it off to restore the original audio; it resets when the live session ends.
- 🧠 **MarianMT** - fully local, offline neural translation (Helsinki-NLP, no rate limits, no API key)
- 🤖 **Ollama LLM translation** *(new in v2.0)* - local LLM (Qwen3, Llama, Mistral) producing slot-aware concise translations for natural dubbing, auto-detects/installs/starts/pulls model on first use
- 🎙️ **Voice cloning** - Coqui XTTS v2 clones the original speaker's voice in the target language (~1.8 GB model), with per-segment adaptive speed and multi-seed retry on hallucinations
- 👥 **Speaker diarization** - pyannote-audio 3.1 identifies multiple speakers; XTTS clones each voice separately
- 💋 **Lip Sync** - Wav2Lip GAN synchronizes mouth movements to the dubbed audio (~416 MB model)
- 🔊 **Audio normalization** - automatic -23 LUFS loudness normalization (EBU R128)
- ✏️ Subtitle editor - review and correct subtitles before dubbing
- 📦 Batch processing - translate multiple videos or URLs at once
- ⚡ GPU acceleration via CUDA (falls back to CPU automatically)
- 📄 Optional `.srt` subtitle export
- 🔁 **DeepL Free** translation engine (optional - 500k chars/month, requires free API key)
- 🔧 **Auto-install** - missing Python packages and ffmpeg are installed automatically on first launch
- 🧮 **Models for this PC** - detects CPU, RAM, GPU, VRAM and free disk, recommends speech, translation and voice models for speed, balance or quality, downloads and verifies Whisper models, and benchmarks them on your own video
- 🗣️ **ElevenLabs voices** *(optional, online, paid)* - natural multilingual voices for the live dub with your own API key; Edge-TTS takes over if the key or the quota fails
- 🧬 **Voicebox voice cloning** *(optional)* - clones the speaker's voice through a separate local [Voicebox](https://github.com/jamiepine/voicebox) server; the video falls back to Edge-TTS when it is not running

## Supported languages

Arabic, Chinese, Czech, Danish, Dutch, English, Finnish, French, German, Greek,
Hindi, Hungarian, Indonesian, Italian, Japanese, Korean, Norwegian, Polish,
Portuguese, Romanian, Russian, Spanish, Swedish, Turkish, Ukrainian, Vietnamese

## Voice Catalog

The Edge-TTS voice catalog is defined in `LANGUAGES` near the top of
`video_translator_gui.py`. That dictionary is the source of truth for target
language names, GUI voice radio buttons, and the CLI fallback voice when
`--voice` is omitted.

Claude/project-maintenance notes mirror this location in `CLAUDE.md` under
**Voice Catalog Source Of Truth**, so future code agents know where to update
voices and where the README points users.

## Translation engines

| Engine | Setup | Limits | Quality |
|--------|-------|--------|---------|
| **Google Translate** *(default)* | None | Unofficial scraping - may be throttled on large videos | ★★★★ |
| **MarianMT** | None - downloads ~298 MB per language pair on first use | None - fully offline after download | ★★★★ |
| **DeepL Free** | Free API key at [deepl.com](https://www.deepl.com/pro-api) | 500k chars/month | ★★★★★ |
| **Ollama LLM** *(recommended for dubbing - new in v2.0)* | Auto-installed on first use (~1 GB Ollama + 5 GB model) | None - fully local | ★★★★★ |

> **MarianMT** uses [Helsinki-NLP/opus-mt](https://huggingface.co/Helsinki-NLP) models, cached locally after the first download. Requires explicit source language (auto-detect not supported - select source language manually). Required Python packages (`sacremoses`, `sentencepiece`) are installed automatically on first selection if missing.

> **Ollama LLM** *(new in v2.0)* is the recommended engine for dubbing because it produces translations aware of the target time slot. Where MarianMT translates literally and produces Italian / Spanish / French ~25% longer than English (forcing audible audio compression on the TTS), the LLM is prompted to keep each segment concise and natural for spoken delivery, achieving a typical char-ratio of 0.85-0.95 vs source. The default model is `qwen3:8b` (5.2 GB on disk, ~6 GB VRAM); `qwen3:4b-instruct` (~3 GB) is the lightweight option, `qwen3:14b` the higher-quality one. The pipeline auto-detects the Ollama binary, auto-installs it via the official installer on first use (with consent popup), starts the daemon and pulls the chosen model - no manual setup required. Falls back gracefully to Google Translate if anything is missing.

## Voice Cloning (XTTS v2)

When enabled, the app extracts the speaker's voice from the original video and uses it as reference to clone the voice in the target language.

- Supported languages: AR, ZH, CS, DE, EN, ES, FR, HI, HU, IT, JA, KO, NL, PL, PT, RU, TR (17/26)
- For the remaining 9 languages, Edge-TTS is used automatically as fallback
- Model (~1.8 GB) downloaded automatically on first use to `~/.local/share/tts/`
- **VAD-filtered reference** (v1.4): 10-15 s of continuous speech selected from the original audio via [silero-vad](https://github.com/snakers4/silero-vad) for better voice cloning quality
- **Generation speed** configurable (`xtts_speed`, default `1.25`): higher values reduce post-processing audio compression artifacts when the translated text is longer than the source slot. Tune via `~/.config/videotranslatorai/config.json` or CLI `--xtts-speed`
- Runs on CUDA or CPU

## Speaker Diarization (pyannote-audio)

When enabled, the app identifies who is speaking in each segment. Combined with Voice Cloning, each speaker's voice is cloned separately - ideal for interviews, podcasts, and multi-person videos.

- Requires a free [HuggingFace token](https://huggingface.co/settings/tokens) (one-time registration)
- **Token stored securely** (v1.4) via the OS keyring: Windows Credential Manager, macOS Keychain, Linux Secret Service. Automatic migration from previous plaintext JSON storage
- After the first download, works fully offline
- Model: `pyannote/speaker-diarization-3.1`

## Lip Sync (Wav2Lip)

When enabled, the app applies Wav2Lip GAN to synchronize the subject's mouth movements with the dubbed audio - the person appears to speak the translated language.

- Model (~416 MB) and repo cloned automatically on first use to `~/.local/share/wav2lip/`
- Runs on CUDA (recommended) or CPU
- Increases processing time significantly
- Works best on videos with a single, clearly visible face

## Models for this PC

Advanced settings > Model > **Models for this PC** opens a window that reads the hardware (CPU, RAM, GPU and usable VRAM, free disk) without changing anything and recommends one model for each stage: speech recognition for files and for live, translation and voice.

- Choose **Speed**, **Balanced** or **Quality**: each recommendation lists the reasons behind it.
- Every other option stays selectable and is rated for this PC: fits, tight, too big, not enough disk or online service.
- **Download** fetches a missing Whisper model, with progress and Cancel, and verifies every file against the Hugging Face checksums; nothing is downloaded before you press it.
- **Benchmark** times the chosen model on the loaded video (load, first line, speed); the audio never leaves the PC.
- **Apply** sets the models; **Restore previous** brings back the earlier choice. NVIDIA GPUs are used through CUDA; AMD (ROCm) and Apple GPUs are shown but the speech models run on the CPU there.

## Voicebox (voice cloning by a local server)

[Voicebox](https://github.com/jamiepine/voicebox) (MIT) is a separate program that clones voices. Install and start it on its own; this app only calls its local API and never installs it.

- Advanced settings > Voice cloning > **Voicebox**: set the address (default `http://127.0.0.1:17493`), the engine (`chatterbox` by default) and press **Check**.
- For each video a temporary voice is cloned from a clean sample of the speaker (one per speaker with diarization) and removed afterwards.
- Only an address on this PC is accepted, because the Voicebox API has no authentication.
- If Voicebox does not answer or does not support the target language, the video is dubbed with Edge-TTS.

## Extract audio

Extract the audio from a local file or a URL instead of translating it. Choose a format (MP3, M4A, Opus, OGG, FLAC or WAV) and, for lossy formats, a bitrate. The instrumental mode removes the voice with Demucs and keeps only the music.

From the command line:

```bash
python video_translator_gui.py video.mp4 --extract-audio --audio-format mp3 --audio-bitrate 320
python video_translator_gui.py video.mp4 --extract-audio --instrumental --audio-format flac
```

In the graphical interface, the Extract audio controls sit in the Input card: pick a format and a bitrate, enable the instrumental option to keep only the music, then press Extract.

## Requirements

- Python 3.10+ (the Windows installer provisions 3.11.9 automatically)
- Windows 10 / 11 (x64), Linux, or macOS
- **NVIDIA GPU strongly recommended** - see GPU table below
- 20 GB free disk space for a full install (PyTorch CUDA, Whisper large-v3, XTTS, Wav2Lip)

> **ffmpeg and all Python packages are installed automatically** on first launch if missing. No manual setup required.

**Optional system dependency** - `rubberband-cli` (Linux: `sudo apt install rubberband-cli`, macOS: `brew install rubberband`). When installed it is used for pitch-preserving time-stretching in the profile-controlled quality band (default 1.15-1.50, up to 1.65 for hard content), removing the residual "chipmunk" effect on cloned XTTS voices. The pipeline runs unchanged without it (auto-fallback to ffmpeg `atempo`). Quality profiles now prefer extra short-translation retries over extreme audio speed-up.

### GPU support

The pipeline uses five GPU-accelerated components (faster-whisper, Demucs, XTTS, Wav2Lip, pyannote). GPU coverage is not uniform across vendors:

| GPU | Windows | Linux | Notes |
|-----|---------|-------|-------|
| **NVIDIA** (RTX 20xx or newer, CUDA 12.4 driver) | ✅ full acceleration | ✅ full acceleration | **Recommended.** All 5 components run on GPU. |
| **AMD** (Radeon) | ⚠️ incomplete (DirectML does not support XTTS and faster-whisper) | ⚠️ partial (ROCm works for Demucs/XTTS/pyannote but faster-whisper only supports CUDA) | Works but Whisper transcription stays on CPU and dominates the total time. |
| **Intel Arc** | ⚠️ immature PyTorch XPU support | ⚠️ same | Not tested. |
| **None (CPU only)** | ✅ works | ✅ works | Expect **10-20× slower** than realtime. A 5-minute clip may take 50+ minutes just to transcribe with Whisper large-v3. |

**Recommended NVIDIA VRAM:**

| VRAM | Typical cards | Experience |
|------|---------------|-----------|
| 6 GB | GTX 1660, RTX 2060 | Usable, can't run XTTS + Wav2Lip concurrently |
| 8 GB | RTX 3060 Ti, 4060 | Full pipeline, no margin |
| **12 GB+** | **RTX 3060 12GB, 4070, 4080** | **Recommended - comfortable** |
| 24 GB | RTX 3090, 4090 | Headroom for large batches |

## Installation

### Windows

Step by step, no command line needed. Tested on a clean Windows 11 PC.

1. **Download** the project: the green **Code** button → **Download ZIP**, or the latest zip from [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases). Extract it to any folder, for example the Desktop.
2. **Install**: right-click `setup_windows.bat` → **Run as administrator** → press `1` (Install). If SmartScreen says "Windows protected your PC", click **More info** → **Run anyway**: the script is plain text, you can open it with Notepad.
3. **Wait**: on a fresh PC with a fast connection it takes about 15 minutes and 8 GB of disk. The installer downloads and sets up, in this order:
   - Python 3.11 (system-wide) and the Microsoft Visual C++ runtime, when missing
   - the Python packages: PyTorch (CUDA 12.4 with an NVIDIA GPU, the CPU build otherwise), faster-whisper, Demucs, coqui-tts, pyannote and the Wav2Lip stack
   - Git for Windows (for Wav2Lip), ffmpeg and the integrated video player (libmpv in `mpv-runtime`; optional, everything else works without it)
   - a **Desktop shortcut** for every Windows account on the PC and a **Start Menu** folder with the application and **Update Video Translator AI**
4. **Start** it from the Desktop shortcut or the Start Menu. Without an NVIDIA GPU the app works on the CPU, only slower: choose a small Whisper model.

> Everything is installed system-wide under `%ProgramFiles%\VideoTranslatorAI`, so every Windows user on the machine finds the shortcut ready. Each run of `setup_windows.bat` writes a log to `%USERPROFILE%\VideoTranslatorAI-setup.log`: attach it when you report a problem. If the installer ends with **INSTALLATION INCOMPLETE**, run it again and choose `[2] Repair / Update`. VS C++ Build Tools are not required: the maintained `coqui-tts` fork ships pre-built wheels.

### Linux / macOS

```bash
# Python 3.11 to 3.13 (PyTorch has no wheels for 3.14 yet): on a distribution whose python3 is 3.14, use python3.13 in the commands below
# Clone the repo
git clone https://github.com/HeartB1t/VideoTranslatorAI.git
cd VideoTranslatorAI

# Optional: install the tested NVIDIA CUDA 12.4 PyTorch stack up front
pip install --break-system-packages --index-url https://download.pytorch.org/whl/cu124 -r requirements/gpu-cu124.txt

# Optional: pre-install all Python runtime packages instead of letting the GUI
# install missing packages on first run
pip install --break-system-packages -r requirements.txt

# Optional: the integrated video player (libmpv from the distribution, python-mpv from PyPI)
sudo apt install libmpv2        # Fedora: mpv-libs, Arch: mpv, openSUSE: libmpv2
pip install --break-system-packages -r requirements/player.txt

# Optional: install the project as an editable Python package
pip install --break-system-packages --no-deps -e .

# Launch from source
python video_translator_gui.py

# Or, after editable/package install
videotranslatorai
videotranslatorai --preflight
```

> For a source launch, Python, Tkinter and pip must already be installed. Automatic dependency installation runs in the GUI; the CLI reports missing dependencies.

> On first launch the GUI detects any missing packages (faster-whisper, Demucs, Edge-TTS, etc.) and installs them automatically, streaming the output to the log window. ffmpeg is also installed automatically via `apt-get` / `dnf` / `pacman` (Linux) or downloaded from GitHub (Windows). Started with a Python that PyTorch does not support, the app restarts by itself with a supported one found on the PC.

> The header shows a **Player** badge. When libmpv or python-mpv is missing, the left pane says what is missing and offers **Install player**: on Linux it uses the package manager through pkexec (then `sudo -n`) and shows the manual command when neither works; on Windows it asks before downloading libmpv for the current user (about 32 MB).

### Requirement profiles

Keep `requirements/` alongside `requirements.txt` and `setup_windows.bat`. These profiles are required for installation and repair. The root `requirements.txt` includes all runtime profiles; `requirements/dev.txt` is only for development and tests.

| File | Purpose |
|------|---------|
| `requirements.txt` | Full, backward-compatible runtime install. |
| `requirements/core.txt` | Default pipeline packages used by GUI/CLI. |
| `requirements/optional.txt` | XTTS, MarianMT tokenizers, diarization, VAD, keyring. |
| `requirements/wav2lip.txt` | Wav2Lip runtime and face-detection stack (`new-basicsr`, `facexlib`, `dlib`). |
| `requirements/gpu-cu124.txt` | PyTorch stack tested with NVIDIA CUDA 12.4 wheels. |
| `requirements/player.txt` | Integrated video player: python-mpv (needs libmpv from the system or from the Windows installer). |
| `requirements/dev.txt` | Lightweight dependencies used by CI/unit tests. |

## Update

### Windows

Start Menu → **Video Translator AI** → **Update Video Translator AI** (it asks for administrator rights), or run `setup_windows.bat` as administrator and choose `[2] Repair / Update`. The installer checks [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases): when a newer version exists it downloads the release, verifies its SHA256 checksum and installs it; otherwise it repairs the current files. Your settings, saved keys, downloaded models and translated videos are kept. Without an internet connection the update is skipped and the repair goes on.

### Linux / macOS

```bash
cd VideoTranslatorAI
git pull
pip install --break-system-packages -r requirements.txt
```

## Uninstall

### Windows

Run `setup_windows.bat` (right-click → **Run as administrator**) and pick `[3] Uninstall` from the menu. Three uninstall sub-modes are offered:

| Mode | Admin required | Scope |
|------|----------------|-------|
| **[1] Full uninstall - one click** | ✅ | Removes the app folder, the Desktop shortcut and the Start Menu entries, ffmpeg from machine PATH, every user's HF model cache (Whisper/XTTS) and config (`HF token`), and all Python AI packages installed by the installer. At the end it also asks (opt-in) whether to silently uninstall **Python 3.11** and **Git for Windows** via their registry quiet-uninstall strings. Uninstalling Python 3.11 also removes the packages pip installed for it in the current user's folder (`%APPDATA%\Python\Python311`), unless another Python 3.11 is still installed. |
| **[2] Current user only** | ❌ | Removes only the running user's VTAI config, HF/XTTS cache, and legacy per-user install. **Leaves the system-wide installation intact** so other Windows accounts on the PC can keep using the app. |
| **[3] Custom - granular** | ✅ for system items, ❌ for user items | Y/N prompt for each category: app folder, shortcut, machine PATH, per-user legacy installs, per-user configs/caches, then grouped Python packages (TTS, PyTorch stack, Whisper+ctranslate2, Demucs, Wav2Lip deps, pyannote, pipeline utilities), and finally optional Python 3.11 and Git. |

Every mode also removes what the app keeps for the user: config and daily logs (`%APPDATA%\VideoTranslatorAI`), app data with the player, JavaScript and Wav2Lip runtimes (`%LOCALAPPDATA%\VideoTranslatorAI`), temporary files of real time (`%TEMP%\VideoTranslatorAI`), the MarianMT models, and the saved keys (HF token, ElevenLabs) from Windows Credential Manager. Keys are stored per Windows account: each account removes its own with `[2]`.

**Never removed automatically:** Visual Studio C++ Build Tools (if present from older runs) and the Microsoft Visual C++ runtime, which other programs share. Use *Apps and features* in Windows Settings to remove them manually if desired. The setup log `%USERPROFILE%\VideoTranslatorAI-setup.log` is kept on purpose.

### Linux / macOS

No dedicated uninstaller - remove manually:

```bash
# Python packages installed by the GUI's auto-installer
pip uninstall -y faster-whisper demucs soundfile edge-tts deep-translator pydub \
    yt-dlp pyloudnorm sentencepiece sacremoses pyannote.audio torchcodec \
    coqui-tts transformers torch torchaudio torchvision new-basicsr basicsr facexlib dlib ctranslate2 mpv

# User data and model caches
rm -rf ~/.cache/huggingface/hub/models--*whisper*
rm -rf ~/.cache/huggingface/hub/models--*XTTS* ~/.cache/huggingface/hub/models--*coqui*
rm -rf ~/.cache/huggingface/hub/models--*pyannote*
rm -rf ~/.local/share/tts ~/.local/share/wav2lip ~/.cache/wav2lip
rm -rf ~/.config/videotranslatorai          # config (themes, panel order, settings)
rm -rf ~/.local/share/fonts/VideoTranslatorAI   # fonts of the skins
rm -rf ~/.cache/huggingface/hub/models--Helsinki-NLP--opus-mt*   # MarianMT translation models
rm -rf ~/.local/share/VideoTranslatorAI                          # app data (JavaScript runtime for yt-dlp)
rm -rf "${TMPDIR:-/tmp}/VideoTranslatorAI"                       # temporary files of real time
# saved keys (HF token, ElevenLabs)
python3 -c "import keyring; [keyring.delete_password('VideoTranslatorAI', u) for u in ('hf_token', 'elevenlabs_api_key') if keyring.get_password('VideoTranslatorAI', u)]"
rm -f  ~/.videotranslatorai_config.json     # legacy config of versions <= 1.9, if present
```

## Usage

### Diagnostics

```bash
python video_translator_gui.py --preflight
python video_translator_gui.py --preflight --preflight-lipsync
python video_translator_gui.py --preflight --preflight-player
python -m videotranslator --preflight
```

Runs local environment diagnostics without starting translation or installing
anything. `--preflight-lipsync` treats Wav2Lip face packages as required,
which is useful before enabling **Lip Sync**. The GUI exposes the same base
check from the log panel's **Diagnostics** button. `--preflight-player` treats the integrated video player (python-mpv and a loadable libmpv) as required. `python -m videotranslator.libmpv_runtime check` probes libmpv alone (exit 0 ready, 2 unavailable).

**Log file:** everything the log panel shows (every click and choice, results, pipeline steps, errors with their details) is also saved to `logs/videotranslator.log` next to the config: `~/.config/videotranslatorai/logs/` on Linux, `%APPDATA%\VideoTranslatorAI\logs\` on Windows. One file per day, the last 7 days are kept; the **Diagnostics** button shows the path. Attach it when you report a problem. API keys and the text typed in the fields are never written. Each line shows the time, the level (info, warning, error, in the interface language, with warnings and errors coloured in the panel) and the area, such as [ui] for clicks, [job] for translations, [live] for real time; every start writes a header with version, system, GPU and settings.

### GUI

```bash
python video_translator_gui.py
```

**Layout:** batch translation settings live in the column on the right, as a stack of
cards: **Input**, **Translation**, **Workflow profile**, **Start**, and the
collapsible advanced sections (model, translation engine, audio, voice
cloning, lip sync, diarization, options, hotwords). The large area on the
left is the **integrated video player** (transport, playlist, A/B original vs
dubbed audio, subtitles, snapshot, fullscreen), with the **real-time
translation** bar underneath it. Drag a card by its title or by the **≡**
handle to move it up or down the column; the order is saved (`ui_panel_order`)
and restored at the next start. The log panel at the bottom can be hidden with
**Hide log**. On start the window opens centered on the current monitor (the one
under the pointer) and maximized, so it behaves well on a multi-monitor setup.

**Player controls:** icons use consistent functional colours in every theme,
independent of the selected accent colour:

| Control | Colour |
|---------|--------|
| Play | Green |
| Pause (replaces Play while playing) | Amber |
| Stop | Coral red |
| Previous / back 10 s / forward 10 s / next | Blue |
| Snapshot | Violet |
| Open folder | Gold |

Hovering adds a subtle tinted background. Unavailable controls are neutral;
playlist navigation remains usable after Stop. Tooltips and keyboard focus
indicators remain available, so colour is not the only way to identify actions.

**From local files:**
1. Click **Add** to select one or more video files
2. Choose source and target language
3. Open the **Model** section and select a Whisper model (`small` is a good balance of speed/accuracy)
4. Pick a voice and adjust TTS speed if needed
5. *(Optional)* In **Translation engine** select **Google** (default), **MarianMT** (local/offline), **DeepL Free**, or **Ollama LLM** (local, recommended for dubbing)
6. *(Optional)* Enable **Voice Cloning** (XTTS v2) and/or **Speaker Diarization**
7. *(Optional)* Enable **Lip Sync** (Wav2Lip)
8. Click **Start Translation**

**From YouTube (or any supported site):**
1. Paste one or more URLs in the **URL** field (one per line)
2. Configure language, model and voice as usual
3. Click **⬇ Download & Translate**

> yt-dlp supports YouTube, Vimeo, Twitter/X, TikTok, and [1000+ other sites](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md).

> ⚠️ **Fair use notice:** Downloading videos via yt-dlp is considered automated access by platforms like YouTube and may violate their Terms of Service. Heavy or repeated use from the same IP address can result in temporary blocks (HTTP 429 / sign-in required errors). Use a VPN or rotate your IP if you encounter download failures. This tool is intended for personal, non-commercial use only. Redistribution of translated content may infringe copyright - always respect the original creator's rights. A 403 that persists even with a VPN and a browser login is usually the PO token: see the note under the troubleshooting table below.

### Real-time translation (subtitles and experimental dubbing)

Watch a local file or a resolved on-demand video link with translated subtitles
and optional spoken translation. Use the bar under the player:

**From a link:**

1. Paste a link in the **URL** field
2. Set source and target language, choose a voice and adjust the **Delay** slider
3. Select **Dubbed voice** and/or **Subtitles**
4. To hear only the translated voice, select **Mute original audio** before
   starting (in Italian: **Silenzia originale**, next to the subtitle checkbox)
5. Click **Translate in real time** - the link is resolved and translation starts

**From a loaded file:** load a video in the player (Input -> Add, then select
it), leave the URL field empty, choose the same live settings, and click
**Translate in real time**. A URL takes priority when the field is not empty.

- **Engine:** MarianMT (offline, default), Google, DeepL, or Ollama. Speech
  recognition (Whisper) runs locally. Offline models need an initial download.
- **Delay:** on a file in delayed mode, how many seconds of translation are buffered before the picture resumes after a pause (at least 8 s with the voice, 4 s with subtitles only). When the picture keeps stopping, the buffer grows by 4 s up to 30 s and the bar says so.
- **Voice dubbing:** experimental Edge-TTS speech playback through a second mpv
  instance. It requires internet access and is separate from batch voice cloning.
- **ElevenLabs voice:** optional, in Advanced settings > Voice cloning > **ElevenLabs live voice**. Enter your API key, check it, pick a model that speaks the target language and a voice. The translated text is sent to ElevenLabs (paid per character); the key stays in the system keyring. If the key or the quota fails, Edge-TTS continues. It also opens from the **ElevenLabs…** button of the real-time bar, whose line tells which voice the dub will use.
  - Free ElevenLabs plan (checked on 27 September 2026): only the default voices (Roger, Sarah, George, River...) work through the API, with 10,000 characters a month and at most 4 requests at a time. The window tags the voices that need a paid plan.
  - Voices from the ElevenLabs library, cloned voices and more characters need a paid ElevenLabs subscription, bought from ElevenLabs under its own prices and terms ([ElevenLabs pricing](https://elevenlabs.io/pricing)). VideoTranslatorAI stays free, is not affiliated with ElevenLabs and does not need it: Edge-TTS is the free default voice.
  - Models for real time, first audio after about: Flash v2.5 0.2 s, Turbo v2.5 0.2 s, v3 Conversational 0.4 s. Multilingual v2 (0.9 s) and v3 (1-2 s) sound richer but lag behind the video; Turbo v2 and Flash v2 speak English only.
  - When ElevenLabs refuses a voice line (key, plan, voice or model not found, language, characters used up, too many requests), the real-time bar says why and the log keeps ElevenLabs' own message.
- **Mute original audio:** available both before starting and during translation.
  It silences the entire original soundtrack, including music and effects, but
  leaves the translated voice audible. It does not isolate the original speaker.
  Toggle it off to restore the soundtrack; it resets when the live session ends.
  The player's speaker button is the general mute, not this independent control.
- **Pause and seek:** player controls are connected to the live session;
  end-to-end audio synchronization still needs platform-specific acceptance tests.
- **Current limits:** audio timing calibration and Windows acceptance remain open. Growing live broadcasts are not supported yet; the live mode label does not imply support for ingesting a broadcast as it grows.

For a saved dubbed video, use **Download & Translate** / **Start Translation**
instead of the real-time preview.

### Translation engine blocks and VPN

Two different blocks can happen, with different fixes:

| Block | Symptom | Fix |
|-------|---------|-----|
| **Download** (yt-dlp) | "Sign in to confirm you're not a bot", HTTP 429 / 403 | **VPN** / rotate IP, or be logged into YouTube in your browser (cookies are read automatically); or set `yt_dlp_cookies_file` in config.json to a cookies.txt exported from the browser |
| **Translation** (Google free endpoint) | "Google Translate could not translate... rate limited/blocked" | Use **MarianMT** (offline) or **Ollama** (local) - no rate limit. A VPN also helps. The batch flow now **falls back to MarianMT automatically** when Google is blocked. |

**PO token (a 403 that neither a VPN nor the browser login clears).** YouTube is rolling out, in waves, a GVS Proof-of-Origin (PO) token for the video data: the page extracts fine, then every stream answers HTTP 403, whatever the client. The remedy is a PO token provider for yt-dlp, `bgutil-ytdlp-pot-provider`: a Docker container listening on `127.0.0.1:4416` plus a pip plugin in the same Python environment the app uses. With both running, `yt-dlp -v` shows `PO Token Providers: bgutil` and the 403 disappears (verified in the field). Two honest caveats. First, it beats the token block, not the IP-bound bot check: on an IP that is already flagged you may still need the browser cookies described in the row above. Second, the provider is GPL-3.0 software that you install yourself at runtime (like the JS runtime); it is not bundled with this app. Setup details, image and plugin versions: the [yt-dlp PO Token Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide) and the provider's own README.

```bash
docker run -d --name bgutil-provider --restart unless-stopped -p 127.0.0.1:4416:4416 brainicism/bgutil-ytdlp-pot-provider
pip install bgutil-ytdlp-pot-provider
```

### Themes and appearance

Click the gear icon in the header to open **Settings**:

- **Theme**: Automatic (follows the OS dark/light mode), Graphite (default), Slate, Light, Neon.
- **Skin**: Dex and Handheld (pocket console, pixel font, thick frames), CRT and CRT Amber (80s phosphor monitor; the video gets curvature and scanlines through an mpv shader). Graphite stays the default.
- **Accent colour**: default per theme, or blue, teal, violet, green, amber, rose.
- **Text size**: small, normal, large, extra large.
- **Interface language**: 26 languages.

Changes apply immediately, without restarting, and are saved in the config file
(`ui_theme`, `ui_accent`, `ui_scale`, `ui_lang`). **Restore defaults** brings
back the Graphite theme, the default accent, the normal text size and the
default order of the cards.

### Command line

```bash
python video_translator_gui.py video.mp4 --lang-target en
python -m videotranslator video.mp4 --lang-target en
videotranslatorai video.mp4 --lang-target en
```

**All options:**

| Flag | Description | Default |
|------|-------------|---------|
| `--output` / `-o` | Output file path | auto |
| `--output-dir` | Folder for translated files (one place, Windows and Linux) | `<videos>/VideoTranslatorAI` |
| `--preflight` | Run local diagnostics and exit without translating | - |
| `--preflight-lipsync` | With `--preflight`, require the Wav2Lip packages (dlib, facexlib, basicsr) | - |
| `--preflight-player` | With `--preflight`, require the integrated player (python-mpv + libmpv) | - |
| `--model` | Whisper model (`tiny` to `large-v3-turbo`) | `small` |
| `--lang-source` | Source language (`auto` for auto-detect) | `auto` |
| `--lang-target` | Target language code (e.g. `it`, `fr`, `de`) | `it` |
| `--voice` | Edge-TTS voice name | auto |
| `--tts-rate` | TTS speed adjustment (e.g. `+10%`, `-20%`) | `+0%` |
| `--subs-only` | Generate `.srt` only, skip dubbing | - |
| `--no-subs` | Skip `.srt` generation | - |
| `--no-demucs` | Skip voice/music separation | - |
| `--no-original-audio` | Do not add the source audio as an alternate track | - |
| `--translation-engine` | `google`, `deepl`, `marian`, or `llm_ollama` | `google` |
| `--deepl-key` | DeepL Free API key | - |
| `--ollama-model` | Ollama model tag | `qwen3:8b` |
| `--ollama-url` | Ollama daemon URL | `http://localhost:11434` |
| `--ollama-no-slot-aware` | Disable slot-aware prompting (faster, less constrained) | - |
| `--ollama-thinking` | Enable Qwen3 thinking mode (slower, fewer idiom/grammar errors) | off |
| `--no-document-context` | Disable the document-level context injected into Ollama prompts | - |
| `--no-cove` | Disable the Chain-of-Verification second pass (Ollama) | - |
| `--diarize` | Enable speaker diarization (pyannote) | - |
| `--hf-token` | HuggingFace token for diarization (falls back to the config file) | - |
| `--lipsync` | Apply Wav2Lip lip sync after dubbing (first run downloads ~416 MB) | - |
| `--xtts` | Use Coqui XTTS v2 voice cloning (~1.8 GB first run) | - |
| `--xtts-speed` | XTTS native speed factor (0.5-2.0); auto-tuned per language pair if omitted | auto |
| `--voicebox` | Clone the voice through a running Voicebox server | - |
| `--voicebox-url` | Voicebox address | `http://127.0.0.1:17493` |
| `--voicebox-engine` | Voicebox engine (`chatterbox`, `qwen`, ...) | `chatterbox` |
| `--hotwords` | Comma-separated hotwords to bias Whisper decoding | - |
| `--hotwords-file` | JSON file with hotwords (flat list or per-language dict) | - |
| `--no-slot-expansion` | Disable smart slot expansion / time borrowing for tight segments | - |
| `--no-sentence-repair` | Disable smart sentence-boundary repair | - |
| `--no-whisper-sanity` | Disable the post-Whisper sanity check | - |
| `--no-overlap-fade` | Disable overlap fade, revert to hard-truncate on TTS overshoot | - |
| `--difficulty-override` | Force the difficulty profile (`easy`, `medium`, `hard`) | auto |
| `--no-difficulty-profile` | Disable the difficulty-profile orchestrator (use MEDIUM) | - |
| `--batch` | Process multiple files | - |
| `--extract-audio` | Extract the audio track instead of translating | - |
| `--audio-format` | Output format for `--extract-audio` (`mp3`/`m4a`/`opus`/`ogg`/`flac`/`wav`) | `mp3` |
| `--audio-bitrate` | Bitrate (kbps) for a lossy `--audio-format` (e.g. 320) | auto |
| `--instrumental` | With `--extract-audio`, keep only the instrumental (Demucs) | - |

### Heavy Smoke Tests

The default test suite avoids real model downloads and long GPU work. To run
opt-in empirical checks for the installed local stack:

```bash
VTAI_RUN_HEAVY_SMOKE=1 python -m unittest discover -s tests -p "test_heavy_smoke.py" -v
```

These checks validate real Wav2Lip imports, Torch CUDA availability, Ollama
daemon availability, and faster-Whisper on synthetic speech. They intentionally
fail or skip when the local driver/daemon/model state is not ready.

**Examples:**

```bash
# Translate Italian video to English with local MarianMT
# (downloads ~298 MB model on first use, then fully offline)
python video_translator_gui.py video.mp4 --lang-source it --lang-target en --translation-engine marian

# Translate with voice cloning + speaker diarization
python video_translator_gui.py interview.mp4 --lang-target en --diarize --hf-token hf_xxx

# Translate with lip sync
python video_translator_gui.py video.mp4 --lang-target en --lipsync

# Subtitles only (no dubbing)
python video_translator_gui.py video.mp4 --lang-target fr --subs-only
```

## Whisper models

| Model | Size | Speed | Accuracy |
|-------|------|-------|----------|
| tiny | 75 MB | ⚡⚡⚡⚡ | ★☆☆☆ |
| base | 145 MB | ⚡⚡⚡ | ★★☆☆ |
| small | 465 MB | ⚡⚡ | ★★★☆ |
| medium | 1.5 GB | ⚡ | ★★★★ |
| large-v2/v3 | 3 GB | 🐢 | ★★★★★ |
| large-v3-turbo | 1.6 GB | ⚡⚡ | ★★★★½ |

> `large-v3-turbo` is a distilled version of `large-v3` (4 decoder layers vs 32) - near-large quality at roughly `medium`-tier speed. Recommended default on a modern GPU when transcription speed matters; quality drop on multilingual material is minor.

> Models are downloaded automatically on first use.

> Not sure which model fits your PC? Open **Models for this PC** in the model settings: it recommends one from your hardware and can benchmark it.

## Standalone module CLIs

The modular package exposes four user-facing tools that can be invoked directly without launching the full pipeline:

```bash
# Pre-flight a video for face presence (Wav2Lip would skip if absent).
python3 -m videotranslator.face_detector path/to/video.mp4
# exit 0 = face present, exit 1 = no face

# Analyse a *_metrics.csv produced by build_dubbed_track.
# Reports P50/P75/P90/P95 of pre_stretch_ratio, audibility band breakdown,
# stretch engine usage, and the top-N worst outliers with their target text.
python3 -m videotranslator.metrics_csv path/to/video_metrics.csv

# Sanitize text for TTS (rewrites colons, semicolons, ellipsis, dashes).
echo "alle 10:30 ho detto: andiamo!" | python3 -m videotranslator.tts_text_sanitizer

# Estimate dubbing difficulty from a .srt or .json segments file BEFORE running TTS.
python3 -m videotranslator.difficulty_detector path/to/video_it.srt --target-lang it --expansion 1.25
```

Each tool has `-h`/`--help` for full options. They are self-contained and reuse the same modules the dubbing pipeline relies on, so their output stays consistent with the runtime.

## License

MIT

### Third-party components

The repository code is MIT. The installers download the components below from their own sources at install time; the project does not redistribute them.

- **libmpv** (https://github.com/mpv-player/mpv), the engine of the integrated video player. Windows: the LGPL build by zhongfly (https://github.com/zhongfly/mpv-winbuild) is tried first; a pinned GPL build by shinchiro (https://sourceforge.net/projects/mpv-player-windows/files/libmpv/) is the fallback. `mpv-runtime\BUILD.txt` records the source, the licence flavour and the mpv commit, and the licence text sits next to the DLL. Linux: the distribution package (`libmpv2`, `libmpv1`, `mpv-libs` or `mpv`).
- **FFmpeg** inside libmpv (LGPL or GPL, following the libmpv build).
- **python-mpv** (`mpv` on PyPI), GPLv2+ or LGPLv2.1+.
- **7-Zip `7zr.exe`** 26.03 (LGPL), used by the Windows installer to extract libmpv and deleted afterwards.
- **Vulkan loader** (Khronos, MIT and Apache-2.0), downloaded on Windows only when `vulkan-1.dll` is missing.
- **edge-tts** (LGPLv3), used by the dubbing pipeline.
- **MarianMT models** (Helsinki-NLP), downloaded from the Hugging Face Hub at first use under their own licences (Apache-2.0 for the `opus-mt` models, CC-BY-4.0 for `opus-mt-tc-big`).
- **Voicebox** (MIT, https://github.com/jamiepine/voicebox), optional, installed separately by the user; its engines have their own licences (Chatterbox MIT with an audio watermark, TADA weights under the Llama 3.2 Community License).
- **ElevenLabs** (https://elevenlabs.io), optional online service used with the user's own account and API key, under its own terms.
- **Pixelify Sans** and **VT323** fonts (SIL Open Font License 1.1), used by the skins: the only third-party files shipped in the repository, in `assets/fonts` next to their licence texts.
