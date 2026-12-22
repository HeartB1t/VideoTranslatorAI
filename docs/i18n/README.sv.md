# 🎬 Video Translator AI

[engelska](../../README.md) | [Alla översättningar](README.md)

**Läs denna sida i:** [Bahasa Indonesia](README.id.md) · [Čeština](README.cs.md) · [Dansk](README.da.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Magyar](README.hu.md) · [Nederlands](README.nl.md) · [Norsk](README.no.md) · [Polski](README.pl.md) · [Português](README.pt.md) · [Română](README.ro.md) · [Suomi](README.fi.md) · [Svenska](README.sv.md) · [Tiếng Việt](README.vi.md) · [Türkçe](README.tr.md) · [Ελληνικά](README.el.md) · [Русский](README.ru.md) · [Українська](README.uk.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

[![tests](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml/badge.svg)](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml)

AI-drivet videoröstdubbningsverktyg som automatiskt transkriberar, översätter och dubbar om videor till 26 språk, med lokala bearbetningsalternativ och inga API-nycklar krävs som standard. Whisper taligenkänning körs lokalt; Edge-TTS, Google Translate och DeepL kräver en internetanslutning. Valfria funktioner (DeepL, identifiering av personer som talar (diarisering)) kan kräva en API-nyckel eller åtkomsttoken.

![Huvudfönstret i Video Translator AI: videospelare och översättningspaneler](../../assets/screenshot.png)

> **v2.0** - modulpaket, lokal Ollama-översättning, kvalitetsprofilorkestrering, installerbar Python-metadata och opt-in-integreringstester med riktiga modeller. Se [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases) och commit-historiken för en fullständig lista över ändringar.

> **v2.1.0** - Windows-installationsprogrammet förstärkt (Microsoft Visual C++-runtime, en tydlig installationslogg, självuppdatering från GitHub Releases), renare loggar (ett framåtskridande förloppsfält per nedladdning), mjukvarubaserad videoavkodning på datorer utan grafikkort, och upphöjda transportknappar. Se [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases).

## Hur det fungerar

1. **Transkription** - [faster-Whisper](https://github.com/SYSTRAN/faster-whisper) transkriberar ljudet (GPU-accelererad)
2. **Separation av röst/musik** - [Demucs](https://github.com/facebookresearch/demucs) isolerar sång från bakgrundsmusik
3. **Översättning** - MarianMT (lokalt, offline), Google Translate, DeepL Free eller **Ollama LLM** (Qwen3, kortfattade översättningar med kortfattad information)
4. **identifiering av personer som talar (diarisering)** *(valfritt)* - [pyannote-audio](https://github.com/pyannote/pyannote-audio) identifierar vem som talar i varje segment
5. **röstdubbning** - [Edge-TTS](https://github.com/rany2/edge-tts) (400+ röster) eller [Coqui XTTS v2](https://github.com/coqui-ai/TTS) (röstkloning, för varje talare i konversationen)
6. **Mixing** - dubbad röst blandad tillbaka med original bakgrundsmusik
7. **Normalisering** - slutligt ljud normaliserat till -23 LUFS (EBU R128 sändningsstandard)
8. **Lip Sync** *(valfritt)* - [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) synkroniserar munrörelser till det dubbade ljudet

## Funktioner

- 🖥️ GUI med tema (Tkinter) - ingen kommandorad behövs; Graphite, Slate, Light och Neon teman, accentfärger, textstorlek och inställningspaneler som du kan ordna om genom att dra
- 🕹️ **Skins** - lekfulla utseenden i inställningarna: Dex och Handheld påminner om en fickkonsol (pixeltypsnitt, tjocka ramar), CRT och CRT Amber om en fosforskärm från 80-talet, med krökning och sveplinjer även på videon
- 🔊 **Lyssna innan du väljer** - en högtalarikon vid rösten spelar upp en provmening på målspråket (Edge-TTS) eller det kostnadsfria provet av en ElevenLabs-röst
- 🌍 **26 målspråk** med flera röster per språk
- 🌐 **UI på 26 språk** - själva gränssnittet anpassar sig efter ditt språk
- 🎬 **YouTube- och URL-stöd** - klistra in valfri YouTube-länk och översätt direkt (driven av yt-dlp)
- ▶️ **Integrerad videospelare** (libmpv/mpv) - färgkodade transportkontroller, spellista, A/B-original kontra dubbat ljud, växla mellan undertexter, ögonblicksbild, helskärm, öppen mapp
- ⏱️ **Översättning i realtid** - titta på en lokal fil eller en on demand-videolänk med översatta undertexter och ett reglage för fördröjning; motorer MarianMT / Google / DeepL / Ollama. Dubbningen använder Edge-TTS eller, valfritt, ElevenLabs-röster via en andra mpv-instans; överlappande meningar väntar, snabbas upp eller tonas ut. Pågående livesändningar stöds inte än.
- 🎵 Röst-/musikseparation via Demucs (behåller bakgrundsmusik)
- 🔇 **Stäng av originalljud**, tillgängligt före och under liveöversättning, tystar videons ljudspår samtidigt som den översatta rösten hålls hörbar. Stäng av den för att återställa originalljudet; den återställs när livesessionen slutar.
- 🧠 **MarianMT** - helt lokal, offline neural översättning (Helsingfors-NLP, inga gränser för begäranden, ingen API-nyckel)
- 🤖 **Ollama LLM-översättning** *(ny i v2.0)* - lokal LLM (Qwen3, Llama, Mistral) som producerar kortfattade översättningar för naturlig röstdubbning, automatisk upptäcker/installerar/startar/drar modell vid första användning
- 🎙️ **Röstkloning** - Coqui XTTS v2 klonar personen som talar med originalljudets röst på målspråket (~1,8 GB-modell), med adaptiv hastighet per segment och flerfröförsök på hallucinationer
- 👥 **identifiering av personer som talar (diarisering)** - Pyannote-audio 3.1 identifierar flera personer som talar; XTTS klonar varje röst separat
- 💋 **Lip Sync** - Wav2Lip GAN synkroniserar munrörelser till det dubbade ljudet (~416 MB modell)
- 🔊 **Ljudnormalisering** - automatisk -23 LUFS loudness normalisering (EBU R128)
- ✏️ Undertextredigerare - granska och korrigera undertexter före röstdubbning
- 📦 Batchbearbetning - översätt flera videor eller webbadresser samtidigt
- ⚡ GPU-acceleration via CUDA (faller tillbaka till CPU automatiskt)
- 📄 Valfri `.srt` undertextexport
- 🔁 **DeepL Free** översättningsmotor (valfritt - 500 000 tecken/månad, kräver gratis API-nyckel)
- 🔧 **Auto-installation** - saknade Python-paket och ffmpeg installeras automatiskt vid första lanseringen
- 🧮 **Modeller för den här datorn** - känner av CPU, RAM, GPU, VRAM och ledigt diskutrymme, rekommenderar modeller för taligenkänning, översättning och röst efter hastighet, balans eller kvalitet, laddar ned och kontrollerar Whisper-modeller och mäter dem på din egen video
- 🗣️ **ElevenLabs-röster** *(valfritt, online, betalt)* - naturliga flerspråkiga röster för livedubbningen med din egen API-nyckel; om nyckeln eller kvoten fallerar tar Edge-TTS över
- 🧬 **Röstkloning med Voicebox** *(valfritt)* - klonar talarens röst via en separat lokal [Voicebox](https://github.com/jamiepine/voicebox)-server; körs den inte används Edge-TTS för videon

## Språk som stöds

Arabiska, kinesiska, danska, nederländska, engelska, finska, franska, grekiska, hindi, ungerska, indonesiska, italienska, japanska, koreanska, norska, polska, portugisiska, rumänska, ryska, spanska, svenska, turkiska, ukrainska, vietnamesiska, tyska

## Röstkatalog

Edge-TTS-röstkatalogen är definierad i `LANGUAGES` nära toppen av `video_translator_gui.py`. Den ordboken är källan till sanningen för målspråksnamn, GUI-röstradioknappar och CLI reservrösten när `--voice` utelämnas.

Claude/projekt-underhållsanteckningar speglar denna plats i `CLAUDE.md` under **Voice Catalog Source Of Truth**, så framtida kodagenter vet var de ska uppdatera röster och var README pekar användare.

## Översättningsmotorer

| Motor | Inställning | Gränser | Kvalitet |
|--------|-------|--------|---------|
| **Google Translate** *(standard)* | Inga | Inofficiell skrapning - kan strypas på stora videor | ★★★★ |
| **MarianMT** | Ingen - nedladdningar ~298 MB per språkpar vid första användningen | Ingen - helt offline efter nedladdning | ★★★★ |
| **DeepL Free** | Gratis API-nyckel på [deepl.com](https://www.deepl.com/pro-api) | 500 000 tecken/månad | ★★★★★ |
| **Ollama LLM** *(rekommenderas för röstdubbning - ny i v2.0)* | Autoinstallerad vid första användningen (~1 GB Ollama + 5 GB-modell) | Inga - helt lokalt | ★★★★★ |

> **MarianMT** använder [Helsinki-NLP/opus-mt](https://huggingface.co/Helsinki-NLP) modeller, cachade lokalt efter den första nedladdningen. Kräver explicit källspråk (automatisk identifiering stöds inte - välj källspråk manuellt). Nödvändiga Python-paket (`sacremoses`, `sentencepiece`) installeras automatiskt vid första val om de saknas.

> **Ollama LLM** *(ny i v2.0)* är den rekommenderade motorn för röstdubbning eftersom den producerar översättningar som är medvetna om måltidsluckan. Där MarianMT översätter bokstavligt och producerar italienska / spanska / franska ~25 % längre än engelska (tvingar fram ljudkomprimering på TTS), uppmanas LLM att hålla varje segment kortfattat och naturligt för talad leverans, vilket uppnår ett typiskt char-förhållande på 0,85-0,95 mot källan. Standardmodellen är `qwen3:8b` (5,2 GB på disk, ~6 GB VRAM); `qwen3:4b-instruct` (~3 GB) är det lätta alternativet, `qwen3:14b` det högre kvalitet. Pipelinen upptäcker automatiskt Ollama-binären, installerar den automatiskt via den officiella installationsprogrammet vid första användningen (med samtycke popup), startar demonen och drar den valda modellen - ingen manuell installation krävs. Växlar automatiskt till Google Translate om något saknas.

## Röstkloning (XTTS v2)

När den är aktiverad extraherar appen talarens röst från originalvideon och använder den som referens för att klona rösten på målspråket.

- Språk som stöds: AR, ZH, CS, DE, EN, ES, FR, HI, HU, IT, JA, KO, NL, PL, PT, RU, TR (17/26)
- För de återstående 9 språken används Edge-TTS automatiskt som reserv
- Modell (~1,8 GB) laddas ned automatiskt vid första användningen till `~/.local/share/tts/`
- **VAD-filtrerad referens** (v1.4): 10-15 s kontinuerligt tal valt från originalljudet via [silero-vad](https://github.com/snakers4/silero-vad) för bättre röstkloningskvalitet
- **Generationshastighet** konfigurerbar (`xtts_speed`, standard `1.25`): högre värden minskar efterbehandlade ljudkomprimeringsartefakter när den översatta texten är längre än källplatsen. Ställ in via `~/.config/videotranslatorai/config.json` eller CLI `--xtts-speed`
- Körs på CUDA eller CPU

## identifiering av personer som talar (diarisering) (pyannote-audio)

När den är aktiverad identifierar appen vem som talar i varje segment. I kombination med röstkloning klonas varje talares röst separat - perfekt för intervjuer, poddsändningar och videor med flera personer.

- Kräver en gratis [HuggingFace-token](https://huggingface.co/settings/tokens) (engångsregistrering)
- **Token lagras säkert** (v1.4) via OS-nyckelringen: Windows Credential Manager, macOS Keychain, Linux Secret Service. Automatisk migrering från tidigare JSON-lagring i klartext
- Efter den första nedladdningen fungerar helt offline
- Modell: `pyannote/speaker-diarization-3.1`

## Lip Sync (Wav2Lip)

När den är aktiverad använder appen Wav2Lip GAN för att synkronisera motivets munrörelser med det dubbade ljudet - personen verkar tala det översatta språket.

- Modell (~416 MB) och repo klonas automatiskt vid första användningen till `~/.local/share/wav2lip/`
- Körs på CUDA (rekommenderas) eller CPU
- Ökar handläggningstiden avsevärt
- Fungerar bäst på videor med ett enda, tydligt synligt ansikte

## Modeller för den här datorn

Avancerade inställningar > Modell > **Modeller för den här datorn** öppnar ett fönster som läser hårdvaran (CPU, RAM, GPU och användbart VRAM, ledigt diskutrymme) utan att ändra något och rekommenderar en modell för varje steg: taligenkänning för filer och live, översättning och röst.

- Välj **Hastighet**, **Balanserad** eller **Kvalitet**: varje rekommendation anger sina skäl.
- Alla andra alternativ går fortfarande att välja och bedöms för den här datorn: får plats, på gränsen, för stor, för lite diskutrymme eller onlinetjänst.
- **Ladda ned** hämtar en saknad Whisper-modell med förlopp och Avbryt och kontrollerar varje fil mot kontrollsummorna från Hugging Face; inget laddas ned innan du trycker på knappen.
- **Prestandatest** mäter den valda modellen på den inlästa videon (inläsning, första meningen, hastighet); ljudet lämnar aldrig datorn.
- **Tillämpa** ställer in modellerna; **Återställ föregående** tar tillbaka det tidigare valet. NVIDIA-GPU:er används via CUDA; AMD- (ROCm) och Apple-GPU:er visas, men där körs talmodellerna på CPU:n.

## Voicebox (röstkloning via en lokal server)

[Voicebox](https://github.com/jamiepine/voicebox) (MIT) är ett separat program som klonar röster. Installera och starta det själv; den här appen anropar bara dess lokala API och installerar det aldrig.

- Avancerade inställningar > Röstkloning > **Voicebox**: ange adressen (standard `http://127.0.0.1:17493`), motorn (`chatterbox` som standard) och tryck på **Kontrollera**.
- För varje video klonas en tillfällig röst från ett rent prov av talaren (en per talare med talaridentifiering) som tas bort efteråt.
- Bara en adress på den här datorn godtas, eftersom Voicebox API saknar autentisering.
- Om Voicebox inte svarar eller inte stöder målspråket dubbas videon med Edge-TTS.

## Ljudextrahering

Extrahera ljudet från en lokal fil eller en URL i stället för att översätta det. Välj ett format (MP3, M4A, Opus, OGG, FLAC eller WAV) och för förlustformat en bithastighet. Läget endast instrumental tar bort rösten med Demucs och behåller bara musiken.

Från kommandoraden:

```bash
python video_translator_gui.py video.mp4 --extract-audio --audio-format mp3 --audio-bitrate 320
python video_translator_gui.py video.mp4 --extract-audio --instrumental --audio-format flac
```

I det grafiska gränssnittet finns kontrollerna för ljudextrahering i Indata-kortet: välj format och bithastighet, aktivera endast instrumental för att behålla bara musiken och tryck på Extrahera.

## Krav

- Python 3.10+ (Windows-installationsprogrammet tillhandahåller 3.11.9 automatiskt)
- Windows 10/11 (x64), Linux eller macOS
- **NVIDIA GPU rekommenderas starkt** - se GPU-tabellen nedan
- 20 GB ledigt diskutrymme för en fullständig installation (PyTorch CUDA, Whisper large-v3, XTTS, Wav2Lip)

> **ffmpeg och alla Python-paket installeras automatiskt** vid första lanseringen om de saknas. Ingen manuell installation krävs.

**Valfritt systemberoende** - `rubberband-cli` (Linux: `sudo apt install rubberband-cli`, macOS: `brew install rubberband`). När den är installerad används den för tonhöjdsbevarande tidsutsträckning i det profilkontrollerade kvalitetsbandet (standard 1,15-1,50, upp till 1,65 för hårt innehåll), vilket tar bort den kvarvarande "chipmunk"-effekten på klonade XTTS-röster. Pipelinen körs oförändrad utan den (auto-backup till ffmpeg `atempo`). Kvalitetsprofiler föredrar nu extra korta översättningsförsök framför extrem ljudhastighet.

### GPU-stöd

Pipelinen använder fem GPU-accelererade komponenter (faster-whisper, Demucs, XTTS, Wav2Lip, pyannote). GPU-täckningen är inte enhetlig mellan leverantörer:

| GPU | Windows | Linux | Anteckningar |
|-----|---------|-------|-------|
| **NVIDIA** (RTX 20xx eller nyare, CUDA 12.4-drivrutin) | ✅ full acceleration | ✅ full acceleration | **Rekommenderas.** Alla 5 komponenter körs på GPU. |
| **AMD** (Radeon) | ⚠️ ofullständig (DirectML stöder inte XTTS och faster-whisper) | ⚠️ partiell (ROCm fungerar för Demucs/XTTS/pyannote men faster-whisper stöder bara CUDA) | Fungerar men Whisper-transkriptionen stannar på CPU och dominerar den totala tiden. |
| **Intel Arc** | ⚠️ stöd för omoget PyTorch XPU | ⚠️ samma sak | Ej testad. |
| **Ingen (endast CPU)** | ✅ fungerar | ✅ fungerar | Räkna med **10-20× långsammare** än i realtid. Ett klipp på 5 minuter kan ta mer än 50 minuter bara att transkribera med Whisper large-v3. |

**Rekommenderad NVIDIA VRAM:**

| VRAM | Vanliga grafikkort | Erfarenhet |
|------|---------------|-----------|
| 6 GB | GTX 1660, RTX 2060 | Användbar, kan inte köra XTTS + Wav2Lip samtidigt |
| 8 GB | RTX 3060 Ti, 4060 | Full pipeline, ingen marginal |
| **12 GB+** | **RTX 3060 12GB, 4070, 4080** | **Rekommenderas - bekvämt** |
| 24 GB | RTX 3090, 4090 | Reservkapacitet för stora partier |

## Installation

### Windows

Steg för steg, inget kommandorad behövs. Testat på en ren Windows 11-dator.

1. **Ladda ner** projektet: den gröna **Code**-knappen → **Download ZIP**, eller den senaste zip-filen från [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases). Packa upp den i valfri mapp, till exempel skrivbordet.
2. **Installera**: högerklicka på `setup_windows.bat` → **Kör som administratör** → tryck på `1` (Installera). Om SmartScreen säger "Windows skyddade din dator", klicka på **Mer information** → **Kör ändå**: skriptet är vanlig text, du kan öppna det med Anteckningar.
3. **Vänta**: på en ny dator med snabb anslutning tar det cirka 15 minuter och 8 GB diskutrymme. Installationsprogrammet laddar ner och konfigurerar, i denna ordning:
   - Python 3.11 (systemomfattande) och Microsoft Visual C++-runtime, om det saknas
   - Python-paketen: PyTorch (CUDA 12.4 med ett NVIDIA-grafikkort, annars CPU-versionen), faster-whisper, Demucs, coqui-tts, pyannote och Wav2Lip-stacken
   - Git for Windows (för Wav2Lip), ffmpeg och den integrerade videospelaren (libmpv i `mpv-runtime`; valfritt, allt annat fungerar utan den)
   - en **genväg på skrivbordet** för varje Windows-konto på datorn och en mapp i **Startmenyn** med programmet och **Uppdatera Video Translator AI**
4. **Starta** det från genvägen på skrivbordet eller Startmenyn. Utan ett NVIDIA-grafikkort körs appen på processorn, bara långsammare: välj en liten Whisper-modell.

> Allt installeras systemomfattande under `%ProgramFiles%\VideoTranslatorAI`, så alla Windows-användare på datorn hittar genvägen redo. Varje körning av `setup_windows.bat` skriver en logg till `%USERPROFILE%\VideoTranslatorAI-setup.log`: bifoga den när du rapporterar ett problem. Om installationsprogrammet avslutas med **INSTALLATIONEN OFULLSTÄNDIG**, kör det igen och välj `[2] Repair / Update`. VS C++ byggverktyg krävs inte: den underhållna `coqui-tts`-gaffeln tillhandahåller förkompilerade hjulpaket.

### Linux/macOS

```bash
# Python 3.11 till 3.13 krävs (PyTorch har ännu inga paket för 3.14): på en distribution där python3 är 3.14, använd python3.13 i kommandona nedan
# Klona repet
git clone https://github.com/HeartB1t/VideoTranslatorAI.git
cd VideoTranslatorAI

# Valfritt: installera den testade NVIDIA CUDA 12.4 PyTorch-stacken framtill
pip install --break-system-packages --index-url https://download.pytorch.org/whl/cu124 -r requirements/gpu-cu124.txt

# Valfritt: förinstallera alla Python runtime-paket istället för att låta det grafiska gränssnittet
# installera saknade paket vid första körningen
pip install --break-system-packages -r requirements.txt

# Valfritt: den integrerade videospelaren (libmpv från distributionen, python-mpv från PyPI)
sudo apt install libmpv2        # Fedora: mpv-libs, Arch: mpv, openSUSE: libmpv2
pip install --break-system-packages -r requirements/player.txt

# Valfritt: installera projektet som ett redigerbart Python-paket
pip install --break-system-packages --no-deps -e .

# Starta från källan
python video_translator_gui.py

# Eller efter redigerbar/paketinstallation
videotranslatorai
videotranslatorai --preflight
```

> För att starta från källkoden måste Python, Tkinter och pip redan vara installerade. Automatisk installation av beroenden sker i det grafiska gränssnittet; CLI visar vilka som saknas.

> Vid första start upptäcker det grafiska användargränssnittet alla saknade paket (faster-whisper, Demucs, Edge-TTS, etc.) och installerar dem automatiskt och strömmar utdata till loggfönstret. ffmpeg installeras också automatiskt via `apt-get` / `dnf` / `pacman` (Linux) eller laddas ner från GitHub (Windows). Startas den med en Python som PyTorch inte stöder startar appen om sig själv med en stödd Python som hittats på datorn.

> Rubriken visar ett **Spelare**-märke. När libmpv eller python-mpv saknas, säger den vänstra rutan vad som saknas och erbjuder **Installera spelare**: på Linux använder den pakethanteraren genom pkexec (då `sudo -n`) och visar det manuella kommandot när inget av dem fungerar; på Windows frågar den innan libmpv laddas ner för den aktuella användaren (cirka 32 MB).

### Kravprofiler

Behåll `requirements/` bredvid `requirements.txt` och `setup_windows.bat`. Dessa profiler behövs för installation och reparation. Filen `requirements.txt` i rotmappen inkluderar alla körningsprofiler; `requirements/dev.txt` används bara för utveckling och tester.

| Arkiv | Syfte |
|------|---------|
| `requirements.txt` | Fullständig, bakåtkompatibel körtidsinstallation. |
| `requirements/core.txt` | Standardpipeline-paket som används av GUI/CLI. |
| `requirements/optional.txt` | XTTS, MarianMT tokenizers, diarisering, VAD, nyckelring. |
| `requirements/wav2lip.txt` | Wav2Lip körtid och stack för ansiktsdetektering (`new-basicsr`, `facexlib`, `dlib`). |
| `requirements/gpu-cu124.txt` | PyTorch stack testad med NVIDIA CUDA 12.4 hjul. |
| `requirements/player.txt` | Integrerad videospelare: python-mpv (behöver libmpv från systemet eller från Windows-installationsprogrammet). |
| `requirements/dev.txt` | Lättviktsberoenden som används av CI/enhetstester. |

## Uppdatera

### Windows

Startmenyn → **Video Translator AI** → **Uppdatera Video Translator AI** (den begär administratörsrättigheter), eller kör `setup_windows.bat` som administratör och välj `[2] Repair / Update`. Installationsprogrammet kontrollerar [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases): när en nyare version finns laddar det ner utgåvan, verifierar dess SHA256-kontrollsumma och installerar den; annars reparerar det de aktuella filerna. Dina inställningar, sparade nycklar, nedladdade modeller och översatta videor behålls. Utan internetanslutning hoppas uppdateringen över och reparationen fortsätter.

### Linux/macOS

```bash
cd VideoTranslatorAI
git pull
pip install --break-system-packages -r requirements.txt
```

## Avinstallera

### Windows

Kör `setup_windows.bat` (högerklicka → **Kör som administratör**) och välj `[3] Uninstall` från menyn. Tre avinstallationsunderlägen erbjuds:

| Läge | Admin krävs | Omfattning |
|------|----------------|-------|
| **[1] Fullständig avinstallation - ett klick** | ✅ | Tar bort app-mappen, genvägen på skrivbordet och posterna i Startmenyn, ffmpeg från maskinen PATH, varje användares HF-modellcache (Whisper/XTTS) och config (`HF token`) och alla Python AI-paket installerade av installationsprogrammet. I slutet frågar den också (opt-in) om de ska avinstallera **Python 3.11** och **Git for Windows** tyst via deras registersträngar för tyst avinstallation. När Python 3.11 avinstalleras tas även de paket bort som pip installerade för den i den aktuella användarens mapp (`%APPDATA%\Python\Python311`), om inte en annan Python 3.11 fortfarande är installerad. |
| **[2] Endast nuvarande användare** | ❌ | Tar endast bort den körande användarens VTAI-konfiguration, HF/XTTS-cache och äldre installation per användare. **Lämnar den systemomfattande installationen intakt** så att andra Windows-konton på datorn kan fortsätta använda appen. |
| **[3] Anpassad - granulär** | ✅ för systemobjekt, ❌ för användarobjekt | Y/N-fråga för varje kategori: appmapp, genväg, systemets PATH, äldre installationer per användare, användarkonfigurationer och cacheminnen, därefter grupper av Python-paket (TTS, PyTorch, Whisper+ctranslate2, Demucs, Wav2Lip-beroenden, pyannote och verktyg för bearbetningskedjan) och till sist valfri avinstallation av Python 3.11 och Git. |

Varje läge tar också bort det programmet sparar åt användaren: konfiguration och dagliga loggar (`%APPDATA%\VideoTranslatorAI`), programdata med körmiljöerna för spelare, JavaScript och Wav2Lip (`%LOCALAPPDATA%\VideoTranslatorAI`), tillfälliga filer för realtid (`%TEMP%\VideoTranslatorAI`), MarianMT-modellerna och de sparade nycklarna (HF-token, ElevenLabs) från Windows Autentiseringshanteraren. Nycklar sparas per Windows-konto: varje konto tar bort sina egna med `[2]`.

**Aldrig borttagen automatiskt:** Visual Studio C++ Build Tools (om de finns från äldre körningar) och Microsoft Visual C++-runtime, som delas av andra program. Använd *Appar och funktioner* i Windows-inställningarna för att ta bort dem manuellt om så önskas. Installationsloggen `%USERPROFILE%\VideoTranslatorAI-setup.log` behålls med avsikt.

### Linux/macOS

Inget dedikerat avinstallationsprogram - ta bort manuellt:

```bash
# Python-paket installerade av det grafiska användargränssnittets autoinstallerare
pip uninstall -y faster-whisper demucs soundfile edge-tts deep-translator pydub \
    yt-dlp pyloudnorm sentencepiece sacremoses pyannote.audio torchcodec \
    coqui-tts transformers torch torchaudio torchvision new-basicsr basicsr facexlib dlib ctranslate2 mpv

# Användardata och modellcacher
rm -rf ~/.cache/huggingface/hub/models--*whisper*
rm -rf ~/.cache/huggingface/hub/models--*XTTS* ~/.cache/huggingface/hub/models--*coqui*
rm -rf ~/.cache/huggingface/hub/models--*pyannote*
rm -rf ~/.local/share/tts ~/.local/share/wav2lip ~/.cache/wav2lip
rm -rf ~/.config/videotranslatorai          # config (teman, panelordning, inställningar)
rm -rf ~/.local/share/fonts/VideoTranslatorAI   # typsnitt för skins
rm -rf ~/.cache/huggingface/hub/models--Helsinki-NLP--opus-mt*   # MarianMT-översättningsmodeller
rm -rf ~/.local/share/VideoTranslatorAI                          # programdata (JavaScript-körmiljö för yt-dlp)
rm -rf "${TMPDIR:-/tmp}/VideoTranslatorAI"                       # tillfälliga filer för realtid
# sparade nycklar (HF-token, ElevenLabs)
python3 -c "import keyring; [keyring.delete_password('VideoTranslatorAI', u) for u in ('hf_token', 'elevenlabs_api_key') if keyring.get_password('VideoTranslatorAI', u)]"
rm -f  ~/.videotranslatorai_config.json     # äldre konfiguration av versioner <= 1.9, om sådan finns
```

## Användning

### Diagnostik

```bash
python video_translator_gui.py --preflight
python video_translator_gui.py --preflight --preflight-lipsync
python video_translator_gui.py --preflight --preflight-player
python -m videotranslator --preflight
```

Kör lokal miljödiagnostik utan att starta översättning eller installera något. `--preflight-lipsync` behandlar Wav2Lip ansiktspaket efter behov, vilket är användbart innan du aktiverar **Lip Sync**. GUI exponerar samma baskontroll från loggpanelens **Diagnostik**-knapp. `--preflight-player` behandlar den integrerade videospelaren (python-mpv och en laddningsbar libmpv) efter behov. `python -m videotranslator.libmpv_runtime check` sonderar enbart libmpv (utgång 0 klar, 2 otillgängliga).

**Loggfil:** allt som loggpanelen visar (varje klick och val, resultat, bearbetningssteg, fel med detaljer) sparas också i `logs/videotranslator.log` bredvid konfigurationen: `~/.config/videotranslatorai/logs/` på Linux, `%APPDATA%\VideoTranslatorAI\logs\` på Windows. En fil per dag, de senaste 7 dagarna sparas; knappen **Diagnostik** visar sökvägen. Bifoga den när du rapporterar ett problem. API-nycklar och text som skrivs i fälten skrivs aldrig. Varje rad visar tid, nivå (info, varning, fel, på gränssnittets språk, med varningar och fel färgade i panelen) och område, till exempel [ui] för klick, [job] för översättningar, [live] för realtid; varje start skriver ett huvud med version, system, GPU och inställningar.

### GUI

```bash
python video_translator_gui.py
```

**Layout:** inställningar för batchöversättning finns i kolumnen till höger, som en bunt med inställningspaneler: **Indata**, **Översättning**, **Arbetsflödesprofil**, **Start** och de hopfällbara avancerade sektionerna (modell, översättningsmotor, ljud, röstkloning, läppsynkronisering, diarisering, alternativ, hotwords). Det stora området till vänster är den **integrerade videospelaren** (transport, spellista, A/B-original vs dubbat ljud, undertexter, ögonblicksbild, helskärm), med fältet **realtidsöversättning** under den. Dra ett kort efter dess titel eller **≡**-handtaget för att flytta det uppåt eller nedåt i kolumnen; ordern sparas (`ui_panel_order`) och återställs vid nästa start. Loggpanelen längst ner kan döljas med **Göm logg**. Vid start öppnas fönstret centrerat på den aktuella monitorn (den under pekaren) och maximerat, så det fungerar bra på en multi-monitor setup.

**Videospelarens kontroller:** ikoner använder konsekventa funktionella färger i varje tema, oberoende av den valda accentfärgen:

| Kontroll | Färg |
|---------|--------|
| Spela upp video | Grönt |
| Pausa (ersätter Spela medan du spelar) | Amber |
| Stoppa uppspelningen | Korallröd |
| Föregående / bakåt 10 s / framåt 10 s / nästa | Blå |
| Ögonblicksbild | Violett |
| Öppna mappen | Guld |

Att sväva lägger till en subtil tonad bakgrund. Ej tillgängliga kontroller är neutrala; navigering i spellistan förblir användbar efter stopp. Verktygstips och tangentbordsfokusindikatorer förblir tillgängliga, så färg är inte det enda sättet att identifiera åtgärder.

**Från lokala filer:**
1. Klicka på **Lägg till** för att välja en eller flera videofiler
2. Välj käll- och målspråk
3. Öppna avsnittet **Modell** och välj en Whisper-modell (`small` är en bra balans mellan hastighet och noggrannhet)
4. Välj en röst och justera TTS-hastigheten om det behövs
5. *(Valfritt)* I **Översättningsmotorn** väljer du **Google** (standard), **MarianMT** (lokalt/offline), **DeepL Free** eller **Ollama LLM** (lokalt, rekommenderas för röstdubbning)
6. *(Valfritt)* Aktivera **Röstkloning** (XTTS v2) och/eller **identifiering av personer som talar (diarisering)**
7. *(Valfritt)* Aktivera **Lip Sync** (Wav2Lip)
8. Klicka på **Starta översättning**

**Från YouTube (eller någon annan webbplats som stöds):**
1. Klistra in en eller flera webbadresser i fältet **URL** (en per rad)
2. Konfigurera språk, modell och röst som vanligt
3. Klicka på **⬇ Ladda ner och översätt**

> yt-dlp stöder YouTube, Vimeo, Twitter/X, TikTok och [1000+ andra webbplatser](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md).

> ⚠️ **Meddelande om skälig användning:** Nedladdning av videor via yt-dlp anses vara automatisk åtkomst av plattformar som YouTube och kan bryta mot deras användarvillkor. Tung eller upprepad användning från samma IP-adress kan resultera i tillfälliga blockeringar (HTTP 429 / inloggningsfel). Använd en VPN eller rotera din IP om du stöter på nedladdningsfel. Detta verktyg är endast avsett för personligt, icke-kommersiellt bruk. Omdistribution av översatt innehåll kan göra intrång i upphovsrätten - respektera alltid den ursprungliga skaparens rättigheter. En 403 som kvarstår även med VPN och webbläsarinloggning är oftast PO-tokenet: se noten under felsökningstabellen längre ned.

### Realtidsöversättning (undertexter och experimentell röstdubbning)

Titta på en lokal fil eller en löst videolänk på begäran med översatta undertexter och valfri talad översättning. Använd fältet under spelaren:

**Från en länk:**

1. Klistra in en länk i fältet **URL**
2. Ställ in käll- och målspråk, välj en röst och justera skjutreglaget **Delay**
3. Välj **Dubbad röst** och/eller **Undertexter**
4. För att bara höra den översatta rösten, välj **Stäng av originalljud** innan du startar (på italienska: **Silenzia originale**, bredvid kryssrutan under textning)
5. Klicka på **Översätt i realtid** - länken är löst och översättningen startar

**Från en laddad fil:** ladda en video i spelaren (Inmatning -> Lägg till, välj den), lämna URL-fältet tomt, välj samma liveinställningar och klicka på **Översätt i realtid**. En URL har prioritet när fältet inte är tomt.

- **Motor:** MarianMT (offline, standard), Google, DeepL eller Ollama. Taligenkänning (Whisper) körs lokalt. Offlinemodeller behöver en första nedladdning.
- **Fördröjning:** för en fil i fördröjt läge, hur många sekunders översättning som buffras innan bilden fortsätter efter en paus (minst 8 s med röst, 4 s med bara undertexter). Stannar bilden gång på gång växer bufferten med 4 s upp till 30 s och fältet säger det.
- **Röstdubbning:** experimentell Edge-TTS-taluppspelning genom en andra mpv-instans. Det kräver internetåtkomst och är separat från batch-röstkloning.
- **ElevenLabs-röst:** valfri, under Avancerade inställningar > Röstkloning > **ElevenLabs liveröst**. Ange din API-nyckel, kontrollera den, välj en modell som talar målspråket och en röst. Den översatta texten skickas till ElevenLabs (betalas per tecken); nyckeln stannar i systemets nyckelring. Om nyckeln eller kvoten fallerar fortsätter Edge-TTS. Det öppnas också från knappen **ElevenLabs…** i realtidsfältet, vars rad visar vilken röst dubbningen använder.
  - Gratisabonnemang hos ElevenLabs (kontrollerat 27 september 2026): via API:t fungerar bara standardrösterna (Roger, Sarah, George, River...), med 10 000 tecken i månaden och högst 4 förfrågningar samtidigt. Fönstret markerar de röster som kräver ett betalt abonnemang.
  - Röster från ElevenLabs-biblioteket, klonade röster och fler tecken kräver ett betalt ElevenLabs-abonnemang, köpt av ElevenLabs enligt deras egna priser och villkor ([ElevenLabs pricing](https://elevenlabs.io/pricing)). VideoTranslatorAI är fortfarande gratis, är inte knutet till ElevenLabs och behöver det inte: Edge-TTS är den kostnadsfria standardrösten.
  - Modeller för realtid, första ljudet efter ungefär: Flash v2.5 0,2 s, Turbo v2.5 0,2 s, v3 Conversational 0,4 s. Multilingual v2 (0,9 s) och v3 (1-2 s) låter fylligare men hamnar efter videon; Turbo v2 och Flash v2 talar bara engelska.
  - När ElevenLabs avvisar en replik (nyckel, abonnemang, röst eller modell saknas, språk, tecknen slut, för många förfrågningar) säger realtidsfältet varför och loggen sparar ElevenLabs eget meddelande.
- **Stäng av originalljud:** tillgängligt både före start och under översättning. Den tystar hela originalsoundtracket, inklusive musik och effekter, men låter den översatta rösten höras. Det isolerar inte personen som talar i originalljudet. Stäng av den för att återställa ljudspåret; den återställs när livesessionen slutar. Spelarens högtalarknapp är den allmänna tysta kontrollen, inte denna oberoende kontroll.
- **Paus och sök:** videospelarens kontroller är anslutna till livesessionen; end-to-end ljudsynkronisering kräver fortfarande plattformsspecifika acceptanstest.
- **Nuvarande begränsningar:** kalibrering av ljudtimingen och godkännande på Windows återstår. Livesändningar som fortfarande växer stöds inte; beteckningen på liveläget innebär inte att en pågående sändning läses in löpande.

För en sparad dubbad video, använd **Ladda ner och översätt** / **Starta översättning** istället för förhandsgranskningen i realtid.

### Översättningsmotorblock och VPN

Två olika block kan hända, med olika korrigeringar:

| Block | Symptom | Fixa |
|-------|---------|-----|
| **Ladda ned** (yt-dlp) | "Logga in för att bekräfta att du inte är en bot", HTTP 429 / 403 | **VPN** / rotera IP, eller logga in på YouTube i din webbläsare (cookies läses automatiskt); eller ange `yt_dlp_cookies_file` i config.json till en cookies.txt exporterad från webbläsaren |
| **Översättning** (Googles kostnadsfria slutpunkt) | "Google Translate kunde inte översätta... förfrågningsfrekvens begränsad/blockerad" | Använd **MarianMT** (offline) eller **Ollama** (lokalt) - ingen gräns för begäranden. En VPN hjälper också. Batchflödet **faller nu tillbaka till MarianMT automatiskt** när Google blockeras. |

**PO-token (en 403 som varken VPN eller webbläsarinloggning tar bort).** YouTube inför i vågor ett GVS Proof-of-Origin-token (PO) för videodatan: sidan extraheras korrekt, sedan svarar varje ström HTTP 403 oavsett klient. Lösningen är en PO-tokenleverantör för yt-dlp, `bgutil-ytdlp-pot-provider`: en Docker-container som lyssnar på `127.0.0.1:4416` plus ett pip-plugin i samma Python-miljö som appen använder. När båda körs visar `yt-dlp -v` raden `PO Token Providers: bgutil` och 403-felet försvinner (bekräftat i praktiken). Två ärliga förbehåll. För det första slår den tokenblockeringen, inte den IP-bundna botkontrollen: på en redan flaggad IP kan webbläsarcookies från raden ovan fortfarande behövas. För det andra är leverantören GPL-3.0-programvara som du själv installerar vid körning (som JS-körmiljön); den medföljer inte denna app. Installationsdetaljer, image- och pluginversioner: [yt-dlp PO Token Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide) och leverantörens egen README.

```bash
docker run -d --name bgutil-provider --restart unless-stopped -p 127.0.0.1:4416:4416 brainicism/bgutil-ytdlp-pot-provider
pip install bgutil-ytdlp-pot-provider
```

### Teman och utseende

Klicka på kugghjulsikonen i rubriken för att öppna **Inställningar**:

- **Tema**: Automatisk (följer operativsystemets mörka/ljusläge), Graphite (standard), Slate, Light, Neon.
- **Skins**: Dex och Handheld (fickkonsol, pixeltypsnitt, tjocka ramar), CRT och CRT Amber (fosforskärm från 80-talet; även videon får krökning och sveplinjer via en mpv-shader). Graphite är fortfarande standard.
- **Accentfärg**: standard per tema, eller blå, kricka, violett, grön, bärnsten, ros.
- **Textstorlek**: liten, normal, stor, extra stor.
- **Gränssnittsspråk**: 26 språk.

Ändringar gäller omedelbart, utan att starta om, och sparas i konfigurationsfilen (`ui_theme`, `ui_accent`, `ui_scale`, `ui_lang`). **Återställ standardvärden** tar tillbaka Graphite-temat, standardaccenten, normal textstorlek och standardordningen för inställningspanelerna.

### Kommandorad

```bash
python video_translator_gui.py video.mp4 --lang-target en
python -m videotranslator video.mp4 --lang-target en
videotranslatorai video.mp4 --lang-target en
```

**Alla alternativ:**

| CLI-alternativ | Beskrivning | Standard |
|------|-------------|---------|
| `--output` / `-o` | Utmatningsfilsökväg | auto |
| `--output-dir` | Mapp för översatta filer (en plats, Windows och Linux) | `<videos>/VideoTranslatorAI` |
| `--preflight` | Kör lokal diagnostik och avsluta utan att översätta | - |
| `--preflight-lipsync` | med`--preflight`, kräva Wav2Lip-paketen (dlib, facexlib, basicsr) | - |
| `--preflight-player` | med`--preflight`, kräver den integrerade spelaren (python-mpv + libmpv) | - |
| `--model` | Viskarmodell (`tiny`till`large-v3-turbo`) . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . | `small` |
| `--lang-source` | Källspråk (`auto`för automatisk upptäckt) | `auto` |
| `--lang-target` | Målspråkskod (t.ex.`it`, , . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .`fr`, , . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .`de`) . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . | `it` |
| `--voice` | Kant-TTS röstnamn | auto |
| `--tts-rate` | TTS-hastighetsjustering (t.ex.`+10%`, , . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .`-20%`) . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . | `+0%` |
| `--subs-only` | Generera`.srt`endast, hoppa över dubbning | - |
| `--no-subs` | Hoppa över`.srt`generation | - |
| `--no-demucs` | Hoppa över röst- och musikseparation | - |
| `--no-original-audio` | Lägg inte till källljudet som ett alternativt spår | - |
| `--translation-engine` | `google`, , . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .`deepl`, , . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .`marian`, eller`llm_ollama` | `google` |
| `--deepl-key` | DeepL- gratis API- nyckel | - |
| `--ollama-model` | Ollama modellmärke | `qwen3:8b` |
| `--ollama-url` | Ollama- demonens webbadress | `http://localhost:11434` |
| `--ollama-no-slot-aware` | Inaktivera slot-aware uppmaning (snabbare, mindre begränsad) | - |
| `--ollama-thinking` | Aktivera Qwen3-tänkläge (lägre, färre idiom/grammarfel) | off |
| `--no-document-context` | Inaktivera sammanhang på dokumentnivå som injiceras i Ollamaprompter | - |
| `--no-cove` | Inaktivera andra passerkortet för Verifieringskedjan (Ollama) | - |
| `--diarize` | Aktivera högtalardiarisering (pyannote) | - |
| `--hf-token` | HuggingFace token för diarization (faller tillbaka till inställningsfilen) | - |
| `--lipsync` | Applicera Wav2Lip läpp synkronisering efter dubbning (första körning nedladdningar ~416 MB) | - |
| `--xtts` | Använd Coqui XTTS v2 röstkloning (~1,8 GB första körningen) | - |
| `--xtts-speed` | XTTS inmatad hastighetsfaktor (0,5-2,0); automatisk inställning per språkpar om utelämnad | auto |
| `--voicebox` | Clone rösten genom en kör Voicebox server | - |
| `--voicebox-url` | Röstboxens adress | `http://127.0.0.1:17493` |
| `--voicebox-engine` | Röstlådasmotor (`chatterbox`, , . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .`qwen`, . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . | `chatterbox` |
| `--hotwords` | Komma-separerade hotwords till partisk Whisper avkodning | - |
| `--hotwords-file` | JSON fil med hotwords (platt lista eller per språk dikt) | - |
| `--no-slot-expansion` | Inaktivera smart slot expansion / tidsupplåning för snäva segment | - |
| `--no-sentence-repair` | Inaktivera smarta meningsbegränsningsreparationer | - |
| `--no-whisper-sanity` | Inaktivera kontrollen efter whisper sanity | - |
| `--no-overlap-fade` | Inaktivera överlappning bleknar, återgå till hårdtrunkat vid TTS-överskott | - |
| `--difficulty-override` | Tvinga svårighetsprofilen (`easy`, , . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .`medium`, , . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .`hard`) . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . | auto |
| `--no-difficulty-profile` | Inaktivera svårighetsprofilorkestern (använd MEDIUM) | - |
| `--batch` | Behandla flera filer | - |
| `--extract-audio` | Extrahera ljudspåret istället för att översätta | - |
| `--audio-format` | Utmatningsformat för`--extract-audio`( )`mp3`- Vad är det med dig?`m4a`- Vad är det med dig?`opus`- Vad är det med dig?`ogg`- Vad är det med dig?`flac`- Vad är det med dig?`wav`) . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . | `mp3` |
| `--audio-bitrate` | Bitrat (kbps) för förlust`--audio-format`(t.ex. 320) | auto |
| `--instrumental` | med`--extract-audio`, behålla endast instrumental (Demucs) | - |

### integrationstester med riktiga modeller

Standardtestsviten undviker nedladdningar av riktiga modeller och långt GPU-arbete. Så här kör du opt-in empiriska kontroller för den installerade lokala stacken:

```bash
VTAI_RUN_HEAVY_SMOKE=1 python -m unittest discover -s tests -p "test_heavy_smoke.py" -v
```

Dessa kontroller validerar riktiga Wav2Lip-importer, Torch CUDA-tillgänglighet, Ollama-demontillgänglighet och faster-Whisper på syntetiskt tal. De misslyckas avsiktligt eller hoppar över när den lokala föraren/demonen/modellen inte är redo.

**Exempel:**

```bash
# Översätt italiensk video till engelska med lokala MarianMT
# (laddar ner ~298 MB-modell vid första användningen, sedan helt offline)
python video_translator_gui.py video.mp4 --lang-source it --lang-target en --translation-engine marian

# Översätt med röstkloning + identifiering av personer som talar (diarisering)
python video_translator_gui.py interview.mp4 --lang-target en --diarize --hf-token hf_xxx

# Översätt med läppsynk
python video_translator_gui.py video.mp4 --lang-target en --lipsync

# Endast undertexter (ingen röstdubbning)
python video_translator_gui.py video.mp4 --lang-target fr --subs-only
```

## Whisper-modeller

| Modell | Storlek | Hastighet | Noggrannhet |
|-------|------|-------|----------|
| tiny | 75 MB | ⚡⚡⚡⚡ | ★☆☆☆ |
| base | 145 MB | ⚡⚡⚡ | ★★☆☆ |
| small | 465 MB | ⚡⚡ | ★★★☆ |
| medium | 1,5 GB | ⚡ | ★★★★ |
| large-v2/v3 | 3 GB | 🐢 | ★★★★★ |
| large-v3-turbo | 1,6 GB | ⚡⚡ | ★★★★½ |

> `large-v3-turbo` är en destillerad version av `large-v3` (4 avkodarlager mot 32) - nästan hög kvalitet vid ungefär `medium`-nivåhastighet. Rekommenderad standard på en modern GPU när transkriptionshastigheten spelar roll; Kvalitetsminskningen på flerspråkigt material är liten.

> Modeller laddas ner automatiskt vid första användningen.

> Osäker på vilken modell som passar din dator? Öppna **Modeller för den här datorn** i modellinställningarna: den rekommenderar en utifrån hårdvaran och kan mäta den.

## Fristående modul CLI

Det modulära paketet exponerar fyra användarvända verktyg som kan anropas direkt utan att starta hela pipelinen:

```bash
# Pre-flight en video för ansiktsnärvaro (Wav2Lip skulle hoppa över om den saknas).
python3 -m videotranslator.face_detector path/to/video.mp4
# utgång 0 = ansikte närvarande, utgång 1 = inget ansikte

# Analysera en *_metrics.csv producerad av build_dubbed_track.
# Rapporter P50/P75/P90/P95 av pre_stretch_ratio, hörbarhetsbanduppdelning,
# sträckmotoranvändning och de sämsta avvikelserna i topp-N med sin måltext.
python3 -m videotranslator.metrics_csv path/to/video_metrics.csv

# Rensa text för TTS (skriver om kolon, semikolon, ellips, streck).
echo "alle 10:30 ho detto: andiamo!" | python3 -m videotranslator.tts_text_sanitizer

# Beräkna röstdubbningssvårigheter från en .srt- eller .json-segmentfil INNAN du kör TTS.
python3 -m videotranslator.difficulty_detector path/to/video_it.srt --target-lang it --expansion 1.25
```

Varje verktyg har `-h`/`--help` för kompletta alternativ. De är fristående och återanvänder samma moduler som pipelinen för röstdubbning är beroende av, så deras utdata förblir konsekventa med körtiden.

## Licens

MIT

### Komponenter från tredje part

Förvarskoden är MIT. Installatörerna laddar ner komponenterna nedan från sina egna källor vid installationen; projektet omfördelar dem inte.

- **libmpv** (https://github.com/mpv-player/mpv), motorn för den integrerade videospelaren. Windows: LGPL byggd av zhongfly (https://github.com/zhongfly/mpv-winbuild) testas först; en stiftad GPL byggd av shinchiro (https://sourceforge.net/projects/mpv-player-windows/files/libmpv/) är en reserv. `mpv-runtime\BUILD.txt` registrerar källan, licensens smak och mpv-commit, och licenstexten sitter bredvid DLL-filen. Linux: distributionspaketet (`libmpv2`, `libmpv1`, `mpv-libs` eller `mpv`).
- **FFmpeg** inuti libmpv (LGPL eller GPL, efter libmpv-bygget).
- **python-mpv** (`mpv` på PyPI), GPLv2+ eller LGPLv2.1+.
- **7-Zip `7zr.exe`** 26.03 (LGPL), används av Windows-installationsprogrammet för att extrahera libmpv och raderas efteråt.
- **Vulkan loader** (Khronos, MIT och Apache-2.0), laddas ner på Windows endast när `vulkan-1.dll` saknas.
- **edge-tts** (LGPLv3), används av pipeline för röstdubbning.
- **MarianMT-modeller** (Helsingfors-NLP), nedladdade från Hugging Face Hub vid första användningen under sina egna licenser (Apache-2.0 för `opus-mt`-modellerna, CC-BY-4.0 för `opus-mt-tc-big`).
- **Voicebox** (MIT, https://github.com/jamiepine/voicebox), valfritt, installeras separat av användaren; motorerna har egna licenser (Chatterbox MIT med ljudvattenmärke, TADA-vikter under Llama 3.2 Community License).
- **ElevenLabs** (https://elevenlabs.io), valfri onlinetjänst som används med användarens eget konto och API-nyckel enligt tjänstens egna villkor.
- Typsnitten **Pixelify Sans** och **VT323** (SIL Open Font License 1.1), som används av skins: de enda tredjepartsfilerna i arkivet, i `assets/fonts` bredvid licenstexterna.
