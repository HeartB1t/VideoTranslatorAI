# 🎬 Video Translator AI

[engelsk](../../README.md) | [Alle oversættelser](README.md)

**Læs denne side i:** [Bahasa Indonesia](README.id.md) · [Čeština](README.cs.md) · [Dansk](README.da.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Magyar](README.hu.md) · [Nederlands](README.nl.md) · [Norsk](README.no.md) · [Polski](README.pl.md) · [Português](README.pt.md) · [Română](README.ro.md) · [Suomi](README.fi.md) · [Svenska](README.sv.md) · [Tiếng Việt](README.vi.md) · [Türkçe](README.tr.md) · [Ελληνικά](README.el.md) · [Русский](README.ru.md) · [Українська](README.uk.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

[![tests](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml/badge.svg)](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml)

AI-drevet videostemmeoverspilningsværktøj, der automatisk transskriberer, oversætter og gendubber videoer til 26 sprog, med lokale behandlingsmuligheder og ingen API-nøgler påkrævet som standard. Whisper talegenkendelse kører lokalt; Edge-TTS, Google Translate og DeepL kræver en internetforbindelse. Valgfri funktioner (DeepL, identifikation af personer, der taler (diarisering)) kan kræve en API-nøgle eller adgangstoken.

![Video Translator AI's hovedvindue: videoafspiller og oversættelsespaneler](../../assets/screenshot.png)

> **v2.0** - modulær pakke, lokal Ollama-oversættelse, kvalitetsprofilorkestrering, installerbare Python-metadata og opt-in-integrationstest med rigtige modeller. Se [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases) og commit-historikken for den fulde liste over ændringer.

> **v2.1.0** - hærdet Windows-installationsprogram (Microsoft Visual C++-runtime, en tydelig installationslog, selvopdatering fra GitHub Releases), renere logfiler (én fremadskridende fremdriftslinje pr. download), softwarebaseret videodekodning på maskiner uden GPU og hævede transportknapper. Se [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases).

## Hvordan det virker

1. **Transskription** - [faster-Whisper](https://github.com/SYSTRAN/faster-whisper) transskriberer lyden (GPU accelereret)
2. **Stemme-/musikadskillelse** - [Demucs](https://github.com/facebookresearch/demucs) isolerer vokal fra baggrundsmusik
3. **Oversættelse** - MarianMT (lokal, offline), Google Translate, DeepL Free eller **Ollama LLM** (Qwen3, slot-bevidste kortfattede oversættelser)
4. **identifikation af personer, der taler (diarisering)** *(valgfrit)* - [pyannote-audio](https://github.com/pyannote/pyannote-audio) identificerer, hvem der taler i hvert segment
5. **stemmedubbing** - [Edge-TTS](https://github.com/rany2/edge-tts) (400+ stemmer) eller [Coqui XTTS v2](https://github.com/coqui-ai/TTS) (stemmekloning, for hver højttaler i samtalen)
6. **Mixing** - dubbet stemme blandet tilbage med original baggrundsmusik
7. **Normalisering** - endelig lyd normaliseret til -23 LUFS (EBU R128 udsendelsesstandard)
8. **Lip Sync** *(valgfrit)* - [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) synkroniserer mundbevægelser med den dubbede lyd

## Funktioner

- 🖥️ Tema-GUI (Tkinter) - ingen kommandolinje nødvendig; Graphite, Slate, Light og Neon temaer, accentfarver, tekststørrelse og indstillingspaneler, du kan omarrangere ved at trække
- 🕹️ **Skins** - legende udseender fra indstillingerne: Dex og Handheld minder om en lommekonsol (pixelskrift, tykke rammer), CRT og CRT Amber om en fosforskærm fra 80'erne, med krumning og scanlinjer også på videoen
- 🔊 **Lyt før du vælger** - et højttalerikon ved stemmen afspiller en prøvesætning på målsproget (Edge-TTS) eller den gratis prøve af en ElevenLabs-stemme
- 🌍 **26 målsprog** med flere stemmer pr. sprog
- 🌐 **UI på 26 sprog** - selve grænsefladen tilpasser sig dit sprog
- 🎬 **YouTube- og URL-understøttelse** - indsæt ethvert YouTube-link og oversæt direkte (drevet af yt-dlp)
- ▶️ **Integreret videoafspiller** (libmpv/mpv) - farvekodede transportkontroller, afspilningsliste, A/B original vs dubbet lyd, undertekstskift, snapshot, fuldskærm, åben mappe
- ⏱️ **Oversættelse i realtid** - se en lokal fil eller et on-demand videolink med oversatte undertekster og en forsinkelsesskyder; motorer MarianMT / Google / DeepL / Ollama. Dubbingen bruger Edge-TTS eller, valgfrit, ElevenLabs-stemmer via en anden mpv-instans; overlappende sætninger venter, speeder op eller tones ud. Igangværende liveudsendelser understøttes endnu ikke.
- 🎵 Stemme-/musikadskillelse via Demucs (beholder baggrundsmusik)
- 🔇 **Slå originallyd fra**, tilgængelig før og under liveoversættelse, dæmper videoens lydspor, mens den oversatte stemme holdes hørbar. Slå den fra for at gendanne den originale lyd; den nulstilles, når livesessionen slutter.
- 🧠 **MarianMT** - fuldt lokal, offline neural oversættelse (Helsinki-NLP, ingen grænser for anmodningshastighed, ingen API-nøgle)
- 🤖 **Ollama LLM-oversættelse** *(nyt i v2.0)* - lokal LLM (Qwen3, Llama, Mistral), der producerer slot-bevidste kortfattede oversættelser til naturlig stemmedubbing, auto-detekterer/installerer/starter/trækker model ved første brug
- 🎙️ **Stemmekloning** - Coqui XTTS v2 kloner personen, der taler med den originale lyds stemme på målsproget (~1,8 GB model), med adaptiv hastighed pr. segment og genforsøg med flere frø på hallucinationer
- 👥 **identifikation af personer, der taler (diarisering)** - Pyannote-audio 3.1 identificerer flere personer, der taler; XTTS kloner hver stemme separat
- 💋 **Lip Sync** - Wav2Lip GAN synkroniserer mundbevægelser til den dubbede lyd (~416 MB model)
- 🔊 **Lydnormalisering** - automatisk -23 LUFS loudness normalisering (EBU R128)
- ✏️ Underteksteditor - gennemgå og ret undertekster før stemmedubbing
- 📦 Batchbehandling - oversæt flere videoer eller URL'er på én gang
- ⚡ GPU-acceleration via CUDA (falder automatisk tilbage til CPU)
- 📄 Valgfri `.srt` underteksteksport
- 🔁 **DeepL Free** oversættelsesmotor (valgfrit - 500.000 tegn/måned, kræver gratis API-nøgle)
- 🔧 **Auto-installation** - manglende Python-pakker og ffmpeg installeres automatisk ved første lancering
- 🧮 **Modeller til denne pc** - registrerer CPU, RAM, GPU, VRAM og ledig diskplads, anbefaler modeller til talegenkendelse, oversættelse og stemme efter hastighed, balance eller kvalitet, henter og kontrollerer Whisper-modeller og måler dem på din egen video
- 🗣️ **ElevenLabs-stemmer** *(valgfrit, online, betalt)* - naturlige flersprogede stemmer til live-dubbingen med din egen API-nøgle; svigter nøglen eller kvoten, overtager Edge-TTS
- 🧬 **Stemmekloning med Voicebox** *(valgfrit)* - kloner den talendes stemme via en separat lokal [Voicebox](https://github.com/jamiepine/voicebox)-server; kører den ikke, bruger videoen Edge-TTS

## Understøttede sprog

Arabisk, kinesisk, tjekkisk, dansk, hollandsk, engelsk, finsk, fransk, tysk, græsk, hindi, ungarsk, indonesisk, italiensk, japansk, koreansk, norsk, polsk, portugisisk, rumænsk, russisk, spansk, svensk, tyrkisk, ukrainsk, vietnamesisk

## Stemmekatalog

Edge-TTS stemmekataloget er defineret i `LANGUAGES` nær toppen af `video_translator_gui.py`. Denne ordbog er kilden til sandheden for målsprogsnavne, GUI-stemmeradioknapper og CLI-tilbagegangsstemmen, når `--voice` er udeladt.

Claude/projekt-vedligeholdelsesnotater afspejler denne placering i `CLAUDE.md` under **Voice Catalog Source Of Truth**, så fremtidige kodeagenter ved, hvor de skal opdatere stemmer, og hvor README peger brugere.

## Oversættelsesmotorer

| Motor | Opsætning | Grænser | Kvalitet |
|--------|-------|--------|---------|
| **Google Translate** *(standard)* | Ingen | Uofficiel skrabning - kan blive droslet på store videoer | ★★★★ |
| **MarianMT** | Ingen - downloader ~298 MB pr. sprogpar ved første brug | Ingen - helt offline efter download | ★★★★ |
| **DeepL Free** | Gratis API-nøgle på [deepl.com](https://www.deepl.com/pro-api) | 500.000 tegn/måned | ★★★★★ |
| **Ollama LLM** *(anbefales til stemmedubbing - ny i v2.0)* | Automatisk installeret ved første brug (~1 GB Ollama + 5 GB model) | Ingen - helt lokalt | ★★★★★ |

> **MarianMT** bruger [Helsinki-NLP/opus-mt](https://huggingface.co/Helsinki-NLP) modeller, cachelagret lokalt efter den første download. Kræver eksplicit kildesprog (auto-detektering understøttes ikke - vælg kildesprog manuelt). Nødvendige Python-pakker (`sacremoses`, `sentencepiece`) installeres automatisk ved første valg, hvis de mangler.

> **Ollama LLM** *(nyt i v2.0)* er den anbefalede motor til stemmedubbing, fordi den producerer oversættelser, der er opmærksomme på måltidsvinduet. Hvor MarianMT oversætter bogstaveligt og producerer italiensk/spansk/fransk ~25 % længere end engelsk (tvinger hørbar lydkomprimering på TTS), bliver LLM bedt om at holde hvert segment kortfattet og naturligt for talt levering, hvilket opnår et typisk char-forhold på 0,85-0,95 vs. kilde. Standardmodellen er `qwen3:8b` (5,2 GB på disk, ~6 GB VRAM); `qwen3:4b-instruct` (~3 GB) er den lette mulighed, `qwen3:14b` den højere kvalitet. Pipelinen detekterer automatisk Ollama-binæren, installerer den automatisk via det officielle installationsprogram ved første brug (med samtykke popup), starter dæmonen og trækker den valgte model - ingen manuel opsætning påkrævet. Skifter automatisk til Google Translate, hvis der mangler noget.

## Stemmekloning (XTTS v2)

Når den er aktiveret, udtrækker appen talerens stemme fra den originale video og bruger den som reference til at klone stemmen på målsproget.

- Understøttede sprog: AR, ZH, CS, DE, EN, ES, FR, HI, HU, IT, JA, KO, NL, PL, PT, RU, TR (17/26)
- For de resterende 9 sprog bruges Edge-TTS automatisk som reserve
- Model (~1,8 GB) downloades automatisk ved første brug til `~/.local/share/tts/`
- **VAD-filtreret reference** (v1.4): 10-15 s kontinuerlig tale valgt fra den originale lyd via [silero-vad](https://github.com/snakers4/silero-vad) for bedre stemmekloningskvalitet
- **Generationshastighed** konfigurerbar (`xtts_speed`, standard `1.25`): højere værdier reducerer efterbehandlingslydkomprimeringsartefakter, når den oversatte tekst er længere end kildepladsen. Tune via `~/.config/videotranslatorai/config.json` eller CLI `--xtts-speed`
- Kører på CUDA eller CPU

## identifikation af personer, der taler (diarisering) (pyannote-lyd)

Når den er aktiveret, identificerer appen, hvem der taler i hvert segment. Kombineret med stemmekloning klones hver højttalers stemme separat - ideel til interviews, podcasts og videoer med flere personer.

- Kræver et gratis [HuggingFace-token](https://huggingface.co/settings/tokens) (engangsregistrering)
- **Token opbevaret sikkert** (v1.4) via OS nøglering: Windows Credential Manager, macOS Keychain, Linux Secret Service. Automatisk migrering fra tidligere JSON-lager i almindelig tekst
- Efter den første download fungerer den fuldt offline
- Model: `pyannote/speaker-diarization-3.1`

## Lip Sync (Wav2Lip)

Når den er aktiveret, anvender appen Wav2Lip GAN til at synkronisere motivets mundbevægelser med den dubbede lyd - personen ser ud til at tale det oversatte sprog.

- Model (~416 MB) og repo klonet automatisk ved første brug til `~/.local/share/wav2lip/`
- Kører på CUDA (anbefales) eller CPU
- Øger behandlingstiden markant
- Fungerer bedst på videoer med et enkelt, klart synligt ansigt

## Modeller til denne pc

Avancerede indstillinger > Model > **Modeller til denne pc** åbner et vindue, der læser hardwaren (CPU, RAM, GPU og brugbar VRAM, ledig diskplads) uden at ændre noget og anbefaler én model til hvert trin: talegenkendelse til filer og live, oversættelse og stemme.

- Vælg **Hastighed**, **Balanceret** eller **Kvalitet**: hver anbefaling angiver sine grunde.
- Alle andre muligheder kan stadig vælges og vurderes for denne pc: passer, på grænsen, for stor, for lidt diskplads eller onlinetjeneste.
- **Hent** henter en manglende Whisper-model med fremskridt og Annuller og kontrollerer hver fil mod Hugging Face-kontrolsummerne; intet hentes, før du trykker på knappen.
- **Benchmark** måler den valgte model på den indlæste video (indlæsning, første sætning, hastighed); lyden forlader aldrig pc'en.
- **Anvend** indstiller modellerne; **Gendan forrige** henter det tidligere valg tilbage. NVIDIA-GPU'er bruges via CUDA; AMD- (ROCm) og Apple-GPU'er vises, men talemodellerne kører der på CPU'en.

## Voicebox (stemmekloning via en lokal server)

[Voicebox](https://github.com/jamiepine/voicebox) (MIT) er et separat program, der kloner stemmer. Installer og start det selv; denne app kalder kun dets lokale API og installerer det aldrig.

- Avancerede indstillinger > Stemmekloning > **Voicebox**: angiv adressen (standard `http://127.0.0.1:17493`), motoren (`chatterbox` som standard) og tryk på **Kontrollér**.
- For hver video klones en midlertidig stemme ud fra en ren prøve af den talende (én pr. taler med talerseparation), som bagefter slettes.
- Kun en adresse på denne pc accepteres, fordi Voicebox-API'et ikke har godkendelse.
- Svarer Voicebox ikke eller understøtter det ikke målsproget, dubbes videoen med Edge-TTS.

## Udtræk af lyd

Udtræk lyden fra en lokal fil eller en URL i stedet for at oversætte den. Vælg et format (MP3, M4A, Opus, OGG, FLAC eller WAV) og for formater med tab en bitrate. Tilstanden kun instrumental fjerner stemmen med Demucs og beholder kun musikken.

Fra kommandolinjen:

```bash
python video_translator_gui.py video.mp4 --extract-audio --audio-format mp3 --audio-bitrate 320
python video_translator_gui.py video.mp4 --extract-audio --instrumental --audio-format flac
```

I den grafiske grænseflade ligger kontrollerne til udtræk af lyd i Input-kortet: vælg format og bitrate, slå kun instrumental til for kun at beholde musikken, og tryk på Udtræk.

## Krav

- Python 3.10+ (Windows-installationsprogrammet sørger automatisk for 3.11.9)
- Windows 10/11 (x64), Linux eller macOS
- **NVIDIA GPU anbefales stærkt** - se GPU-tabellen nedenfor
- 20 GB ledig diskplads til en fuld installation (PyTorch CUDA, Whisper large-v3, XTTS, Wav2Lip)

> **ffmpeg og alle Python-pakker installeres automatisk** ved første lancering, hvis de mangler. Ingen manuel opsætning påkrævet.

**Valgfri systemafhængighed** - `rubberband-cli` (Linux: `sudo apt install rubberband-cli`, macOS: `brew install rubberband`). Når den er installeret, bruges den til tonehøjdebevarende tidsudstrækning i det profilkontrollerede kvalitetsbånd (standard 1,15-1,50, op til 1,65 for hårdt indhold), hvilket fjerner den resterende "chipmunk"-effekt på klonede XTTS-stemmer. Pipelinen kører uændret uden den (auto-fallback til ffmpeg `atempo`). Kvalitetsprofiler foretrækker nu ekstra korte oversættelsesforsøg frem for ekstrem lydhastighed.

### GPU understøttelse

Rørledningen bruger fem GPU-accelererede komponenter (faster-whisper, Demucs, XTTS, Wav2Lip, pyannote). GPU-dækning er ikke ensartet på tværs af leverandører:

| GPU | Windows | Linux | Noter |
|-----|---------|-------|-------|
| **NVIDIA** (RTX 20xx eller nyere, CUDA 12.4 driver) | ✅ fuld acceleration | ✅ fuld acceleration | **Anbefalet.** Alle 5 komponenter kører på GPU. |
| **AMD** (Radeon) | ⚠️ ufuldstændig (DirectML understøtter ikke XTTS og faster-whisper) | ⚠️ delvis (ROCm virker for Demucs/XTTS/pyannote, men faster-whisper understøtter kun CUDA) | Virker, men Whisper-transskription forbliver på CPU og dominerer den samlede tid. |
| **Intel Arc** | ⚠️ umoden PyTorch XPU-understøttelse | ⚠️ det samme | Ikke testet. |
| **Ingen (kun CPU)** | ✅ virker | ✅ virker | Forvent **10-20× langsommere** end i realtid. Et 5-minutters klip kan tage 50+ minutter bare at transskribere med Whisper large-v3. |

**Anbefalet NVIDIA VRAM:**

| VRAM | Typiske grafikkort | Erfaring |
|------|---------------|-----------|
| 6 GB | GTX 1660, RTX 2060 | Brugbar, kan ikke køre XTTS + Wav2Lip samtidigt |
| 8 GB | RTX 3060 Ti, 4060 | Fuld pipeline, ingen margin |
| **12 GB+** | **RTX 3060 12GB, 4070, 4080** | **Anbefalet - behagelig** |
| 24 GB | RTX 3090, 4090 | Reservekapacitet til store partier |

## Installation

### Windows

Trin for trin, ingen kommandolinje nødvendig. Testet på en ren Windows 11-pc.

1. **Download** projektet: den grønne **Kode**-knap → **Download ZIP**, eller den nyeste zip fra [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases). Pak den ud i en vilkårlig mappe, for eksempel skrivebordet.
2. **Installer**: højreklik på `setup_windows.bat` → **Kør som administrator** → tryk på `1` (Install). Hvis SmartScreen siger "Windows beskyttede din pc", så klik på **Flere oplysninger** → **Kør alligevel**: scriptet er ren tekst, du kan åbne det med Notesblok.
3. **Vent**: på en ny pc med en hurtig forbindelse tager det cirka 15 minutter og 8 GB diskplads. Installationsprogrammet downloader og opsætter i denne rækkefølge:
   - Python 3.11 (systemdækkende) og Microsoft Visual C++-runtime, når den mangler
   - Python-pakkerne: PyTorch (CUDA 12.4 med et NVIDIA-grafikkort, ellers CPU-versionen), faster-whisper, Demucs, coqui-tts, pyannote og Wav2Lip-stakken
   - Git for Windows (til Wav2Lip), ffmpeg og den integrerede videoafspiller (libmpv i `mpv-runtime`; valgfri, alt andet virker uden den)
   - en **skrivebordsgenvej** for hver Windows-konto på pc'en og en mappe i **Startmenuen** med programmet og **Opdater Video Translator AI**
4. **Start** det fra skrivebordsgenvejen eller Startmenuen. Uden en NVIDIA-GPU kører appen på CPU'en, blot langsommere: vælg en lille Whisper-model.

> Alt installeres systemdækkende under `%ProgramFiles%\VideoTranslatorAI`, så enhver Windows-bruger på maskinen finder genvejen klar. Hver kørsel af `setup_windows.bat` skriver en log til `%USERPROFILE%\VideoTranslatorAI-setup.log`: vedhæft den, når du rapporterer et problem. Hvis installationsprogrammet slutter med **INSTALLATIONEN ER IKKE FULDFØRT**, så kør det igen og vælg `[2] Repair / Update`. VS C++ byggeværktøjer er ikke påkrævet: den vedligeholdte `coqui-tts`-forgrening leverer prækompilerede pakker.

### Linux / macOS

```bash
# Python 3.11 til 3.13 kræves (PyTorch har endnu ingen pakker til 3.14): på en distribution hvor python3 er 3.14, brug python3.13 i kommandoerne nedenfor
# Systempakker: ffmpeg til lyd og video, git og en C++-compiler til Lip Sync, zstd til Ollama, rubberband-cli (valgfri) til bedre ændring af stemmens tempo
sudo apt install python3-pip python3-tk python3-dev ffmpeg git build-essential zstd rubberband-cli  # Fedora: python3-pip python3-tkinter python3-devel ffmpeg-free git gcc-c++ zstd rubberband; Arch: python-pip tk ffmpeg git base-devel zstd rubberband; macOS: brew install ffmpeg git rubberband

# Klon repoen
git clone https://github.com/HeartB1t/VideoTranslatorAI.git
cd VideoTranslatorAI

# Valgfrit: Installer den testede NVIDIA CUDA 12.4 PyTorch-stak foran
pip install --break-system-packages --index-url https://download.pytorch.org/whl/cu124 -r requirements/gpu-cu124.txt

# Valgfrit: Forinstaller alle Python runtime-pakker i stedet for at lade GUI'en
# installer manglende pakker ved første kørsel
pip install --break-system-packages -r requirements.txt

# Valgfrit: den integrerede videoafspiller (libmpv fra distributionen, python-mpv fra PyPI)
sudo apt install libmpv2        # Fedora: mpv-libs, Arch: mpv, openSUSE: libmpv2
pip install --break-system-packages -r requirements/player.txt

# Valgfrit: Installer projektet som en redigerbar Python-pakke
pip install --break-system-packages --no-deps -e .

# Start fra kilden
python video_translator_gui.py

# Eller efter redigerbar/pakkeinstallation
videotranslatorai
videotranslatorai --preflight
```

> For at starte fra kildekoden skal Python, Tkinter og pip allerede være installeret. Automatisk installation af afhængigheder sker i den grafiske grænseflade; CLI viser, hvilke der mangler.

> Ved første lancering registrerer GUI eventuelle manglende pakker (faster-whisper, Demucs, Edge-TTS osv.) og installerer dem automatisk og streamer output til logvinduet. ffmpeg installeres også automatisk via `apt-get` / `dnf` / `pacman` / `zypper` (Linux) eller downloades fra GitHub (Windows). Startes den med en Python, som PyTorch ikke understøtter, genstarter appen af sig selv med en understøttet Python fundet på pc'en.

> Overskriften viser et **Player**-badge. Når libmpv eller python-mpv mangler, siger den venstre rude, hvad der mangler, og tilbyder **Installer afspiller**: på Linux bruger den pakkehåndteringen gennem pkexec (derefter `sudo -n`) og viser den manuelle kommando, når ingen af ​​dem virker; på Windows spørger den før download af libmpv for den aktuelle bruger (ca. 32 MB).

### Krav profiler

Behold `requirements/` ved siden af `requirements.txt` og `setup_windows.bat`. Disse profiler er nødvendige til installation og reparation. Filen `requirements.txt` i rodmappen inkluderer alle kørselsprofiler; `requirements/dev.txt` bruges kun til udvikling og test.

| Fil | Formål |
|------|---------|
| `requirements.txt` | Fuld, bagudkompatibel runtime-installation. |
| `requirements/core.txt` | Standard pipeline-pakker brugt af GUI/CLI. |
| `requirements/optional.txt` | XTTS, MarianMT tokenizere, diarisering, VAD, nøglering. |
| `requirements/wav2lip.txt` | Wav2Lip runtime og ansigtsgenkendelsesstak (`new-basicsr`, `facexlib`, `dlib`). |
| `requirements/gpu-cu124.txt` | PyTorch stack testet med NVIDIA CUDA 12.4 hjul. |
| `requirements/player.txt` | Integreret videoafspiller: python-mpv (kræver libmpv fra systemet eller fra Windows-installationsprogrammet). |
| `requirements/dev.txt` | Letvægtsafhængigheder brugt af CI/enhedstest. |

## Opdatering

### Windows

Startmenuen → **Video Translator AI** → **Opdater Video Translator AI** (den beder om administratorrettigheder), eller kør `setup_windows.bat` som administrator og vælg `[2] Repair / Update`. Installationsprogrammet tjekker [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases): hvis der findes en nyere version, downloader det udgivelsen, verificerer dens SHA256-tjeksum og installerer den; ellers reparerer det de nuværende filer. Dine indstillinger, gemte nøgler, downloadede modeller og oversatte videoer bevares. Uden internetforbindelse springes opdateringen over, og reparationen fortsætter.

### Linux / macOS

```bash
cd VideoTranslatorAI
git pull
pip install --break-system-packages -r requirements.txt
```

## Afinstaller

### Windows

Kør `setup_windows.bat` (højreklik → **Kør som administrator**) og vælg `[3] Uninstall` fra menuen. Der tilbydes tre undertilstande til afinstallation:

| tilstand | Admin påkrævet | Omfang |
|------|----------------|-------|
| **[1] Fuld afinstallation - ét klik** | ✅ | Fjerner app-mappen, genvejene, appens ffmpeg fra PATH og appens Python-pakker; hos hver bruger fjernes konfiguration, logfiler, runtimes, midlertidige filer og modeller. Der spørges særskilt om pip-cachen, **Python 3.11** (med alle pakker), **Git for Windows** og **Ollama** (med dens modeller). |
| **[2] Kun nuværende bruger** | ❌ | Fjerner det, der tilhører den aktuelle bruger: konfiguration, logfiler, gemte nøgler, runtimes, midlertidige filer, modeller og den gamle installation pr. bruger. Der spørges om appens pakker i brugerens egen Python-mappe. **Lader systeminstallationen være intakt** for de andre Windows-konti. |
| **[3] Brugerdefineret - granulær** | ✅ | Spørger Y/N for hvert punkt: app-mappe, genveje, PATH, gamle installationer pr. bruger, konfiguration, modeller, gemte nøgler, hver gruppe Python-pakker, pip-cache, Python 3.11, Git og Ollama. |

Kun denne apps modeller slettes (Whisper, MarianMT, XTTS v2, Demucs, pyannote, Wav2Lip), også når en variabel som `HF_HOME` eller `TORCH_HOME` har flyttet dem; andre programmers modeller bliver. Konfiguration og logfiler ligger i `%APPDATA%\VideoTranslatorAI`, runtimes i `%LOCALAPPDATA%\VideoTranslatorAI`. Gemte nøgler (HF-token, ElevenLabs) ligger i Windows Legitimationsstyring, adskilt for hver konto: hver konto fjerner sine egne med `[2]`.

**Bliver liggende:** dine videoer og undertekster samt det, andre programmer deler: `numpy`, `requests`, `tqdm` og de pakker, pip tilføjede for de fjernede, Microsoft Visual C++-runtime og Visual Studio Build Tools. Installationsloggen `%USERPROFILE%\VideoTranslatorAI-setup.log` bevares med vilje.

### Linux / macOS

`uninstall_linux.sh` viser med størrelser, hvad appen har installeret eller hentet, og spørger før hver gruppe. Den bruger aldrig sudo.

```bash
cd VideoTranslatorAI
bash uninstall_linux.sh --dry-run          # viser kun listen
bash uninstall_linux.sh                    # spørger før hver gruppe
bash uninstall_linux.sh --python ~/venv    # hvis appen kører med en anden Python eller i et virtuelt miljø
```

Grupperne er: gemte nøgler, indstillinger og logfiler, denne apps modeller, JavaScript-runtime med skrifttyper og midlertidige filer, Ollama, hvis appen installerede den (dens modeller er et særskilt spørgsmål), og Python-pakkerne. `--yes` svarer ja til alt undtagen Ollamas modeller. Mapper flyttet af variabler som `HF_HOME` eller `XDG_CACHE_HOME` er med; symbolske links følges ikke.

**Bliver liggende:** dine videoer, undertekster og outputmappen, andre programmers modeller, `numpy`, `requests`, `tqdm` og de pakker, pip tilføjede for de fjernede. For systempakker som ffmpeg og libmpv viser scriptet den kommando, du skal køre. Slet programmappen til sidst.

## Brug

### Diagnostik

```bash
python video_translator_gui.py --preflight
python video_translator_gui.py --preflight --preflight-lipsync
python video_translator_gui.py --preflight --preflight-player
python -m videotranslator --preflight
```

Kører lokalmiljødiagnostik uden at starte oversættelse eller installere noget. `--preflight-lipsync` behandler Wav2Lip ansigtspakker efter behov, hvilket er nyttigt, før du aktiverer **Lip Sync**. GUI'en afslører det samme basistjek fra logpanelets **Diagnostik**-knap. `--preflight-player` behandler den integrerede videoafspiller (python-mpv og en indlæsbar libmpv) efter behov. `python -m videotranslator.libmpv_runtime check` sonderer libmpv alene (udgang 0 klar, 2 utilgængelige).

**Logfil:** alt, hvad logpanelet viser (hvert klik og valg, resultater, behandlingstrin, fejl med detaljer), gemmes også i `logs/videotranslator.log` ved siden af konfigurationen: `~/.config/videotranslatorai/logs/` på Linux, `%APPDATA%\VideoTranslatorAI\logs\` på Windows. Én fil pr. dag, de seneste 7 dage gemmes; knappen **Diagnostik** viser stien. Vedhæft den, når du rapporterer et problem. API-nøgler og tekst skrevet i felterne skrives aldrig. Hver linje viser tidspunkt, niveau (info, advarsel, fejl, på grænsefladens sprog, med advarsler og fejl farvet i panelet) og område, fx [ui] for klik, [job] for oversættelser, [live] for realtid; hver start skriver et hoved med version, system, GPU og indstillinger.

### GUI

```bash
python video_translator_gui.py
```

**Layout:** batch-oversættelsesindstillinger findes i kolonnen til højre, som en stak af indstillingspaneler: **Input**, **Oversættelse**, **Workflow-profil**, **Start** og de sammenklappelige avancerede sektioner (model, oversættelsesmaskine, lyd, stemmekloning, læbesynkronisering, diarisering, muligheder, hotwords). Det store område til venstre er den **integrerede videoafspiller** (transport, afspilningsliste, A/B-original vs dubbet lyd, undertekster, snapshot, fuldskærm), med linjen **realtidsoversættelse** nedenunder. Træk et kort efter dets titel eller **≡**-håndtaget for at flytte det op eller ned i kolonnen; ordren gemmes (`ui_panel_order`) og gendannes ved næste start. Logpanelet i bunden kan skjules med **Skjul log**. Ved start åbnes vinduet centreret om den aktuelle skærm (den under markøren) og maksimeret, så det opfører sig godt på en multi-monitor opsætning.

**Video-videoafspillerens kontrolelementer:** ikoner bruger ensartede funktionelle farver i hvert tema, uafhængigt af den valgte accentfarve:

| Kontrol | Farve |
|---------|--------|
| Afspil video | Grøn |
| Pause (erstatter Afspil under afspilning) | Amber |
| Stop afspilning | Koralrød |
| Forrige / tilbage 10 s / frem 10 s / næste | Blå |
| Snapshot | Violet |
| Åbn mappe | Guld |

At svæve tilføjer en subtil tonet baggrund. Utilgængelige kontroller er neutrale; afspilningslistenavigation forbliver brugbar efter Stop. Værktøjstip og tastaturfokusindikatorer forbliver tilgængelige, så farve er ikke den eneste måde at identificere handlinger på.

**Fra lokale filer:**
1. Klik på **Tilføj** for at vælge en eller flere videofiler
2. Vælg kilde- og målsprog
3. Åbn sektionen **Model** og vælg en Whisper-model (`small` er en god balance mellem hastighed/nøjagtighed)
4. Vælg en stemme, og juster TTS-hastigheden, hvis det er nødvendigt
5. *(Valgfrit)* I **Oversættelsesprogrammet** skal du vælge **Google** (standard), **MarianMT** (lokalt/offline), **DeepL Free** eller **Ollama LLM** (lokalt, anbefales til stemmedubbing)
6. *(Valgfrit)* Aktiver **Stemmekloning** (XTTS v2) og/eller **identifikation af personer, der taler (diarisering)**
7. *(Valgfrit)* Aktiver **Lip Sync** (Wav2Lip)
8. Klik på **Start oversættelse**

**Fra YouTube (eller et hvilket som helst understøttet websted):**
1. Indsæt en eller flere webadresser i feltet **URL** (en pr. linje)
2. Konfigurer sprog, model og stemme som normalt
3. Klik på **⬇ Download og oversæt**

> yt-dlp understøtter YouTube, Vimeo, Twitter/X, TikTok og [1000+ andre websteder](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md).

> ⚠️ **Bemærkning om rimelig brug:** At downloade videoer via yt-dlp betragtes som automatiseret adgang af platforme som YouTube og kan overtræde deres servicevilkår. Tung eller gentagen brug fra den samme IP-adresse kan resultere i midlertidige blokeringer (HTTP 429 / log-in påkrævet fejl). Brug en VPN eller roter din IP, hvis du støder på downloadfejl. Dette værktøj er kun beregnet til personlig, ikke-kommerciel brug. Videredistribution af oversat indhold kan krænke ophavsretten - respekter altid den oprindelige skabers rettigheder. En 403, der bliver ved selv med VPN og browserlogin, er som regel PO-tokenet: se noten under fejlfindingstabellen længere nede.

### Oversættelse i realtid (undertekster og eksperimentel stemmedubbing)

Se en lokal fil eller et løst on-demand videolink med oversatte undertekster og valgfri talt oversættelse. Brug bjælken under afspilleren:

**Fra et link:**

1. Indsæt et link i feltet **URL**
2. Indstil kilde- og målsprog, vælg en stemme og juster skyderen **Delay**
3. Vælg **Dubbet stemme** og/eller **Undertekster**
4. For kun at høre den oversatte stemme skal du vælge **Slå originallyd fra** før start (på italiensk: **Silenzia originale**, ud for afkrydsningsfeltet for undertekster)
5. Klik på **Oversæt i realtid** - linket er løst, og oversættelsen starter

**Fra en indlæst fil:** indlæs en video i afspilleren (Input -> Tilføj, vælg den), lad URL-feltet stå tomt, vælg de samme live-indstillinger, og klik på **Oversæt i realtid**. En URL har prioritet, når feltet ikke er tomt.

- **Motor:** MarianMT (offline, standard), Google, DeepL eller Ollama. Talegenkendelse (Whisper) kører lokalt. Offline-modeller har brug for en første download.
- **Forsinkelse:** på en fil i forsinket tilstand, hvor mange sekunders oversættelse der samles, før billedet fortsætter efter en pause (mindst 8 s med stemme, 4 s kun med undertekster). Stopper billedet igen og igen, vokser bufferen med 4 s op til 30 s, og bjælken siger det.
- **Stemmeoverspilning:** eksperimentel Edge-TTS-taleafspilning gennem en anden mpv-instans. Det kræver internetadgang og er adskilt fra batch-stemmekloning.
- **ElevenLabs-stemme:** valgfri, under Avancerede indstillinger > Stemmekloning > **ElevenLabs livestemme**. Indtast din API-nøgle, kontrollér den, vælg en model, der taler målsproget, og en stemme. Den oversatte tekst sendes til ElevenLabs (betales pr. tegn); nøglen bliver i systemets nøglering. Svigter nøglen eller kvoten, fortsætter Edge-TTS. Den åbnes også fra knappen **ElevenLabs…** i realtidsbjælken, hvis linje viser, hvilken stemme eftersynkroniseringen bruger.
  - Gratis ElevenLabs-abonnement (kontrolleret 27. september 2026): via API'et virker kun standardstemmerne (Roger, Sarah, George, River...), med 10.000 tegn om måneden og højst 4 anmodninger ad gangen. Vinduet markerer de stemmer, der kræver et betalt abonnement.
  - Stemmer fra ElevenLabs-biblioteket, klonede stemmer og flere tegn kræver et betalt ElevenLabs-abonnement, købt hos ElevenLabs efter deres egne priser og vilkår ([ElevenLabs pricing](https://elevenlabs.io/pricing)). VideoTranslatorAI forbliver gratis, er ikke tilknyttet ElevenLabs og har ikke brug for det: Edge-TTS er den gratis standardstemme.
  - Modeller til realtid, første lyd efter cirka: Flash v2.5 0,2 s, Turbo v2.5 0,2 s, v3 Conversational 0,4 s. Multilingual v2 (0,9 s) og v3 (1-2 s) lyder fyldigere, men halter efter videoen; Turbo v2 og Flash v2 taler kun engelsk.
  - Når ElevenLabs afviser en replik (nøgle, abonnement, stemme eller model findes ikke, sprog, tegn brugt op, for mange anmodninger), fortæller realtidsbjælken hvorfor, og loggen gemmer ElevenLabs' egen besked.
- **Slå originallyd fra:** tilgængelig både før start og under oversættelse. Det dæmper hele det originale soundtrack, inklusive musik og effekter, men efterlader den oversatte stemme hørbar. Det isolerer ikke den person, der taler i den originale lyd. Slå det fra for at gendanne lydsporet; den nulstilles, når livesessionen slutter. Afspillerens højttalerknap er den generelle mute, ikke denne uafhængige kontrol.
- **Pause og søg:** videoafspillerens kontroller er forbundet til livesessionen; ende-til-ende lydsynkronisering kræver stadig platformspecifikke accepttests.
- **Nuværende begrænsninger:** kalibrering af lydtimingen og godkendelse på Windows mangler stadig. Liveudsendelser, der stadig vokser, understøttes ikke; betegnelsen for live-tilstanden betyder ikke, at en igangværende udsendelse indlæses løbende.

For en gemt dubbet video skal du bruge **Download & Oversæt** / **Start oversættelse** i stedet for forhåndsvisningen i realtid.

### Oversættelsesmotorblokke og VPN

To forskellige blokke kan ske med forskellige rettelser:

| Bloker | Symptom | Fix |
|-------|---------|-----|
| **Download** (yt-dlp) | "Log ind for at bekræfte, at du ikke er en bot", HTTP 429 / 403 | **VPN** / roter IP, eller bliv logget ind på YouTube i din browser (cookies læses automatisk); eller sæt `yt_dlp_cookies_file` i config.json til en cookies.txt eksporteret fra browseren |
| **Oversættelse** (Google gratis slutpunkt) | "Google Translate kunne ikke oversætte... anmodningshastighed begrænset/blokeret" | Brug **MarianMT** (offline) eller **Ollama** (lokalt) - ingen anmodningssatsgrænse. En VPN hjælper også. Batchflowet **falder nu automatisk tilbage til MarianMT**, når Google er blokeret. |

**PO-token (en 403, som hverken VPN eller browserlogin fjerner).** YouTube håndhæver i bølger et GVS Proof-of-Origin-token (PO) for videodataene: siden udtrækkes fint, hvorefter hver stream svarer HTTP 403, uanset klient. Løsningen er en PO-token-udbyder til yt-dlp, `bgutil-ytdlp-pot-provider`: en Docker-container, der lytter på `127.0.0.1:4416`, plus et pip-plugin i det samme Python-miljø, som appen bruger. Når begge kører, viser `yt-dlp -v` linjen `PO Token Providers: bgutil`, og 403-fejlen forsvinder (bekræftet i praksis). To ærlige forbehold. For det første slår den token-blokeringen, ikke den IP-bundne bot-kontrol: på en allerede markeret IP kan browsercookies fra rækken ovenfor stadig være nødvendige. For det andet er udbyderen GPL-3.0-software, som du selv installerer ved kørsel (ligesom JS-runtimen); den følger ikke med denne app. Opsætning, image- og pluginversioner: [yt-dlp PO Token Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide) og udbyderens egen README.

```bash
docker run -d --name bgutil-provider --restart unless-stopped -p 127.0.0.1:4416:4416 brainicism/bgutil-ytdlp-pot-provider
pip install bgutil-ytdlp-pot-provider
```

### Temaer og udseende

Klik på tandhjulsikonet i overskriften for at åbne **Indstillinger**:

- **Tema**: Automatisk (følger OS mørk/lys-tilstand), Graphite (standard), Slate, Light, Neon.
- **Skins**: Dex og Handheld (lommekonsol, pixelskrift, tykke rammer), CRT og CRT Amber (fosforskærm fra 80'erne; videoen får også krumning og scanlinjer via en mpv-shader). Graphite forbliver standard.
- **Accentfarve**: standard pr. tema eller blå, blågrøn, violet, grøn, rav, rosa.
- **Tekststørrelse**: lille, normal, stor, ekstra stor.
- **Interfacesprog**: 26 sprog.

Ændringer gælder med det samme uden genstart og gemmes i konfigurationsfilen (`ui_theme`, `ui_accent`, `ui_scale`, `ui_lang`). **Gendan standardindstillinger** bringer Graphite-temaet tilbage, standardaccenten, den normale tekststørrelse og standardrækkefølgen af ​​indstillingspanelerne.

### Kommandolinje

```bash
python video_translator_gui.py video.mp4 --lang-target en
python -m videotranslator video.mp4 --lang-target en
videotranslatorai video.mp4 --lang-target en
```

**Alle muligheder:**

| CLI mulighed | Beskrivelse | Standard |
|------|-------------|---------|
| `--output` / `-o` | Sti til uddatafil | auto |
| `--output-dir` | Mappe til oversatte filer (et sted, Windows og Linux) | `<videos>/VideoTranslatorAI` |
| `--preflight` | Kør lokal diagnostik og exit uden at oversætte | - |
| `--preflight-lipsync` | Med`--preflight`, kræver Wav2Lip-pakkerne (dlib, facexlib, basicsr) | - |
| `--preflight-player` | Med`--preflight`, kræver den integrerede spiller (python-mpv + libmpv) | - |
| `--model` | Hviskemodel (`tiny`til`large-v3-turbo`) | `small` |
| `--lang-source` | Kildesprog (`auto`for automatisk detektering) | `auto` |
| `--lang-target` | Målsprogskode (f.eks.`it`,`fr`,`de`) | `it` |
| `--voice` | Kant- TTS- stemmenavn | auto |
| `--tts-rate` | TTS-hastighedsjustering (f.eks.`+10%`,`-20%`) | `+0%` |
| `--subs-only` | Generér`.srt`Kun, springe dubbing | - |
| `--no-subs` | Skip`.srt`generation | - |
| `--no-demucs` | Spring stemme/musikseparation over | - |
| `--no-original-audio` | Tilføj ikke kildelyden som et alternativt spor | - |
| `--translation-engine` | `google`,`deepl`,`marian`, eller`llm_ollama` | `google` |
| `--deepl-key` | DeepL Free API- nøgle | - |
| `--ollama-model` | Ollama modelmærke | `qwen3:8b` |
| `--ollama-url` | Ollama daemon URL | `http://localhost:11434` |
| `--ollama-no-slot-aware` | Deaktiver slot-aware prompting (hurtigere, mindre begrænset) | - |
| `--ollama-thinking` | Aktivér Qwen3- tænketilstand (lavere, færre idiom/grammar fejl) | off |
| `--no-document-context` | Deaktivér dokument- niveau- konteksten injiceret i Ollama-prompter | - |
| `--no-cove` | Deaktivér anden adgangskode for Kæde af Verification (Ollama) | - |
| `--diarize` | Aktivér højttalerdiarisering (pyannote) | - |
| `--hf-token` | HuggingFace token til diarization (falder tilbage til config-filen) | - |
| `--lipsync` | Anvend Wav2Lip-læbesynkronisering efter eftersyn (første run downloads ~ 416 MB) | - |
| `--xtts` | Brug Coqui XTTS v2 stemmekloning (~1.8 GB første kørsel) | - |
| `--xtts-speed` | XTTS native hastighedsfaktor (0,5-2,0); automatisk tunet pr. sprogpar, hvis udeladt | auto |
| `--voicebox` | Klon stemmen gennem en kørende Voicebox-server | - |
| `--voicebox-url` | Stemmeboksens adresse | `http://127.0.0.1:17493` |
| `--voicebox-engine` | Stemmekassemotor (`chatterbox`,`qwen`, ...) | `chatterbox` |
| `--hotwords` | Kommaadskilt hotwords to bias Whisper dekodning | - |
| `--hotwords-file` | JSON fil med hotwords (flad liste eller pr-sprog dict) | - |
| `--no-slot-expansion` | Deaktivér smart slot ekspansion / tid lån til stramme segmenter | - |
| `--no-sentence-repair` | Deaktivér smart sætningsbundet reparation | - |
| `--no-whisper-sanity` | Deaktivér post- hviskens sanitetstjek | - |
| `--no-overlap-fade` | Deaktivér overlapningsfade, vend tilbage til hårdt afkortet på TTS-overskridelse | - |
| `--difficulty-override` | Tving sværhedsgraden (`easy`,`medium`,`hard`) | auto |
| `--no-difficulty-profile` | Deaktivér problemprofilorkestratoren (brug MEDIUM) | - |
| `--batch` | Behandle flere filer | - |
| `--extract-audio` | Uddrag lydsporet i stedet for at oversætte | - |
| `--audio-format` | Outputformat til`--extract-audio`(`mp3`/`m4a`/`opus`/`ogg`/`flac`/`wav`) | `mp3` |
| `--audio-bitrate` | Bitrate (kbps) for en lossy`--audio-format`(f.eks. 320) | auto |
| `--instrumental` | Med`--extract-audio`, kun holde instrumental (Demucs) | - |

### integrationstest med rigtige modeller

Standardtestpakken undgår reelle modeldownloads og langt GPU-arbejde. Sådan kører du empiriske tilvalgstjek for den installerede lokale stak:

```bash
VTAI_RUN_HEAVY_SMOKE=1 python -m unittest discover -s tests -p "test_heavy_smoke.py" -v
```

Disse kontroller validerer ægte Wav2Lip-import, Torch CUDA tilgængelighed, Ollama daemon tilgængelighed og faster-Whisper på syntetisk tale. De fejler med vilje eller springer over, når den lokale driver/dæmon/modeltilstand ikke er klar.

**Eksempler:**

```bash
# Oversæt italiensk video til engelsk med lokale MarianMT
# (downloader ~298 MB model ved første brug, derefter helt offline)
python video_translator_gui.py video.mp4 --lang-source it --lang-target en --translation-engine marian

# Oversæt med stemmekloning + identifikation af personer, der taler (diarisering)
python video_translator_gui.py interview.mp4 --lang-target en --diarize --hf-token hf_xxx

# Oversæt med lip sync
python video_translator_gui.py video.mp4 --lang-target en --lipsync

# Kun undertekster (ingen stemmedubbing)
python video_translator_gui.py video.mp4 --lang-target fr --subs-only
```

## Whisper modeller

| Model | Størrelse | Hastighed | Nøjagtighed |
|-------|------|-------|----------|
| tiny | 75 MB | ⚡⚡⚡⚡ | ★☆☆☆ |
| base | 145 MB | ⚡⚡⚡ | ★★☆☆ |
| small | 465 MB | ⚡⚡ | ★★★☆ |
| medium | 1,5 GB | ⚡ | ★★★★ |
| large-v2/v3 | 3 GB | 🐢 | ★★★★★ |
| large-v3-turbo | 1,6 GB | ⚡⚡ | ★★★★½ |

> `large-v3-turbo` er en destilleret version af `large-v3` (4 dekoderlag mod 32) - næsten stor kvalitet ved nogenlunde `medium`-tierhastighed. Anbefalet standard på en moderne GPU, når transskriptionshastighed betyder noget; kvalitetsfald på flersproget materiale er mindre.

> Modeller downloades automatisk ved første brug.

> Usikker på, hvilken model der passer til din pc? Åbn **Modeller til denne pc** i modelindstillingerne: den anbefaler en ud fra din hardware og kan måle den.

## Standalone modul CLI'er

Den modulære pakke afslører fire brugervendte værktøjer, der kan påberåbes direkte uden at starte hele pipelinen:

```bash
# Pre-flight en video for ansigt tilstedeværelse (Wav2Lip ville springe over, hvis fraværende).
python3 -m videotranslator.face_detector path/to/video.mp4
# udgang 0 = ansigt til stede, udgang 1 = intet ansigt

# Analyser en *_metrics.csv produceret af build_dubbed_track.
# Rapporterer P50/P75/P90/P95 af pre_stretch_ratio, hørbarhedsbåndopdeling,
# strækmotorbrug, og top-N værste outliers med deres måltekst.
python3 -m videotranslator.metrics_csv path/to/video_metrics.csv

# Rengør tekst til TTS (omskriver kolon, semikolon, ellipse, bindestreger).
echo "alle 10:30 ho detto: andiamo!" | python3 -m videotranslator.tts_text_sanitizer

# Vurder sværhedsgraden ved stemmedubbing fra en .srt- eller .json-segmentfil, FØR TTS køres.
python3 -m videotranslator.difficulty_detector path/to/video_it.srt --target-lang it --expansion 1.25
```

Hvert værktøj har `-h`/`--help` for alle muligheder. De er selvstændige og genbruger de samme moduler, som pipeline til stemmedubbing er afhængig af, så deres output forbliver i overensstemmelse med kørselstiden.

## Licens

MIT

### Tredjeparts komponenter

Depotkoden er MIT. Installatørerne downloader komponenterne nedenfor fra deres egne kilder på installationstidspunktet; projektet viderefordeler dem ikke.

- **libmpv** (https://github.com/mpv-player/mpv), motoren i den integrerede videoafspiller. Windows: LGPL bygget af zhongfly (https://github.com/zhongfly/mpv-winbuild) prøves først; en fastgjort GPL bygget af shinchiro (https://sourceforge.net/projects/mpv-player-windows/files/libmpv/) er tilbagefaldet. `mpv-runtime\BUILD.txt` registrerer kilden, licensens smag og mpv-commit, og licensteksten sidder ved siden af ​​DLL'en. Linux: distributionspakken (`libmpv2`, `libmpv1`, `mpv-libs` eller `mpv`).
- **FFmpeg** inde i libmpv (LGPL eller GPL, efter libmpv build).
- **python-mpv** (`mpv` på PyPI), GPLv2+ eller LGPLv2.1+.
- **7-Zip `7zr.exe`** 26.03 (LGPL), brugt af Windows-installationsprogrammet til at udpakke libmpv og slettet bagefter.
- **Vulkan loader** (Khronos, MIT og Apache-2.0), downloades kun på Windows, når `vulkan-1.dll` mangler.
- **edge-tts** (LGPLv3), brugt af pipeline til stemmedubbing.
- **MarianMT-modeller** (Helsinki-NLP), downloadet fra Hugging Face Hub ved første brug under deres egne licenser (Apache-2.0 for `opus-mt`-modellerne, CC-BY-4.0 for `opus-mt-tc-big`).
- **Voicebox** (MIT, https://github.com/jamiepine/voicebox), valgfrit, installeres separat af brugeren; motorerne har egne licenser (Chatterbox MIT med et lydvandmærke, TADA-vægte under Llama 3.2 Community License).
- **ElevenLabs** (https://elevenlabs.io), valgfri onlinetjeneste, der bruges med brugerens egen konto og API-nøgle på dens egne vilkår.
- Skrifttyperne **Pixelify Sans** og **VT323** (SIL Open Font License 1.1), som bruges af skins: de eneste tredjepartsfiler i repositoriet, i `assets/fonts` ved siden af licensteksterne.
