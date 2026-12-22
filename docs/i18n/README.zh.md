# 🎬 Video Translator AI

[中文](../../README.md) | [所有翻译](README.md)

**阅读此页面：** [Bahasa Indonesia](README.id.md) · [Čeština](README.cs.md) · [Dansk](README.da.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Magyar](README.hu.md) · [Nederlands](README.nl.md) · [Norsk](README.no.md) · [Polski](README.pl.md) · [Português](README.pt.md) · [Română](README.ro.md) · [Suomi](README.fi.md) · [Svenska](README.sv.md) · [Tiếng Việt](README.vi.md) · [Türkçe](README.tr.md) · [Ελληνικά](README.el.md) · [Русский](README.ru.md) · [Українська](README.uk.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

[![tests](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml/badge.svg)](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml)

由 AI 驱动的视频语音配音工具，可自动将视频转录、翻译和重新配音为 26 种语言，具有本地处理选项，默认情况下无需 API 密钥。 Whisper 语音识别本地运行； Edge-TTS、Google Translate 和 DeepL 需要互联网连接。可选功能（DeepL、说话人识别（分类））可能需要 API 密钥或访问令牌。

![Video Translator AI 主窗口：视频播放器和翻译面板](../../assets/screenshot.png)

> **v2.0** - 模块化包、本地 Ollama 翻译、质量配置文件编排、可安装的 Python 元数据以及选择与真实模型的集成测试。请参阅 [GitHub 版本](https://github.com/HeartB1t/VideoTranslatorAI/releases) 和提交历史记录以获取完整的更改列表。

> **v2.1.0** - 强化的 Windows 安装程序（Microsoft Visual C++ 运行时、清晰的安装日志、来自 GitHub 版本的自我更新）、更简洁的日志（每次下载一个递进的进度条）、无 GPU 设备上的软件视频解码，以及抬高的播放控制按钮。请参阅 [GitHub 版本](https://github.com/HeartB1t/VideoTranslatorAI/releases)。

## 它是如何运作的

1. **转录** - [faster-Whisper](https://github.com/SYSTRAN/faster-whisper) 转录音频（GPU 加速）
2. **语音/音乐分离** - [Demucs](https://github.com/facebookresearch/demucs) 将人声与背景音乐隔离
3. **翻译** - MarianMT（本地、离线）、Google Translate、DeepL Free 或 **Ollama LLM**（Qwen3，槽感知简明翻译）
4. **识别说话人（分类）** *（可选）* - [pyannote-audio](https://github.com/pyannote/pyannote-audio) 识别每个片段中谁在说话
5. **语音配音** - [Edge-TTS](https://github.com/rany2/edge-tts)（400 多个语音）或 [Coqui XTTS v2](https://github.com/coqui-ai/TTS)（语音克隆，针对对话中的每个发言者）
6. **混音** - 配音与原始背景音乐混合
7. **标准化** - 最终音频标准化为 -23 LUFS（EBU R128 广播标准）
8. **唇形同步** *（可选）* - [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) 将嘴部动作与配音音频同步

## 特点

- 🖥️ 主题 GUI (Tkinter) - 无需命令行； Graphite、Slate、Light 和 Neon 主题、强调色、文本大小和设置面板可通过拖动重新排序
- 🕹️ **皮肤** - 在设置中选择趣味外观：Dex 和 Handheld 让人想起掌上游戏机（像素字体、粗边框），CRT 和 CRT Amber 则是 80 年代的荧光屏显示器，视频上也有弯曲和扫描线效果
- 🔊 **先听再选** - 语音旁边的扬声器图标会用目标语言播放一句示例（Edge-TTS），或播放 ElevenLabs 语音的免费样本
- 🌍 **26 种目标语言**，每种语言有多种语音
- 🌐 **26 种语言的 UI** - 界面本身会适应您的语言
- 🎬 **YouTube 和 URL 支持** - 粘贴任何 YouTube 链接并直接翻译（由 yt-dlp 提供支持）
- ▶️ **集成视频播放器** (libmpv/mpv) - 颜色编码的传输控件、播放列表、A/B 原始音频与配音音频、字幕切换、快照、全屏、打开文件夹
- ⏱️ **实时翻译** - 观看本地文件或点播视频链接，带翻译字幕和延迟滑块；引擎 MarianMT / Google / DeepL / Ollama。配音使用 Edge-TTS，也可选用通过第二个 mpv 实例播放的 ElevenLabs 语音；重叠的句子会等待、加速或淡出。尚不支持仍在进行的直播。
- 🎵 通过 Demucs 进行语音/音乐分离（保留背景音乐）
- 🔇 **将原始音频静音**，可在实时翻译之前和期间使用，使视频的配乐静音，同时保持翻译后的声音清晰可见。将其关闭即可恢复原始音频；当实时会话结束时它会重置。
- 🧠 **MarianMT** - 完全本地、离线神经翻译（赫尔辛基-NLP，无请求率限制，无 API 密钥）
- 🤖 **Ollama LLM 翻译** *（v2.0 中的新增功能）* - 本地 LLM（Qwen3、Llama、Mistral）为自然配音生成插槽感知的简明翻译，首次使用时自动检测/安装/启动/拉取模型
- 🎙️ **语音克隆** - Coqui XTTS v2 以目标语言（~1.8 GB 模型）克隆以原始音频说话的人，具有每段自适应速度和幻觉多种子重试功能
- 👥 **识别说话的人（分类）** - pyannote-audio 3.1 识别多人说话； XTTS 单独克隆每个声音
- 💋 **唇形同步** - Wav2Lip GAN 将嘴部运动与配音音频同步（~416 MB 模型）
- 🔊 **音频标准化** - 自动 -23 LUFS 响度标准化 (EBU R128)
- ✏️ 字幕编辑器 - 在配音前检查并更正字幕
- 📦 批处理 - 一次翻译多个视频或 URL
- ⚡ 通过 CUDA 进行 GPU 加速（自动回退到 CPU）
- 📄 可选 `.srt` 字幕导出
- 🔁 **DeepL Free** 翻译引擎（可选 - 500k 字符/月，需要免费 API 密钥）
- 🔧 **自动安装** - 首次启动时会自动安装缺少的 Python 包和 ffmpeg
- 🧮 **适合本机的模型** - 检测 CPU、内存、GPU、显存和可用磁盘空间，按速度、均衡或质量推荐语音识别、翻译和语音模型，下载并校验 Whisper 模型，并用你自己的视频测试它们
- 🗣️ **ElevenLabs 语音** *（可选、在线、付费）* - 使用你自己的 API 密钥为直播配音提供自然的多语言语音；密钥或额度出问题时由 Edge-TTS 接替
- 🧬 **Voicebox 语音克隆** *（可选）* - 通过独立的本地 [Voicebox](https://github.com/jamiepine/voicebox) 服务器克隆说话人的声音；未运行时视频使用 Edge-TTS

## 支持的语言

阿拉伯语、中文、捷克语、丹麦语、荷兰语、英语、芬兰语、法语、德语、希腊语、印地语、匈牙利语、印度尼西亚语、意大利语、日语、韩语、挪威语、波兰语、葡萄牙语、罗马尼亚语、俄语、西班牙语、瑞典语、土耳其语、乌克兰语、越南语

## 语音目录

Edge-TTS 语音目录在 `video_translator_gui.py` 顶部附近的 `LANGUAGES` 中定义。该词典是目标语言名称、GUI 语音单选按钮以及省略 `--voice` 时的 CLI 后备语音的真实来源。

Claude/项目维护注释在 **Voice Catalog Source Of Truth** 下的 `CLAUDE.md` 中反映了此位置，因此未来的代码代理知道在哪里更新语音以及自述文件将用户指向哪里。

## 翻译引擎

| 发动机 | 设置 | 限制 | 品质 |
|--------|-------|--------|---------|
| **Google Translate** *（默认）* | 无 | 非官方抓取 - 可能会在大型视频上受到限制 | ★★★★ |
| **MarianMT** | 无 - 首次使用时每个语言对下载约 298 MB | 无 - 下载后完全离线 | ★★★★ |
| **DeepL Free** | 免费 API 密钥位于 [deepl.com](https://www.deepl.com/pro-api) | 50 万字符/月 | ★★★★★ |
| **Ollama LLM** *（推荐用于配音 - v2.0 中的新增功能）* | 首次使用时自动安装（~1 GB Ollama + 5 GB 型号） | 无 - 完全本地化 | ★★★★★ |

> **MarianMT** 使用 [Helsinki-NLP/opus-mt](https://huggingface.co/Helsinki-NLP) 模型，首次下载后在本地缓存。需要明确的源语言（不支持自动检测 - 手动选择源语言）。如果缺少，则首次选择时会自动安装所需的 Python 包（`sacremoses`、`sentencepiece`）。

> **Ollama LLM** *（v2.0 中的新增功能）* 是推荐的配音引擎，因为它可以生成了解目标时间段的翻译。当 MarianMT 进行字面翻译并生成意大利语/西班牙语/法语时，其生成的意大利语/西班牙语/法语比英语长约 25%（强制在 TTS 上进行可听音频压缩），因此法学硕士会被提示保持每个片段的简洁和自然，以便进行口头交付，从而实现与源的典型字符比为 0.85-0.95。默认型号为 `qwen3:8b`（磁盘 5.2 GB，~6 GB VRAM）； `qwen3:4b-instruct` (~3 GB) 是轻量级选项，`qwen3:14b` 是更高质量的选项。该管道自动检测 Ollama 二进制文件，在首次使用时通过官方安装程序自动安装它（在同意弹出窗口的情况下），启动守护进程并拉取所选模型 - 无需手动设置。如果缺少任何内容，自动切换到 Google Translate。

## 语音克隆 (XTTS v2)

启用后，该应用程序会从原始视频中提取说话者的语音，并将其用作克隆目标语言语音的参考。

- 支持的语言： AR、ZH、CS、DE、EN、ES、FR、HI、HU、IT、JA、KO、NL、PL、PT、RU、TR (17/26)
- 对于其余 9 种语言，Edge-TTS 会自动用作后备
- 模型 (~1.8 GB) 首次使用时自动下载到 `~/.local/share/tts/`
- **VAD 过滤参考** (v1.4)：通过 [silero-vad](https://github.com/snakers4/silero-vad) 从原始音频中选择 10-15 秒的连续语音，以获得更好的语音克隆质量
- **生成速度**可配置（`xtts_speed`，默认 `1.25`）：当翻译的文本长于源插槽时，较高的值可减少后处理音频压缩伪影。通过 `~/.config/videotranslatorai/config.json` 或 CLI `--xtts-speed` 进行调谐
- 在 CUDA 或 CPU 上运行

## 识别讲话者（二值化）（pyannote-audio）

启用后，该应用程序会识别每个部分中的发言者。与语音克隆相结合，每个发言者的声音都被单独克隆 - 非常适合采访、播客和多人视频。

- 需要免费的[HuggingFace令牌](https://huggingface.co/settings/tokens)（一次性注册）
- **通过操作系统密钥环安全存储令牌** (v1.4)：Windows Credential Manager、macOS Keychain、Linux Secret Service。从以前的纯文本 JSON 存储自动迁移
- 首次下载后，完全离线工作
- 型号：`pyannote/speaker-diarization-3.1`

## 口型同步 (Wav2Lip)

启用后，该应用程序会应用 Wav2Lip GAN 将受试者的嘴部运动与配音音频同步 - 该人似乎在说翻译后的语言。

- 模型 (~416 MB) 和存储库在首次使用时自动克隆到 `~/.local/share/wav2lip/`
- 在 CUDA（推荐）或 CPU 上运行
- 显着增加处理时间
- 最适用于具有清晰可见的单一脸部的视频

## 适合本机的模型

高级设置 > 模型 > **适合本机的模型** 会打开一个窗口，在不做任何更改的情况下读取硬件（CPU、内存、GPU 和可用显存、可用磁盘空间），并为每个阶段推荐一个模型：文件和直播的语音识别、翻译以及语音。

- 选择 **速度**、**均衡** 或 **质量**：每条推荐都会列出理由。
- 其他所有选项仍可选择，并针对本机给出评估：适合、勉强、过大、磁盘不足或在线服务。
- **下载** 获取缺少的 Whisper 模型，显示进度并可取消，并用 Hugging Face 的校验和验证每个文件；在点击之前不会下载任何内容。
- **基准测试** 在已加载的视频上测试所选模型（加载、首句、速度）；音频不会离开本机。
- **应用** 设置模型；**恢复之前的设置** 恢复先前的选择。NVIDIA GPU 通过 CUDA 使用；AMD（ROCm）和 Apple GPU 会显示出来，但在那里语音模型在 CPU 上运行。

## Voicebox（由本地服务器克隆语音）

[Voicebox](https://github.com/jamiepine/voicebox)（MIT）是一个独立的语音克隆程序。请自行安装并启动；本应用只调用它的本地 API，从不安装它。

- 高级设置 > 语音克隆 > **Voicebox**：设置地址（默认 `http://127.0.0.1:17493`）和引擎（默认 `chatterbox`），然后点击 **检查**。
- 每个视频都会从说话人的干净片段克隆一个临时声音（启用说话人分离时每位说话人一个），用完即删除。
- 只接受本机地址，因为 Voicebox 的 API 没有身份验证。
- 如果 Voicebox 没有响应或不支持目标语言，视频将使用 Edge-TTS 配音。

## 提取音频

从本地文件或网址提取音频，而不是翻译它。选择一种格式（MP3、M4A、Opus、OGG、FLAC 或 WAV），有损格式还可选择比特率。仅伴奏模式使用 Demucs 去除人声，只保留音乐。

从命令行：

```bash
python video_translator_gui.py video.mp4 --extract-audio --audio-format mp3 --audio-bitrate 320
python video_translator_gui.py video.mp4 --extract-audio --instrumental --audio-format flac
```

在图形界面中，提取音频控件位于输入卡片内：选择格式和比特率，启用仅伴奏选项以只保留音乐，然后按提取。

## 要求

- Python 3.10+（Windows 安装程序自动提供 3.11.9）
- Windows 10 / 11 (x64)、Linux 或 macOS
- **强烈推荐 NVIDIA GPU** - 请参阅下面的 GPU 表
- 完整安装需要 20 GB 可用磁盘空间（PyTorch CUDA、Whisper large-v3、XTTS、Wav2Lip）

> **如果缺少，ffmpeg 和所有 Python 软件包都会在首次启动时自动安装**。无需手动设置。

**可选系统依赖项** - `rubberband-cli`（Linux：`sudo apt install rubberband-cli`，macOS：`brew install rubberband`）。安装后，它用于在配置文件控制的质量带（默认 1.15-1.50，硬内容最高 1.65）中进行音高保留时间拉伸，消除克隆 XTTS 声音上残留的“花栗鼠”效果。如果没有它，管道将保持不变（自动回退到 ffmpeg `atempo`）。质量配置文件现在更喜欢额外的短翻译重试，而不是极端的音频加速。

### GPU支持

该管道使用五个 GPU 加速组件（faster-whisper、Demucs、XTTS、Wav2Lip、pyannote）。不同供应商的 GPU 覆盖率并不统一：

| GPU | Windows | Linux | 注释 |
|-----|---------|-------|-------|
| **NVIDIA**（RTX 20xx 或更高版本，CUDA 12.4 驱动程序） | ✅ 全加速 | ✅ 全加速 | **推荐。** 所有 5 个组件都在 GPU 上运行。 |
| **AMD**（Radeon） | ⚠️不完整（DirectML不支持XTTS和faster-whisper） | ⚠️部分（ROCm适用于Demucs/XTTS/pyannote，但faster-whisper仅支持CUDA） | 可以工作，但 Whisper 转录仍保留在 CPU 上并占据总时间。 |
| **Intel Arc** | ⚠️ 不成熟的 PyTorch XPU 支持 | ⚠️一样 | 未测试。 |
| **无（仅限 CPU）** | ✅ 有效 | ✅ 有效 | 预计比实时速度慢 **10-20 倍**。仅用 Whisper large-v3 转录一个 5 分钟的剪辑可能就需要 50 多分钟。 |

**推荐的 NVIDIA 显存：**

| VRAM | 常见显卡 | 经验 |
|------|---------------|-----------|
| 6GB | GTX 1660、RTX 2060 | 可以使用，不能同时运行 XTTS + Wav2Lip |
| 8GB | RTX 3060 钛、4060 | 管道齐全，无余量 |
| **12GB+** | **RTX 3060 12GB、4070、4080** | **推荐-舒适** |
| 24GB | RTX 3090、4090 | 大批量备用产能 |

## 安装

### Windows

按部就班，无需命令行。已在全新的 Windows 11 电脑上测试。

1. **下载**项目：绿色的**代码**按钮 → **下载 ZIP**，或从 [GitHub 版本](https://github.com/HeartB1t/VideoTranslatorAI/releases) 下载最新的 zip 包。将其解压到任意文件夹，例如桌面。
2. **安装**：右键单击 `setup_windows.bat` → **以管理员身份运行** → 按 `1`（安装）。如果 SmartScreen 显示“Windows 已保护你的电脑”，点击**更多信息** → **仍要运行**：该脚本是纯文本，你可以用记事本打开它。
3. **等待**：在网速较快的全新电脑上，大约需要 15 分钟和 8 GB 磁盘空间。安装程序按以下顺序下载并设置：
   - Python 3.11（系统范围）以及缺失时的 Microsoft Visual C++ 运行时
   - Python 包：PyTorch（有 NVIDIA GPU 时为 CUDA 12.4 版，否则为 CPU 版）、faster-whisper、Demucs、coqui-tts、pyannote 以及 Wav2Lip 相关组件
   - Git for Windows（用于 Wav2Lip）、ffmpeg 以及集成视频播放器（`mpv-runtime` 中的 libmpv；可选，没有它其他一切照常运作）
   - 为电脑上每个 Windows 帐户创建的**桌面快捷方式**，以及包含应用程序和**更新 Video Translator AI**的**开始菜单**文件夹
4. 从桌面快捷方式或开始菜单**启动**它。没有 NVIDIA GPU 时应用会用 CPU 运行，只是速度较慢：请选择较小的 Whisper 模型。

> 所有内容都在 `%ProgramFiles%\VideoTranslatorAI` 下按系统范围安装，因此机器上的每个 Windows 用户都能找到现成的快捷方式。每次运行 `setup_windows.bat` 都会将日志写入 `%USERPROFILE%\VideoTranslatorAI-setup.log`：报告问题时请附上它。如果安装程序以**安装未完成**结束，请再次运行并选择 `[2] Repair / Update`。不需要 VS C++ 构建工具：维护的 `coqui-tts` 分支提供预编译的轮包。

### Linux / macOS

```bash
# 需要 Python 3.11 到 3.13（PyTorch 尚无 3.14 的软件包）：在 python3 为 3.14 的发行版上，请在下面的命令中使用 python3.13
# 克隆存储库
git clone https://github.com/HeartB1t/VideoTranslatorAI.git
cd VideoTranslatorAI

# 可选：预先安装经过测试的 NVIDIA CUDA 12.4 PyTorch 堆栈
pip install --break-system-packages --index-url https://download.pytorch.org/whl/cu124 -r requirements/gpu-cu124.txt

# 可选：预安装所有Python运行时包而不是让GUI
# 首次运行时安装缺少的软件包
pip install --break-system-packages -r requirements.txt

# 可选：集成视频播放器（发行版中的 libmpv，PyPI 中的 python-mpv）
sudo apt install libmpv2        # Fedora：mpv-libs，Arch：mpv，openSUSE：libmpv2
pip install --break-system-packages -r requirements/player.txt

# 可选：将项目安装为可编辑的 Python 包
pip install --break-system-packages --no-deps -e .

# 从源代码启动
python video_translator_gui.py

# 或者，在可编辑/包安装后
videotranslatorai
videotranslatorai --preflight
```

> 从源代码启动前，必须已安装 Python、Tkinter 和 pip。依赖项的自动安装在图形界面中执行；命令行界面会报告缺少的依赖项。

> 首次启动时，GUI 会检测到任何缺失的软件包（faster-whisper、Demucs、Edge-TTS 等）并自动安装它们，将输出流式传输到日志窗口。 ffmpeg 也会通过 `apt-get` / `dnf` / `pacman` (Linux) 自动安装或从 GitHub (Windows) 下载。如果用 PyTorch 不支持的 Python 启动，应用会自动改用电脑上找到的受支持 Python 重新启动。

> 标题显示 **玩家** 徽章。当 libmpv 或 python-mpv 丢失时，左窗格会显示缺少的内容并提供 **安装播放器**：在 Linux 上，它通过 pkexec （然后是 `sudo -n`）使用包管理器，并在两者都不起作用时显示手动命令；在 Windows 上，它会在为当前用户下载 libmpv 之前询问（大约 32 MB）。

### 需求概况

请将 `requirements/` 文件夹与 `requirements.txt` 和 `setup_windows.bat` 放在一起。安装和修复都需要这些依赖配置。根目录中的 `requirements.txt` 包含所有运行时配置；`requirements/dev.txt` 仅用于开发和测试。

| 文件 | 目的 |
|------|---------|
| `requirements.txt` | 完整的、向后兼容的运行时安装。 |
| `requirements/core.txt` | GUI/CLI 使用的默认管道包。 |
| `requirements/optional.txt` | XTTS、MarianMT 标记器、二值化、VAD、密钥环。 |
| `requirements/wav2lip.txt` | Wav2Lip 运行时和人脸检测堆栈（`new-basicsr`、`facexlib`、`dlib`）。 |
| `requirements/gpu-cu124.txt` | PyTorch 堆栈使用 NVIDIA CUDA 12.4 轮进行测试。 |
| `requirements/player.txt` | 集成视频播放器：python-mpv（需要系统或 Windows 安装程序中的 libmpv）。 |
| `requirements/dev.txt` | CI/单元测试使用的轻量级依赖项。 |

## 更新

### Windows

开始菜单 → **Video Translator AI** → **更新 Video Translator AI**（会请求管理员权限），或以管理员身份运行 `setup_windows.bat` 并选择 `[2] Repair / Update`。安装程序会检查 [GitHub 版本](https://github.com/HeartB1t/VideoTranslatorAI/releases)：如果有更新的版本，就会下载该版本、校验其 SHA256 校验和并安装；否则会修复当前文件。你的设置、保存的密钥、已下载的模型和已翻译的视频都会被保留。没有网络连接时会跳过更新，直接继续修复。

### Linux / macOS

```bash
cd VideoTranslatorAI
git pull
pip install --break-system-packages -r requirements.txt
```

## 卸载

### Windows

运行 `setup_windows.bat`（右键单击 → **以管理员身份运行**）并从菜单中选择 `[3] Uninstall`。提供三种卸载子模式：

| 模式 | 需要管理员 | 适用范围 |
|------|----------------|-------|
| **[1] 完全卸载 - 一键** | ✅ | 删除应用程序文件夹、桌面快捷方式和开始菜单项、计算机路径中的 ffmpeg、每个用户的 HF 模型缓存 (Whisper/XTTS) 和配置 (`HF token`) 以及安装程序安装的所有 Python AI 包。最后，它还询问（选择加入）是否通过注册表静默卸载字符串静默卸载 **Python 3.11** 和 **Git for Windows**。卸载 Python 3.11 时，还会删除 pip 为其安装在当前用户文件夹（`%APPDATA%\Python\Python311`）中的软件包，除非仍安装有其他 Python 3.11。 |
| **[2] 仅限当前用户** | ❌ | 仅删除正在运行的用户的 VTAI 配置、HF/XTTS 缓存和旧版每用户安装。 **保持系统范围内的安装完好无损**，以便 PC 上的其他 Windows 帐户可以继续使用该应用程序。 |
| **[3] 自定义 - 粒度** | ✅ 对于系统项目，❌ 对于用户项目 | 每个类别的是/否提示：应用程序文件夹、快捷方式、计算机路径、每用户旧版安装、每用户配置/缓存，然后分组 Python 包（TTS、PyTorch 堆栈、Whisper+ctranslate2、Demucs、Wav2Lip deps、pyannote、管道实用程序），最后是可选的 Python 3.11 和 Git。 |

每种模式还会删除程序为用户保存的内容：配置和每日日志（`%APPDATA%\VideoTranslatorAI`）、包含播放器、JavaScript 和 Wav2Lip 运行时的程序数据（`%LOCALAPPDATA%\VideoTranslatorAI`）、实时功能的临时文件（`%TEMP%\VideoTranslatorAI`）、MarianMT 模型，以及 Windows 凭据管理器中保存的密钥（HF 令牌、ElevenLabs）。密钥按 Windows 账户保存：每个账户用 `[2]` 删除自己的密钥。

**永远不会自动删除：** Visual Studio C++ 构建工具（如果在较旧的运行中存在）以及其他程序也会共用的 Microsoft Visual C++ 运行时。如果需要，请使用 Windows 设置中的”应用程序和功能”手动删除它们。安装日志 `%USERPROFILE%\VideoTranslatorAI-setup.log` 会被特意保留。

### Linux / macOS

没有专用的卸载程序 - 手动删除：

```bash
# 由 GUI 的自动安装程序安装的 Python 包
pip uninstall -y faster-whisper demucs soundfile edge-tts deep-translator pydub \
    yt-dlp pyloudnorm sentencepiece sacremoses pyannote.audio torchcodec \
    coqui-tts transformers torch torchaudio torchvision new-basicsr basicsr facexlib dlib ctranslate2 mpv

# 用户数据和模型缓存
rm -rf ~/.cache/huggingface/hub/models--*whisper*
rm -rf ~/.cache/huggingface/hub/models--*XTTS* ~/.cache/huggingface/hub/models--*coqui*
rm -rf ~/.cache/huggingface/hub/models--*pyannote*
rm -rf ~/.local/share/tts ~/.local/share/wav2lip ~/.cache/wav2lip
rm -rf ~/.config/videotranslatorai          # 配置（主题、面板顺序、设置）
rm -rf ~/.local/share/fonts/VideoTranslatorAI   # 皮肤使用的字体
rm -rf ~/.cache/huggingface/hub/models--Helsinki-NLP--opus-mt*   # MarianMT 翻译模型
rm -rf ~/.local/share/VideoTranslatorAI                          # 程序数据（yt-dlp 的 JavaScript 运行时）
rm -rf "${TMPDIR:-/tmp}/VideoTranslatorAI"                       # 实时功能的临时文件
# 保存的密钥（HF 令牌、ElevenLabs）
python3 -c "import keyring; [keyring.delete_password('VideoTranslatorAI', u) for u in ('hf_token', 'elevenlabs_api_key') if keyring.get_password('VideoTranslatorAI', u)]"
rm -f  ~/.videotranslatorai_config.json     # 版本 <= 1.9 的旧配置（如果存在）
```

## 用途

### 诊断

```bash
python video_translator_gui.py --preflight
python video_translator_gui.py --preflight --preflight-lipsync
python video_translator_gui.py --preflight --preflight-player
python -m videotranslator --preflight
```

运行本地环境诊断，无需开始翻译或安装任何内容。 `--preflight-lipsync` 根据需要处理 Wav2Lip 脸部包，这在启用 **Lip Sync** 之前很有用。 GUI 通过日志面板的 **Diagnostics** 按钮公开相同的基本检查。 `--preflight-player` 根据需要处理集成视频播放器（python-mpv 和可加载的 libmpv）。 `python -m videotranslator.libmpv_runtime check` 单独探测 libmpv（出口 0 就绪，2 不可用）。

**日志文件：** 日志面板显示的所有内容（每次点击和选择、结果、处理步骤、带详细信息的错误）也会保存到配置旁的 `logs/videotranslator.log`：Linux 上为 `~/.config/videotranslatorai/logs/`，Windows 上为 `%APPDATA%\VideoTranslatorAI\logs\`。每天一个文件，保留最近 7 天；**诊断** 按钮会显示路径。报告问题时请附上它。API 密钥和在字段中输入的文本永远不会被写入。 每一行显示时间、级别（信息、警告、错误，使用界面语言，警告和错误在面板中着色）和区域，例如 [ui] 表示点击，[job] 表示翻译，[live] 表示实时；每次启动都会写入包含版本、系统、GPU 和设置的开头信息。

### GUI

```bash
python video_translator_gui.py
```

**布局：**批量翻译设置位于右侧的栏中，作为设置面板的堆栈：**输入**、**翻译**、**工作流程配置文件**、**开始**以及可折叠的高级部分（模型、翻译引擎、音频、语音克隆、口型同步、二值化、选项、热词）。左侧的大区域是**集成视频播放器**（传输、播放列表、A/B 原声与配音、字幕、快照、全屏），其下方是**实时翻译**栏。通过卡片标题或 **等** 手柄拖动卡片，可将其在列中上下移动；订单被保存（`ui_panel_order`）并在下次启动时恢复。底部的日志面板可以通过**隐藏日志**隐藏。启动时，窗口以当前监视器（指针下方的监视器）为中心打开并最大化，因此它在多监视器设置上表现良好。

**视频视频播放器控件：** 图标在每个主题中使用一致的功能颜色，与所选的强调色无关：

| 控制 | 颜色 |
|---------|--------|
| 播放视频 | 绿色 |
| 暂停（播放时替换播放） | 琥珀色 |
| 停止播放 | 珊瑚红 |
| 上一张/后 10 秒/前进 10 秒/下一张 | 蓝色 |
| 快照 | 紫罗兰色 |
| 打开文件夹 | 黄金 |

悬停会添加微妙的有色背景。不可用的控件是中立的；停止后播放列表导航仍然可用。工具提示和键盘焦点指示器仍然可用，因此颜色并不是识别操作的唯一方法。

**来自本地文件：**
1. 单击“**添加**”以选择一个或多个视频文件
2. 选择源语言和目标语言
3. 打开 **Model** 部分并选择 Whisper 模型（`small` 是速度/精度的良好平衡）
4. 选择声音并根据需要调整 TTS 速度
5. *（可选）* 在 **翻译引擎** 中选择 **Google**（默认）、**MarianMT**（本地/离线）、**DeepL Free** 或 **Ollama LLM**（本地，建议用于配音）
6. *（可选）* 启用 **语音克隆** (XTTS v2) 和/或 **说话人识别（二值化）**
7. *（可选）* 启用 **唇形同步** (Wav2Lip)
8. 单击**开始翻译**

**来自 YouTube（或任何受支持的网站）：**
1. 在 **URL** 字段中粘贴一个或多个 URL（每行一个）
2. 照常配置语言、模型和语音
3. 点击 **⬇ 下载并翻译**

> yt-dlp 支持 YouTube、Vimeo、Twitter/X、TikTok 和 [1000 多个其他网站](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)。

> ⚠️ **合理使用声明：** 通过 yt-dlp 下载视频被 YouTube 等平台视为自动访问，可能违反其服务条款。大量或重复使用同一 IP 地址可能会导致临时阻止（HTTP 429/需要登录错误）。如果遇到下载失败，请使用 VPN 或轮换 IP。该工具仅供个人非商业用途。重新分发翻译内容可能会侵犯版权 - 请始终尊重原始作者的权利。即使使用 VPN 并登录浏览器仍然持续出现的 403，通常就是 PO token 问题：请参阅下方故障排除表格下面的说明。

### 实时翻译（字幕和实验配音）

观看本地文件或已解析的点播视频链接，其中包含翻译的字幕和可选的口语翻译。使用播放器下方的栏：

**来自链接：**

1. 将链接粘贴到 **URL** 字段中
2. 设置源语言和目标语言，选择语音并调整**延迟**滑块
3. 选择**配音**和/或**字幕**
4. 要仅听到翻译后的语音，请在开始之前选择**将原始音频静音**（意大利语：**Silenzia originale**，位于字幕复选框旁边）
5. 单击**实时翻译** - 链接已解析并开始翻译

**从加载的文件：** 在播放器中加载视频（输入 -> 添加，然后选择它），将 URL 字段留空，选择相同的实时设置，然后单击 **实时翻译**。当字段不为空时，URL 优先。

- **引擎：** MarianMT（离线，默认）、Google、DeepL 或 Ollama。语音识别 (Whisper) 在本地运行。离线模型需要初始下载。
- **延迟：** 在延迟模式下播放文件时，暂停后画面恢复前会先缓冲多少秒翻译（有语音至少 8 秒，仅字幕 4 秒）。如果画面反复停下，缓冲会每次增加 4 秒，最多 30 秒，并在栏中提示。
- **语音配音：** 通过第二个 mpv 实例进行实验性 Edge-TTS 语音播放。它需要互联网访问，并且与批量语音克隆分开。
- **ElevenLabs 语音：** 可选，位于 高级设置 > 语音克隆 > **ElevenLabs 直播语音**。输入 API 密钥并验证，选择支持目标语言的模型和一种语音。翻译后的文本会发送到 ElevenLabs（按字符计费）；密钥保存在系统钥匙串中。密钥或额度出问题时由 Edge-TTS 继续。 也可以从实时栏的 **ElevenLabs…** 按钮打开，该行会显示配音将使用哪种语音。
  - ElevenLabs 免费套餐（2026 年 9 月 27 日核实）：通过 API 只能使用默认语音（Roger、Sarah、George、River……），每月 10,000 个字符，同时最多 4 个请求。窗口会标出需要付费套餐的语音。
  - ElevenLabs 语音库中的语音、克隆语音以及更多字符需要付费的 ElevenLabs 订阅，按其自身价格和条款向 ElevenLabs 购买（[ElevenLabs pricing](https://elevenlabs.io/pricing)）。VideoTranslatorAI 仍然免费，与 ElevenLabs 没有关联，也不依赖它：Edge-TTS 是免费的默认语音。
  - 适合实时的模型，首段音频约在：Flash v2.5 0.2 秒，Turbo v2.5 0.2 秒，v3 Conversational 0.4 秒。Multilingual v2（0.9 秒）和 v3（1-2 秒）音色更丰富，但会落后于视频；Turbo v2 和 Flash v2 只说英语。
  - 当 ElevenLabs 拒绝某句配音（密钥、套餐、语音或模型不存在、语言、字符用完、请求过多）时，实时栏会说明原因，日志会保留 ElevenLabs 的原始消息。
- **将原始音频静音：**在开始之前和翻译过程中均可用。它使整个原始配乐（包括音乐和效果）静音，但使翻译后的声音清晰可见。它不会隔离原始音频中说话的人。将其关闭以恢复配乐；当实时会话结束时它会重置。播放器的扬声器按钮是一般的静音，不是这个独立控制。
- **暂停和搜索：**视频播放器控件连接到实时会话；端到端音频同步仍然需要特定于平台的验收测试。
- **当前限制：** 音频时序校准和 Windows 验收仍未完成。尚不支持仍在进行的直播；直播模式的名称并不表示可以边播边接收正在进行的直播。

对于保存的配音视频，请使用 **下载和翻译** / **开始翻译** 而不是实时预览。

### 翻译引擎块和 VPN

可能会发生两个不同的块，并进行不同的修复：

| 块 | 症状 | 修复 |
|-------|---------|-----|
| **下载** (yt-dlp) | “登录以确认您不是机器人”，HTTP 429 / 403 | **VPN** / 轮换 IP，或在浏览器中登录 YouTube（自动读取 cookie）；或在 config.json 中将 `yt_dlp_cookies_file` 设为从浏览器导出的 cookies.txt |
| **翻译**（Google 免费端点） | “Google Translate 无法翻译...请求速率受限/被阻止” | 使用 **MarianMT**（离线）或 **Ollama**（本地）- 无请求速率限制。 VPN 也有帮助。现在，当 Google 被阻止时，批处理流程**自动回退到 MarianMT**。 |

**PO token（VPN 和浏览器登录都无法解决的 403）。** YouTube 正在分批对视频数据强制要求 GVS Proof-of-Origin（PO）token：页面能正常解析，但随后无论使用哪个客户端，所有流都返回 HTTP 403。解决办法是为 yt-dlp 安装一个 PO token 提供程序 `bgutil-ytdlp-pot-provider`：一个监听 `127.0.0.1:4416` 的 Docker 容器，加上安装在应用所用 Python 环境中的 pip 插件。两者都运行后，`yt-dlp -v` 会显示 `PO Token Providers: bgutil`，403 随之消失（已实际验证）。两点坦诚的说明。第一，它绕过的是 token 封锁，而不是与 IP 绑定的机器人检测：在已被标记的 IP 上，可能仍需要上一行中描述的浏览器 cookie。第二，该提供程序是 GPL-3.0 软件，由你在运行时自行安装（与 JS 运行时相同）；它不随本应用一起打包。设置细节、镜像和插件版本：请参阅 [yt-dlp PO Token Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide) 以及提供程序自己的 README。

```bash
docker run -d --name bgutil-provider --restart unless-stopped -p 127.0.0.1:4416:4416 brainicism/bgutil-ytdlp-pot-provider
pip install bgutil-ytdlp-pot-provider
```

### 主题和外观

单击标题中的齿轮图标打开**设置**：

- **主题**：自动（遵循操作系统暗/亮模式）、Graphite（默认）、Slate、Light、Neon。
- **皮肤**：Dex 和 Handheld（掌上游戏机、像素字体、粗边框），CRT 和 CRT Amber（80 年代荧光屏显示器；视频也会通过 mpv 着色器获得弯曲和扫描线效果）。默认仍为 Graphite。
- **强调色**：每个主题默认，或蓝色、青色、紫色、绿色、琥珀色、玫瑰色。
- **文字大小**：小、正常、大、超大。
- **界面语言**：26 种语言。

更改会立即应用，无需重新启动，并保存在配置文件中（`ui_theme`、`ui_accent`、`ui_scale`、`ui_lang`）。 **恢复默认设置**恢复 Graphite 主题、默认重音、正常文本大小和设置面板的默认顺序。

### 命令行

```bash
python video_translator_gui.py video.mp4 --lang-target en
python -m videotranslator video.mp4 --lang-target en
videotranslatorai video.mp4 --lang-target en
```

**所有选项：**

| CLI 选项 | 描述 | 默认 |
|------|-------------|---------|
| `--output` / `-o` | 输出文件路径 | auto |
| `--output-dir` | 翻译文件的文件夹( 一个地方, Windows 和 Linux) | `<videos>/VideoTranslatorAI` |
| `--preflight` | 运行本地诊断并退出而不翻译 | - |
| `--preflight-lipsync` | 与`--preflight`,需要 Wav2Lip 软件包(lib、facexlib、fasysr) | - |
| `--preflight-player` | 与`--preflight`,需要整合播放器(python-mpv + libmpv) | - |
| `--model` | 耳语模式(`tiny`至`large-v3-turbo`) | `small` |
| `--lang-source` | 源语言( 源语言 )`auto`自动检测) | `auto` |
| `--lang-target` | 目标语言代码(例如:`it`,`fr`,`de`) | `it` |
| `--voice` | 边缘- TTS 语音名称 | auto |
| `--tts-rate` | TTS 速度调整(例如:`+10%`,`-20%`) | `+0%` |
| `--subs-only` | 生成生成`.srt`只有,跳跳 dubbing | - |
| `--no-subs` | 跳过`.srt`代 代 代 | - |
| `--no-demucs` | 跳过语音/音乐分离 | - |
| `--no-original-audio` | 不将源音频添加为备用音轨 | - |
| `--translation-engine` | `google`,`deepl`,`marian`,或`llm_ollama` | `google` |
| `--deepl-key` | DeepL 自由 API 密钥 | - |
| `--ollama-model` | Ollama 模型标记 | `qwen3:8b` |
| `--ollama-url` | Ollama 守护进程 URL | `http://localhost:11434` |
| `--ollama-no-slot-aware` | 禁用对空洞感应提示( 较快、 较节制) | - |
| `--ollama-thinking` | 启用 Quen3 思维模式( 更慢、 更少idom/ 语法错误) | off |
| `--no-document-context` | 禁用输入 Ollama 提示器的文件级别环境 | - |
| `--no-cove` | 禁用核查链第二通过( 亚马) | - |
| `--diarize` | 启用扬声器diariziz化( 亮注) | - |
| `--hf-token` | 用于 Diarization 的 Hugging 纸面标记( 返回到配置文件) | - |
| `--lipsync` | 调试后应用 Wav2Lip 嘴唇同步( 第一次下载 ~ 416 MB) | - |
| `--xtts` | 使用 Coqui XTTS v2 语音克隆 (~ 1.8 GB 首跑) | - |
| `--xtts-speed` | XTTS 本地速度因数(0.5-2.0);如果省略,每对语文自动调换 | auto |
| `--voicebox` | 通过运行中的语音箱服务器克隆声音 | - |
| `--voicebox-url` | 语音箱地址 | `http://127.0.0.1:17493` |
| `--voicebox-engine` | 语音箱发动机(`chatterbox`,`qwen`,......) | `chatterbox` |
| `--hotwords` | 以逗号分隔的偏偏 Whiseper 解码的热词 | - |
| `--hotwords-file` | JSON 带有热字的 JSON 文件( 缩放列表或每个语言的文字) | - |
| `--no-slot-expansion` | 为紧紧区段借用时间 | - |
| `--no-sentence-repair` | 智能智能句外修理 | - |
| `--no-whisper-sanity` | 禁用后私语后理智检查 | - |
| `--no-overlap-fade` | 禁用重重叠 淡出, 返回到 TTS 反射的硬调 | - |
| `--difficulty-override` | 强制执行难度配置( F)`easy`,`medium`,`hard`) | auto |
| `--no-difficulty-profile` | 禁用难度描述导管( 使用 MEDIUM) | - |
| `--batch` | 处理多个文件 | - |
| `--extract-audio` | 提取音频音轨而不是翻译 | - |
| `--audio-format` | 输出格式`--extract-audio`( ( ) (`mp3`/ 调 调 调`m4a`/ 调 调 调`opus`/ 调 调 调`ogg`/ 调 调 调`flac`/ 调 调 调`wav`) | `mp3` |
| `--audio-bitrate` | 损失的位速率( kbps)`--audio-format`(例如320) | auto |
| `--instrumental` | 与`--extract-audio`,只保留工具 (Demucs) | - |

### 与真实模型的集成测试

默认测试套件避免了真实模型下载和长时间的 GPU 工作。要对已安装的本地堆栈运行选择加入经验检查：

```bash
VTAI_RUN_HEAVY_SMOKE=1 python -m unittest discover -s tests -p "test_heavy_smoke.py" -v
```

这些检查验证真实的 Wav2Lip 导入、Torch CUDA 可用性、Ollama 守护程序可用性以及合成语音上的 faster-Whisper。当本地驱动程序/守护程序/模型状态未准备好时，它们会故意失败或跳过。

**示例：**

```bash
# 使用本地 MarianMT 将意大利语视频翻译成英语
# （首次使用时下载约 298 MB 模型，然后完全离线）
python video_translator_gui.py video.mp4 --lang-source it --lang-target en --translation-engine marian

# 通过语音克隆+说话人识别进行翻译（分类）
python video_translator_gui.py interview.mp4 --lang-target en --diarize --hf-token hf_xxx

# 口型同步翻译
python video_translator_gui.py video.mp4 --lang-target en --lipsync

# 仅字幕（无配音）
python video_translator_gui.py video.mp4 --lang-target fr --subs-only
```

## Whisper型号

| 型号 | 尺寸 | 速度 | 准确度 |
|-------|------|-------|----------|
| tiny | 75MB | ⚡⚡⚡⚡ | ★☆☆☆ |
| base | 145MB | ⚡⚡⚡ | ★★☆☆ |
| small | 465MB | ⚡⚡ | ★★★☆ |
| medium | 1.5GB | ⚡ | ★★★★ |
| large-v2/v3 | 3GB | 🐢 | ★★★★★ |
| large-v3-turbo | 1.6GB | ⚡⚡ | ★★★★½ |

> `large-v3-turbo` 是 `large-v3` 的精炼版本（4 个解码器层与 32 个解码器层） - 接近大质量，速度大致为 `medium` 层。当转录速度很重要时，建议在现代 GPU 上使用默认设置；多语言材料的质量下降很小。

> 首次使用时会自动下载模型。

> 不确定哪个模型适合你的电脑？在模型设置中打开 **适合本机的模型**：它会根据硬件推荐一个模型并可以测试它。

## 独立模块 CLI

模块化包公开了四个面向用户的工具，可以直接调用这些工具，而无需启动完整的管道：

```bash
# 飞行前播放一段视频以了解人脸是否存在（如果不存在，Wav2Lip 将跳过）。
python3 -m videotranslator.face_detector path/to/video.mp4
# 出口 0 = 有脸，出口 1 = 无脸

# 分析 build_dubbed_track 生成的 *_metrics.csv。
# 报告 pre_stretch_ratio 的 P50/P75/P90/P95，可听频带细分，
# 拉伸引擎的使用情况，以及前 N 个最差的异常值及其目标文本。
python3 -m videotranslator.metrics_csv path/to/video_metrics.csv

# 清理 TTS 文本（重写冒号、分号、省略号、破折号）。
echo "alle 10:30 ho detto: andiamo!" | python3 -m videotranslator.tts_text_sanitizer

# 在运行 TTS 之前从 .srt 或 .json 片段文件估计配音难度。
python3 -m videotranslator.difficulty_detector path/to/video_it.srt --target-lang it --expansion 1.25
```

每个工具都有 `-h`/`--help` 的完整选项。它们是独立的，并重用语音配音管道所依赖的相同模块，因此它们的输出与运行时保持一致。

## 许可证

MIT

### 第三方组件

存储库代码是 MIT。安装程序在安装时从自己的来源下载以下组件；该项目不会重新分配它们。

- **libmpv** (https://github.com/mpv-player/mpv)，集成视频播放器的引擎。 Windows：首先尝试中飞（https://github.com/zhongfly/mpv-winbuild）构建的LGPL； shinchiro (https://sourceforge.net/projects/mpv-player-windows/files/libmpv/) 构建的固定 GPL 是后备方案。 `mpv-runtime\BUILD.txt` 记录源、许可证风格和 mpv 提交，许可证文本位于 DLL 旁边。 Linux：发行包（`libmpv2`、`libmpv1`、`mpv-libs` 或 `mpv`）。
- **FFmpeg** 位于 libmpv 内（LGPL 或 GPL，遵循 libmpv 构建）。
- **python-mpv**（PyPI 上的 `mpv`）、GPLv2+ 或 LGPLv2.1+。
- **7-Zip `7zr.exe`** 26.03 (LGPL)，Windows 安装程序用于提取 libmpv，然后删除。
- **Vulkan 加载程序**（Khronos、MIT 和 Apache-2.0），仅当 `vulkan-1.dll` 缺失时才在 Windows 上下载。
- **edge-tts** (LGPLv3)，由语音配音管道使用。
- **MarianMT 模型**（赫尔辛基-NLP），首次使用时根据自己的许可证从 Hugging Face Hub 下载（Apache-2.0 用于 `opus-mt` 模型，CC-BY-4.0 用于 `opus-mt-tc-big`）。
- **Voicebox**（MIT，https://github.com/jamiepine/voicebox），可选，由用户单独安装；其引擎有各自的许可证（带音频水印的 Chatterbox MIT，采用 Llama 3.2 Community License 的 TADA 权重）。
- **ElevenLabs**（https://elevenlabs.io），可选的在线服务，使用用户自己的账户和 API 密钥，遵循其自身条款。
- **Pixelify Sans** 和 **VT323** 字体（SIL Open Font License 1.1），供皮肤使用：这是仓库中唯一随附的第三方文件，位于 `assets/fonts`，旁边附有许可证文本。
