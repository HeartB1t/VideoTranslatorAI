# 🎬 Video Translator AI

[anglicky](../../README.md) | [Všechny překlady](README.md)

**Přečtěte si tuto stránku v:** [Bahasa Indonesia](README.id.md) · [Čeština](README.cs.md) · [Dansk](README.da.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Magyar](README.hu.md) · [Nederlands](README.nl.md) · [Norsk](README.no.md) · [Polski](README.pl.md) · [Português](README.pt.md) · [Română](README.ro.md) · [Suomi](README.fi.md) · [Svenska](README.sv.md) · [Tiếng Việt](README.vi.md) · [Türkçe](README.tr.md) · [Ελληνικά](README.el.md) · [Русский](README.ru.md) · [Українська](README.uk.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

[![tests](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml/badge.svg)](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml)

Nástroj pro dabování videí pomocí umělé inteligence, který automaticky přepisuje, překládá a dabuje videa do 26 jazyků. Nabízí místní zpracování a ve výchozím nastavení nevyžaduje klíče API. Rozpoznávání řeči Whisper běží lokálně; Edge-TTS, Google Translate a DeepL vyžadují připojení k internetu. Volitelné funkce (DeepL, rozlišení mluvčích) mohou vyžadovat klíč API nebo přístupový token.

![Hlavní okno aplikace Video Translator AI: přehrávač videa a panely překladu](../../assets/screenshot.png)

> **v2.0** - modulární balíček, místní překlad přes Ollama, řízení pomocí profilů kvality, metadata pro instalaci balíčku Python a volitelné integrační testy se skutečnými modely. Úplný seznam změn naleznete v [přehledu vydání na GitHubu](https://github.com/HeartB1t/VideoTranslatorAI/releases) a historii commitů.

> **v2.1.0** - vylepšený instalátor pro Windows (běhové prostředí Microsoft Visual C++, přehledný instalační protokol, automatická aktualizace z GitHub Releases), přehlednější protokoly (jeden postupující ukazatel průběhu na stahování), softwarové dekódování videa na počítačích bez GPU a výše umístěná tlačítka ovládání přehrávání. Viz [přehled vydání na GitHubu](https://github.com/HeartB1t/VideoTranslatorAI/releases).

## Jak to funguje

1. **Přepis** - [faster-Whisper](https://github.com/SYSTRAN/faster-whisper) přepisuje zvuk (urychlený GPU)
2. **Oddělení hlasu a hudby** - [Demucs](https://github.com/facebookresearch/demucs) izoluje vokály od hudby na pozadí
3. **Překlad** - MarianMT (místní, offline), Google Translate, DeepL Free nebo **Ollama LLM** (Qwen3, stručné překlady pro sloty)
4. **identifikace mluvících lidí (diarizace)** *(volitelné)* - [pyannote-audio](https://github.com/pyannote/pyannote-audio) identifikuje, kdo mluví v každém segmentu
5. **Dabing** - [Edge-TTS](https://github.com/rany2/edge-tts) (více než 400 hlasů) nebo [Coqui XTTS v2](https://github.com/coqui-ai/TTS) (klonování hlasu pro každého mluvčího)
6. **Míchání** - dabovaný hlas smíchaný s původní hudbou na pozadí
7. **Normalizace** - finální zvuk normalizován na -23 LUFS (vysílací standard EBU R128)
8. **Synchronizace rtů** *(volitelné)* - [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) synchronizuje pohyby úst s dabovaným zvukem

## Vlastnosti

- 🖥️ Tématické GUI (Tkinter) - není potřeba žádný příkazový řádek; Motivy Graphite, Slate, Light a Neon, zvýrazňující barvy, velikost textu a panely nastavení, které můžete změnit přetažením
- 🕹️ **Vzhledy** - hravé styly v nastavení: Dex a Handheld připomínají kapesní herní konzoli (pixelové písmo, silné rámečky), CRT a CRT Amber fosforový monitor z 80. let, se zakřivením a řádkováním i na videu
- 🔊 **Poslechněte si před výběrem** - ikona reproduktoru vedle hlasu přehraje ukázkovou větu v cílovém jazyce (Edge-TTS) nebo bezplatnou ukázku hlasu ElevenLabs
- 🌍 **26 cílových jazyků** s více hlasy na jazyk
- 🌐 **UI ve 26 jazycích** - samotné rozhraní se přizpůsobí vašemu jazyku
- 🎬 **Podpora YouTube a URL** - vložte jakýkoli odkaz na YouTube a překládejte přímo (využívá yt-dlp)
- ▶️ **Integrovaný přehrávač videa** (libmpv/mpv) - barevně odlišené ovládání přehrávání, seznam skladeb, porovnání původního a dabovaného zvuku A/B, přepínání titulků, snímek obrazovky, celá obrazovka a otevření složky
- ⏱️ **Překlad v reálném čase** - sledujte místní soubor nebo odkaz na video na vyžádání s přeloženými titulky a posuvníkem zpoždění; enginy MarianMT / Google / DeepL / Ollama. Dabing používá Edge-TTS nebo volitelně hlasy ElevenLabs přes druhou instanci mpv; překrývající se věty počkají, zrychlí nebo se ztlumí. Probíhající živá vysílání zatím podporována nejsou.
- 🎵 Oddělení hlasu a hudby pomocí Demucs (zachovává hudbu na pozadí)
- 🔇 **Vypnout původní zvuk**, které je k dispozici před a během živého překladu, ztiší zvukovou stopu videa a zároveň zachová přeložený hlas slyšitelný. Vypnutím obnovíte původní zvuk; po skončení živé relace se resetuje.
- 🧠 **MarianMT** - plně místní, offline neurální překlad (Helsinki-NLP, žádné limity počtu požadavků, žádný klíč API)
- 🤖 **Překlad Ollama LLM** *(novinka ve v2.0)* - místní LLM (Qwen3, Llama, Mistral) produkující stručné překlady s podporou slotu pro přirozený hlasový dabing, autodetekce/instalace/spuštění/stažení modelu při prvním použití
- 🎙️ **Klonování hlasu** - Coqui XTTS v2 klonuje osobu, která mluví hlasem původního zvuku v cílovém jazyce (~1,8 GB model), s adaptivní rychlostí na segmenty a opakovaným pokusem o halucinace
- 👥 **identifikace mluvících lidí (diarizace)** - pyannote-audio 3.1 identifikuje více mluvících lidí; XTTS klonuje každý hlas zvlášť
- 💋 **Lip Sync** - Wav2Lip GAN synchronizuje pohyby úst s dabovaným zvukem (~416 MB model)
- 🔊 **Normalizace zvuku** - automatická normalizace hlasitosti -23 LUFS (EBU R128)
- ✏️ Editor titulků - zkontrolujte a opravte titulky před hlasovým dabingem
- 📦 Dávkové zpracování - překládejte více videí nebo adres URL najednou
- ⚡ Akcelerace GPU přes CUDA (automaticky přejde zpět na CPU)
- 📄 Volitelný export titulků `.srt`
- 🔁 **DeepL Free** překladatelský modul (volitelný - 500 000 znaků/měsíc, vyžaduje bezplatný klíč API)
- 🔧 **Automatická instalace** - chybějící balíčky Pythonu a ffmpeg se nainstalují automaticky při prvním spuštění
- 🧮 **Modely pro tento počítač** - zjistí procesor, RAM, GPU, VRAM a volné místo na disku, doporučí modely rozpoznávání řeči, překladu a hlasu podle rychlosti, vyváženosti nebo kvality, stáhne a ověří modely Whisper a změří je na vašem vlastním videu
- 🗣️ **Hlasy ElevenLabs** *(volitelné, online, placené)* - přirozené vícejazyčné hlasy pro živý dabing s vaším vlastním klíčem API; když selže klíč nebo kvóta, převezme to Edge-TTS
- 🧬 **Klonování hlasu přes Voicebox** *(volitelné)* - klonuje hlas mluvčího přes samostatný místní server [Voicebox](https://github.com/jamiepine/voicebox); když neběží, video použije Edge-TTS

## Podporované jazyky

arabština, čínština, čeština, dánština, holandština, angličtina, finština, francouzština, němčina, řečtina, hindština, maďarština, indonéština, italština, japonština, korejština, norština, polština, portugalština, rumunština, ruština, španělština, švédština, turečtina, ukrajinština, vietnamština

## Hlasový katalog

Hlasový katalog Edge-TTS je definován v `LANGUAGES` v horní části `video_translator_gui.py`. Tento slovník je zdrojem pravdy pro názvy cílových jazyků, hlasové přepínače GUI a nouzový hlas CLI, když je vynechán `--voice`.

Claude/poznámky k údržbě projektu odrážejí toto umístění v `CLAUDE.md` pod **Voice Catalog Source Of Truth**, takže budoucí kódoví agenti vědí, kde aktualizovat hlasy a kam uživatele README nasměruje.

## Překladové motory

| Motor | Nastavení | Limity | Kvalita |
|--------|-------|--------|---------|
| **Google Translate** *(výchozí)* | žádný | Neoficiální škrábání - může být u velkých videí omezeno | ★★★★ |
| **MarianMT** | Žádné - stažení ~298 MB na jazykový pár při prvním použití | Žádné - po stažení zcela offline | ★★★★ |
| **DeepL Free** | Bezplatný klíč API na [deepl.com](https://www.deepl.com/pro-api) | 500 tisíc znaků/měsíc | ★★★★★ |
| **Ollama LLM** *(doporučeno pro hlasový dabing - novinka ve verzi 2.0)* | Automaticky nainstalováno při prvním použití (~1 GB Ollama + 5 GB model) | Žádné - plně místní | ★★★★★ |

> **MarianMT** používá modely [Helsinki-NLP/opus-mt](https://huggingface.co/Helsinki-NLP) uložené v místní mezipaměti po prvním stažení. Vyžaduje explicitní zdrojový jazyk (automatická detekce není podporována - vyberte zdrojový jazyk ručně). Požadované balíčky Python (`sacremoses`, `sentencepiece`) se nainstalují automaticky při prvním výběru, pokud chybí.

> **Ollama LLM** *(novinka ve v2.0)* je doporučeným nástrojem pro dabing hlasu, protože vytváří překlady s vědomím cílového časového úseku. Tam, kde MarianMT překládá doslovně a produkuje italštinu / španělštinu / francouzštinu ~ o 25 % déle než angličtinu (vynucuje slyšitelnou kompresi zvuku na TTS), je LLM vybídnuta, aby udržovala každý segment stručný a přirozený pro mluvený projev, přičemž dosahuje typického poměru znaků 0,85-0,95 oproti zdroji. Výchozí model je `qwen3:8b` (5,2 GB na disku, ~6 GB VRAM); `qwen3:4b-instruct` (~3 GB) je lehčí varianta, `qwen3:14b` ta kvalitnější. Potrubí automaticky detekuje binární soubor Ollama, automaticky jej nainstaluje prostřednictvím oficiálního instalátoru při prvním použití (s vyskakovacím oknem souhlasu), spustí démona a stáhne vybraný model - není potřeba žádné ruční nastavení. Pokud něco chybí, automaticky se přepne na Google Translate.

## Klonování hlasu (XTTS v2)

Když je tato možnost povolena, aplikace extrahuje hlas mluvčího z původního videa a použije jej jako referenci ke klonování hlasu do cílového jazyka.

- Podporované jazyky: AR, ZH, CS, DE, EN, ES, FR, HI, HU, IT, JA, KO, NL, PL, PT, RU, TR (17/26)
- U zbývajících 9 jazyků se Edge-TTS používá automaticky jako záložní
- Model (~1,8 GB) stažen automaticky při prvním použití do `~/.local/share/tts/`
- **Reference filtrovaná VAD** (v1.4): 10-15 s nepřetržité řeči vybrané z původního zvuku prostřednictvím [silero-vad](https://github.com/snakers4/silero-vad) pro lepší kvalitu klonování hlasu
- **Rychlost generování** konfigurovatelná (`xtts_speed`, výchozí `1.25`): vyšší hodnoty snižují artefakty komprese zvuku po zpracování, když je přeložený text delší než zdrojový slot. Ladění přes `~/.config/videotranslatorai/config.json` nebo CLI `--xtts-speed`
- Běží na CUDA nebo CPU

## identifikace mluvících lidí (diarizace) (pyannote-audio)

Když je tato možnost povolena, aplikace identifikuje, kdo v každém segmentu mluví. V kombinaci s klonováním hlasu je hlas každého mluvčího klonován samostatně - ideální pro rozhovory, podcasty a videa pro více osob.

- Vyžaduje bezplatný [HuggingFace token](https://huggingface.co/settings/tokens) (jednorázová registrace)
- **Token uložený bezpečně** (v1.4) prostřednictvím svazku klíčů OS: Windows Credential Manager, macOS Keychain, Linux Secret Service. Automatická migrace z předchozího úložiště JSON ve formátu prostého textu
- Po prvním stažení funguje plně offline
- Model: `pyannote/speaker-diarization-3.1`

## Lip Sync (Wav2Lip)

Když je tato možnost povolena, aplikace použije Wav2Lip GAN k synchronizaci pohybů úst subjektu s dabovaným zvukem - zdá se, že osoba mluví přeloženým jazykem.

- Model (~416 MB) a repo klonovány automaticky při prvním použití do `~/.local/share/wav2lip/`
- Běží na CUDA (doporučeno) nebo CPU
- Výrazně prodlužuje dobu zpracování
- Funguje nejlépe u videí s jedním, jasně viditelným obličejem

## Modely pro tento počítač

Pokročilá nastavení > Model > **Modely pro tento počítač** otevře okno, které přečte hardware (procesor, RAM, GPU a použitelnou VRAM, volné místo na disku), nic nemění a pro každou fázi doporučí jeden model: rozpoznávání řeči pro soubory a živě, překlad a hlas.

- Zvolte **Rychlost**, **Vyvážené** nebo **Kvalita**: každé doporučení uvádí své důvody.
- Všechny ostatní možnosti zůstávají volitelné a jsou pro tento počítač ohodnocené: vejde se, na hraně, příliš velký, málo místa na disku nebo online služba.
- **Stáhnout** získá chybějící model Whisper s průběhem a tlačítkem Zrušit a ověří každý soubor kontrolními součty Hugging Face; před stisknutím se nic nestahuje.
- **Test výkonu** změří zvolený model na načteném videu (načtení, první věta, rychlost); zvuk nikdy neopustí počítač.
- **Použít** nastaví modely; **Obnovit předchozí** vrátí dřívější volbu. Grafiky NVIDIA se používají přes CUDA; grafiky AMD (ROCm) a Apple se zobrazí, ale řečové modely tam běží na procesoru.

## Voicebox (klonování hlasu místním serverem)

[Voicebox](https://github.com/jamiepine/voicebox) (MIT) je samostatný program, který klonuje hlasy. Nainstalujte ho a spusťte sami; tato aplikace volá jen jeho místní API a nikdy ho neinstaluje.

- Pokročilá nastavení > Hlasové klonování > **Voicebox**: nastavte adresu (výchozí `http://127.0.0.1:17493`), engine (výchozí `chatterbox`) a stiskněte **Ověřit**.
- Pro každé video se z čisté ukázky mluvčího naklonuje dočasný hlas (jeden na mluvčího při rozlišení mluvčích) a potom se smaže.
- Přijata je jen adresa na tomto počítači, protože API Voiceboxu nemá ověřování.
- Když Voicebox neodpovídá nebo nepodporuje cílový jazyk, video se nadabuje přes Edge-TTS.

## Extrakce zvuku

Získejte zvuk z místního souboru nebo z URL místo jeho překladu. Vyberte formát (MP3, M4A, Opus, OGG, FLAC nebo WAV) a u ztrátových formátů datový tok. Režim pouze instrumentální odstraní hlas pomocí Demucs a ponechá jen hudbu.

Z příkazové řádky:

```bash
python video_translator_gui.py video.mp4 --extract-audio --audio-format mp3 --audio-bitrate 320
python video_translator_gui.py video.mp4 --extract-audio --instrumental --audio-format flac
```

V grafickém rozhraní jsou ovládací prvky extrakce zvuku na kartě Vstup: vyberte formát a datový tok, zapněte volbu pouze instrumentální pro zachování jen hudby a stiskněte Extrahovat.

## Požadavky

- Python 3.10+ (instalační program Windows automaticky poskytuje verzi 3.11.9)
- Windows 10/11 (x64), Linux nebo macOS
- **Důrazně doporučujeme GPU NVIDIA** - viz tabulka GPU níže
- 20 GB volného místa na disku pro plnou instalaci (PyTorch CUDA, Whisper large-v3, XTTS, Wav2Lip)

> **ffmpeg a všechny balíčky Pythonu se nainstalují automaticky** při prvním spuštění, pokud chybí. Není potřeba žádné ruční nastavení.

**Volitelná systémová závislost** - `rubberband-cli` (Linux: `sudo apt install rubberband-cli`, macOS: `brew install rubberband`). Když je nainstalován, používá se k natahování času se zachováním výšky tónu v pásmu kvality řízeného profilem (výchozí 1,15-1,50, až 1,65 pro tvrdý obsah), čímž se odstraní zbytkový efekt "chipmunk" na klonovaných hlasech XTTS. Potrubí běží beze změny (automatický přechod na ffmpeg `atempo`). Kvalitní profily nyní preferují extra krátké opakování překladu před extrémním zrychlením zvuku.

### podpora GPU

Pipeline využívá pět GPU akcelerovaných komponent (faster-whisper, Demucs, XTTS, Wav2Lip, pyannote). Pokrytí GPU není u různých dodavatelů jednotné:

| GPU | Windows | Linux | Poznámky |
|-----|---------|-------|-------|
| **NVIDIA** (RTX 20xx nebo novější, ovladač CUDA 12.4) | ✅ plné zrychlení | ✅ plné zrychlení | **Doporučeno.** Všech 5 komponent běží na GPU. |
| **AMD** (Radeon) | ⚠️ neúplné (DirectML nepodporuje XTTS a faster-whisper) | ⚠️ částečné (ROCm funguje pro Demucs/XTTS/pyannote, ale faster-whisper podporuje pouze CUDA) | Funguje, ale přepis Whisper zůstává na CPU a dominuje celkovému času. |
| **Intel Arc** | ⚠️ nezralá podpora PyTorch XPU | ⚠️ stejně | Netestováno. |
| **Žádné (pouze CPU)** | ✅ funguje | ✅ funguje | Očekávejte **10-20× pomalejší** než v reálném čase. Přepis 5minutového klipu může trvat déle než 50 minut, než se přepíše pomocí Whisper large-v3. |

**Doporučená NVIDIA VRAM:**

| VRAM | Typické grafické karty | Zkušenosti |
|------|---------------|-----------|
| 6 GB | GTX 1660, RTX 2060 | Použitelné, nelze spustit XTTS + Wav2Lip současně |
| 8 GB | RTX 3060 Ti, 4060 | Plný kanál, žádná marže |
| **12 GB+** | **RTX 3060 12GB, 4070, 4080** | **Doporučeno - pohodlné** |
| 24 GB | RTX 3090, 4090 | Volná kapacita pro velké dávky |

## Instalace

### Windows

Krok za krokem, bez nutnosti příkazové řádky. Otestováno na čistém počítači s Windows 11.

1. **Stáhněte** projekt: zelené tlačítko **Kód** → **Stáhnout ZIP**, nebo nejnovější zip z [přehledu vydání na GitHubu](https://github.com/HeartB1t/VideoTranslatorAI/releases). Rozbalte jej do libovolné složky, například na plochu.
2. **Instalace**: klikněte pravým tlačítkem na `setup_windows.bat` → **Spustit jako správce** → stiskněte `1` (Install). Pokud SmartScreen zobrazí "Windows chránil váš počítač", klikněte na **Další informace** → **Přesto spustit**: skript je čistý text, můžete jej otevřít v Poznámkovém bloku.
3. **Počkejte**: na čistém počítači s rychlým připojením to trvá zhruba 15 minut a zabere 8 GB místa na disku. Instalátor v tomto pořadí stáhne a nastaví:
   - Python 3.11 (v rámci celého systému) a běhové prostředí Microsoft Visual C++, pokud chybí
   - balíčky Pythonu: PyTorch (CUDA 12.4 s grafickou kartou NVIDIA, jinak verze pro CPU), faster-whisper, Demucs, coqui-tts, pyannote a sadu nástrojů Wav2Lip
   - Git for Windows (pro Wav2Lip), ffmpeg a integrovaný přehrávač videa (libmpv v `mpv-runtime`; volitelné, vše ostatní funguje i bez něj)
   - **zástupce na ploše** pro každý účet Windows na počítači a složku v **nabídce Start** s aplikací a položkou **Aktualizovat Video Translator AI**
4. **Spusťte** ji ze zástupce na ploše nebo z nabídky Start. Bez GPU NVIDIA aplikace funguje na CPU, jen pomaleji: zvolte menší model Whisper.

> Vše je nainstalováno v celém systému pod `%ProgramFiles%\VideoTranslatorAI`, takže každý uživatel Windows na počítači najde zástupce připraveného. Každé spuštění `setup_windows.bat` zapíše protokol do `%USERPROFILE%\VideoTranslatorAI-setup.log`: přiložte jej, když hlásíte problém. Pokud instalátor skončí hláškou **INSTALACE NEDOKONČENA**, spusťte jej znovu a zvolte `[2] Repair / Update`. Nástroje VS C++ Build Tools nejsou vyžadovány: udržovaná vidlice `coqui-tts` poskytuje předkompilované balíčky.

### Linux / macOS

```bash
# Je potřeba Python 3.11 až 3.13 (PyTorch zatím nemá balíčky pro 3.14): v distribuci, kde je python3 verze 3.14, použijte v příkazech níže python3.13
# Klonujte repo
git clone https://github.com/HeartB1t/VideoTranslatorAI.git
cd VideoTranslatorAI

# Volitelné: nainstalujte testovaný zásobník NVIDIA CUDA 12.4 PyTorch dopředu
pip install --break-system-packages --index-url https://download.pytorch.org/whl/cu124 -r requirements/gpu-cu124.txt

# Volitelné: předinstalujte všechny balíčky běhového prostředí Pythonu namísto ponechání GUI
# nainstalovat chybějící balíčky při prvním spuštění
pip install --break-system-packages -r requirements.txt

# Volitelné: integrovaný přehrávač videa (libmpv z distribuce, python-mpv z PyPI)
sudo apt install libmpv2        # Fedora: mpv-libs, Arch: mpv, openSUSE: libmpv2
pip install --break-system-packages -r requirements/player.txt

# Volitelné: nainstalujte projekt jako upravitelný balíček Pythonu
pip install --break-system-packages --no-deps -e .

# Spustit ze zdroje
python video_translator_gui.py

# Nebo po instalaci upravitelného/balíčku
videotranslatorai
videotranslatorai --preflight
```

> Pro spuštění ze zdrojového kódu musí být Python, Tkinter a pip již nainstalované. Automatická instalace závislostí probíhá v grafickém rozhraní; CLI hlásí chybějící závislosti.

> Při prvním spuštění GUI detekuje všechny chybějící balíčky (faster-whisper, Demucs, Edge-TTS atd.) a automaticky je nainstaluje, přičemž výstup streamuje do okna protokolu. ffmpeg se také instaluje automaticky přes `apt-get` / `dnf` / `pacman` (Linux) nebo stahuje z GitHubu (Windows). Spuštěna s Pythonem, který PyTorch nepodporuje, aplikace se sama restartuje s podporovaným Pythonem nalezeným v počítači.

> V záhlaví je odznak **Hráč**. Když chybí libmpv nebo python-mpv, v levém podokně je napsáno, co chybí, a nabízí se **Instalovat přehrávač**: v Linuxu používá správce balíčků přes pkexec (pak `sudo -n`) a zobrazuje ruční příkaz, když nefunguje ani jeden; ve Windows se zeptá před stažením libmpv pro aktuálního uživatele (asi 32 MB).

### Profily požadavků

Ponechte `requirements/` vedle souborů `requirements.txt` a `setup_windows.bat`. Tyto profily jsou nutné pro instalaci a opravu. Soubor `requirements.txt` v kořenové složce zahrnuje všechny běhové profily; `requirements/dev.txt` slouží pouze pro vývoj a testy.

| Soubor | Účel |
|------|---------|
| `requirements.txt` | Plná, zpětně kompatibilní instalace runtime. |
| `requirements/core.txt` | Výchozí balíčky potrubí používané GUI/CLI. |
| `requirements/optional.txt` | XTTS, tokenizéry MarianMT, diarizace, VAD, klíčenka. |
| `requirements/wav2lip.txt` | Runtime Wav2Lip a zásobník detekce obličejů (`new-basicsr`, `facexlib`, `dlib`). |
| `requirements/gpu-cu124.txt` | Stoh PyTorch testován s koly NVIDIA CUDA 12.4. |
| `requirements/player.txt` | Integrovaný přehrávač videa: python-mpv (potřebuje libmpv ze systému nebo z instalačního programu Windows). |
| `requirements/dev.txt` | Odlehčené závislosti používané testy CI/jednotka. |

## Aktualizace

### Windows

Nabídka Start → **Video Translator AI** → **Aktualizovat Video Translator AI** (vyžádá si oprávnění správce), nebo spusťte `setup_windows.bat` jako správce a zvolte `[2] Repair / Update`. Instalátor zkontroluje [přehled vydání na GitHubu](https://github.com/HeartB1t/VideoTranslatorAI/releases): pokud existuje novější verze, stáhne ji, ověří její kontrolní součet SHA256 a nainstaluje ji; jinak opraví aktuální soubory. Vaše nastavení, uložené klíče, stažené modely a přeložená videa zůstanou zachovány. Bez připojení k internetu se aktualizace přeskočí a pokračuje se opravou.

### Linux / macOS

```bash
cd VideoTranslatorAI
git pull
pip install --break-system-packages -r requirements.txt
```

## Odinstalovat

### Windows

Spusťte `setup_windows.bat` (klikněte pravým tlačítkem → **Spustit jako správce**) a z nabídky vyberte `[3] Uninstall`. K dispozici jsou tři dílčí režimy odinstalace:

| Režim | Je vyžadován administrátor | Rozsah |
|------|----------------|-------|
| **[1] Úplné odinstalování - jedním kliknutím** | ✅ | Odebere složku aplikace, zástupce na ploše a položky v nabídce Start, ffmpeg z PATH počítače, mezipaměť HF modelu každého uživatele (Whisper/XTTS) a konfiguraci (`HF token`) a všechny balíčky Python AI nainstalované instalačním programem. Na konci se také zeptá (opt-in), zda má tiše odinstalovat **Python 3.11** a **Git for Windows** prostřednictvím jejich řetězců tichého odinstalování v registru. Odinstalace Pythonu 3.11 odstraní také balíčky, které pro něj pip nainstaloval do složky aktuálního uživatele (`%APPDATA%\Python\Python311`), pokud nezůstane nainstalován jiný Python 3.11. |
| **[2] Pouze aktuální uživatel** | ❌ | Odebere pouze konfiguraci VTAI běžícího uživatele, mezipaměť HF/XTTS a starší instalaci pro uživatele. **Instalaci celého systému ponechá nedotčenou**, takže ostatní účty Windows v počítači mohou aplikaci nadále používat. |
| **[3] Vlastní - podrobné** | ✅ pro systémové položky, ❌ pro uživatelské položky | Výzva Y/N pro každou kategorii: složka aplikace, zástupce, systémová proměnná PATH, starší instalace jednotlivých uživatelů, jejich konfigurace a mezipaměti, poté skupiny balíčků Pythonu (TTS, PyTorch, Whisper+ctranslate2, Demucs, závislosti Wav2Lip, pyannote a pomocné nástroje pipeline) a nakonec volitelně Python 3.11 a Git. |

Každý režim odstraní také to, co program ukládá pro uživatele: konfiguraci a denní protokoly (`%APPDATA%\VideoTranslatorAI`), data programu s běhovými prostředími přehrávače, JavaScriptu a Wav2Lip (`%LOCALAPPDATA%\VideoTranslatorAI`), dočasné soubory reálného času (`%TEMP%\VideoTranslatorAI`), modely MarianMT a uložené klíče (token HF, ElevenLabs) ze Správce pověření Windows. Klíče patří jednotlivým účtům Windows: každý účet odstraní své pomocí `[2]`.

**Nikdy se automaticky neodstraňuje:** Nástroje pro sestavení Visual Studio C++ (pokud existují ze starších běhů) a běhové prostředí Microsoft Visual C++, které sdílejí i jiné programy. Chcete-li je v případě potřeby ručně odebrat, použijte *Aplikace a funkce* v Nastavení systému Windows. Instalační protokol `%USERPROFILE%\VideoTranslatorAI-setup.log` se záměrně ponechává.

### Linux / macOS

Žádný vyhrazený odinstalační program - odstraňte ručně:

```bash
# Balíčky Pythonu nainstalované automatickým instalačním programem GUI
pip uninstall -y faster-whisper demucs soundfile edge-tts deep-translator pydub \
    yt-dlp pyloudnorm sentencepiece sacremoses pyannote.audio torchcodec \
    coqui-tts transformers torch torchaudio torchvision new-basicsr basicsr facexlib dlib ctranslate2 mpv

# Mezipaměti uživatelských dat a modelů
rm -rf ~/.cache/huggingface/hub/models--*whisper*
rm -rf ~/.cache/huggingface/hub/models--*XTTS* ~/.cache/huggingface/hub/models--*coqui*
rm -rf ~/.cache/huggingface/hub/models--*pyannote*
rm -rf ~/.local/share/tts ~/.local/share/wav2lip ~/.cache/wav2lip
rm -rf ~/.config/videotranslatorai          # config (témata, pořadí panelů, nastavení)
rm -rf ~/.local/share/fonts/VideoTranslatorAI   # písma vzhledů
rm -rf ~/.cache/huggingface/hub/models--Helsinki-NLP--opus-mt*   # překladové modely MarianMT
rm -rf ~/.local/share/VideoTranslatorAI                          # data programu (běhové prostředí JavaScriptu pro yt-dlp)
rm -rf "${TMPDIR:-/tmp}/VideoTranslatorAI"                       # dočasné soubory reálného času
# uložené klíče (token HF, ElevenLabs)
python3 -c "import keyring; [keyring.delete_password('VideoTranslatorAI', u) for u in ('hf_token', 'elevenlabs_api_key') if keyring.get_password('VideoTranslatorAI', u)]"
rm -f  ~/.videotranslatorai_config.json     # starší konfigurace verzí <= 1.9, pokud existuje
```

## Využití

### Diagnostika

```bash
python video_translator_gui.py --preflight
python video_translator_gui.py --preflight --preflight-lipsync
python video_translator_gui.py --preflight --preflight-player
python -m videotranslator --preflight
```

Spouští diagnostiku místního prostředí bez spuštění překladu nebo instalace čehokoli. `--preflight-lipsync` zachází s balíčky obličejů Wav2Lip podle potřeby, což je užitečné před povolením **Synchronizace rtů**. GUI zobrazí stejnou základní kontrolu z tlačítka **Diagnostika** na panelu protokolu. `--preflight-player` zpracovává integrovaný videopřehrávač (python-mpv a načítatelný libmpv) podle potřeby. `python -m videotranslator.libmpv_runtime check` testuje samotný libmpv (výstup 0 připraven, 2 nedostupné).

**Soubor protokolu:** vše, co ukazuje panel protokolu (každé kliknutí a volba, výsledky, kroky zpracování, chyby s podrobnostmi), se ukládá také do `logs/videotranslator.log` vedle konfigurace: `~/.config/videotranslatorai/logs/` v Linuxu, `%APPDATA%\VideoTranslatorAI\logs\` ve Windows. Jeden soubor za den, uchovává se posledních 7 dní; cestu ukáže tlačítko **Diagnostika**. Připojte ho při hlášení problému. Klíče API ani text zadaný do polí se nikdy nezapisují. Každý řádek ukazuje čas, úroveň (info, varování, chyba, v jazyce rozhraní, varování a chyby jsou v panelu barevně) a oblast, například [ui] pro kliknutí, [job] pro překlady, [live] pro reálný čas; při každém spuštění se zapíše záhlaví s verzí, systémem, GPU a nastavením.

### GUI

```bash
python video_translator_gui.py
```

**Rozvržení:** nastavení dávkového překladu jsou zobrazena ve sloupci napravo jako hromada panelů nastavení: **Vstup**, **Překlad**, **Profil pracovního postupu**, **Start** a skládací pokročilé sekce (model, překladový modul, zvuk, klonování hlasu, synchronizace rtů, diarizace, možnosti, klíčová slova). Velká oblast vlevo je **integrovaný videopřehrávač** (přenos, seznam skladeb, A/B originál vs. dabovaný zvuk, titulky, snímek, celá obrazovka) s lištou **překlad v reálném čase** pod ním. Přetažením karty za její název nebo za **≡** úchyt ji posunete ve sloupci nahoru nebo dolů; objednávka je uložena (`ui_panel_order`) a obnovena při příštím spuštění. Panel protokolu ve spodní části lze skrýt pomocí **Skrýt protokol**. Při spuštění se okno otevře se středem na aktuálním monitoru (ten pod ukazatelem) a maximalizované, takže se chová dobře v nastavení s více monitory.

**Ovládací prvky přehrávače videa:** Ikony používají konzistentní funkční barvy v každém motivu, nezávisle na zvolené zvýrazňující barvě:

| Ovládání | Barva |
|---------|--------|
| Přehrát video | Zelená |
| Pozastavit (nahrazuje přehrávání během přehrávání) | Amber |
| Zastavit přehrávání | Korálově červená |
| Předchozí / zpět 10 s / vpřed 10 s / další | Modrá |
| Snímek | Fialová |
| Otevřete složku | Zlato |

Vznášení přidá jemné tónované pozadí. Nedostupné ovládací prvky jsou neutrální; navigace v seznamu skladeb zůstane použitelná i po zastavení. Popisky nástrojů a indikátory zaměření klávesnice zůstávají k dispozici, takže barva není jediným způsobem, jak identifikovat akce.

**Z místních souborů:**
1. Kliknutím na **Přidat** vyberte jeden nebo více souborů videa
2. Vyberte zdrojový a cílový jazyk
3. Otevřete sekci **Model** a vyberte model Whisper (`small` představuje dobrý poměr rychlosti/přesnosti)
4. Vyberte hlas a v případě potřeby upravte rychlost TTS
5. *(Volitelné)* V **Překladovém modulu** vyberte **Google** (výchozí), **MarianMT** (místní/offline), **DeepL Free** nebo **Ollama LLM** (místní, doporučeno pro hlasový dabing)
6. *(Volitelné)* Povolit **Klonování hlasu** (XTTS v2) a/nebo **identifikace mluvících lidí (diarizace)**
7. *(Volitelné)* Povolit **Synchronizaci rtů** (Wav2Lip)
8. Klikněte na **Spustit překlad**

**Z YouTube (nebo jakéhokoli podporovaného webu):**
1. Vložte jednu nebo více adres URL do pole **URL** (jedna na řádek)
2. Nakonfigurujte jazyk, model a hlas jako obvykle
3. Klikněte na **⬇ Stáhnout a přeložit**

> yt-dlp podporuje YouTube, Vimeo, Twitter/X, TikTok a [1000+ dalších webů](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md).

> ⚠️ **Oznámení o spravedlivém použití:** Stahování videí přes yt-dlp je platformami jako YouTube považováno za automatický přístup a může porušovat jejich smluvní podmínky. Silné nebo opakované používání ze stejné IP adresy může mít za následek dočasné blokování (chyby HTTP 429 / požadované přihlášení). Pokud dojde k selhání stahování, použijte VPN nebo otočte svou IP. Tento nástroj je určen pouze pro osobní, nekomerční použití. Redistribuce přeloženého obsahu může porušovat autorská práva - vždy respektujte práva původního tvůrce. Chyba 403, která přetrvává i s VPN a přihlášením v prohlížeči, je obvykle PO token: viz poznámku pod tabulkou řešení problémů níže.

### Překlad v reálném čase (titulky a experimentální dabing)

Sledujte místní soubor nebo vyřešený odkaz na video na vyžádání s přeloženými titulky a volitelným mluveným překladem. Použijte lištu pod přehrávačem:

**Z odkazu:**

1. Vložte odkaz do pole **URL**
2. Nastavte zdrojový a cílový jazyk, vyberte hlas a upravte posuvník **Zpoždění**
3. Vyberte **Dabovaný hlas** a/nebo **Titulky**
4. Chcete-li slyšet pouze přeložený hlas, před zahájením vyberte **Vypnout původní zvuk** (v italštině: **Silenzia originale**, vedle zaškrtávacího políčka titulků)
5. Klikněte na **Přeložit v reálném čase** - odkaz je vyřešen a překlad se spustí

**Z načteného souboru:** načtěte video do přehrávače (Vstup -> Přidat, poté jej vyberte), ponechte pole URL prázdné, zvolte stejná nastavení živého vysílání a klikněte na **Přeložit v reálném čase**. Adresa URL má prioritu, pokud pole není prázdné.

- **Engine:** MarianMT (offline, výchozí), Google, DeepL nebo Ollama. Rozpoznávání řeči (Whisper) běží lokálně. Offline modely vyžadují první stažení.
- **Zpoždění:** u souboru ve zpožděném režimu, kolik sekund překladu se nashromáždí, než obraz po pauze pokračuje (aspoň 8 s s hlasem, 4 s jen s titulky). Když se obraz stále zastavuje, zásoba roste o 4 s až na 30 s a lišta na to upozorní.
- **Dabování hlasu:** experimentální přehrávání řeči Edge-TTS prostřednictvím druhé instance mpv. Vyžaduje přístup k internetu a je oddělený od dávkového klonování hlasu.
- **Hlas ElevenLabs:** volitelný, v Pokročilá nastavení > Hlasové klonování > **Živý hlas ElevenLabs**. Zadejte klíč API, ověřte ho, vyberte model, který mluví cílovým jazykem, a hlas. Přeložený text se odesílá do ElevenLabs (placeno po znacích); klíč zůstává v systémové klíčence. Když selže klíč nebo kvóta, pokračuje Edge-TTS. Otevírá se také tlačítkem **ElevenLabs…** na liště reálného času, jejíž řádek ukazuje, jaký hlas dabing použije.
  - Bezplatný tarif ElevenLabs (ověřeno 27. září 2026): přes API fungují jen výchozí hlasy (Roger, Sarah, George, River...), s 10 000 znaky měsíčně a nejvýše 4 požadavky najednou. Okno označí hlasy, které vyžadují placený tarif.
  - Hlasy z knihovny ElevenLabs, klonované hlasy a více znaků vyžadují placené předplatné ElevenLabs, zakoupené u ElevenLabs za jeho ceny a podmínky ([ElevenLabs pricing](https://elevenlabs.io/pricing)). VideoTranslatorAI zůstává zdarma, není s ElevenLabs spojen a nepotřebuje ho: Edge-TTS je bezplatný výchozí hlas.
  - Modely pro reálný čas, první zvuk přibližně po: Flash v2.5 0,2 s, Turbo v2.5 0,2 s, v3 Conversational 0,4 s. Multilingual v2 (0,9 s) a v3 (1-2 s) znějí bohatěji, ale zaostávají za videem; Turbo v2 a Flash v2 mluví jen anglicky.
  - Když ElevenLabs odmítne repliku (klíč, tarif, neexistující hlas nebo model, jazyk, vyčerpané znaky, příliš mnoho požadavků), lišta reálného času řekne proč a protokol uchová původní zprávu ElevenLabs.
- **Vypnout původní zvuk:** k dispozici před zahájením i během překladu. Ztiší celý původní soundtrack včetně hudby a efektů, ale přeložený hlas ponechá slyšitelný. Neizoluje osobu, která mluví v původním zvuku. Vypnutím obnovíte zvukovou stopu; po skončení živé relace se resetuje. Tlačítko reproduktoru přehrávače je obecné ztlumení, nikoli toto nezávislé ovládání.
- **Pozastavit a vyhledat:** ovládací prvky přehrávače videa jsou připojeny k živé relaci; end-to-end audio synchronizace stále vyžaduje testy akceptace specifické pro platformu.
- **Současná omezení:** kalibrace časování zvuku a převzetí na Windows zůstávají otevřené. Stále probíhající živá vysílání podporována nejsou; označení živého režimu neznamená průběžné načítání probíhajícího vysílání.

Pro uložené dabované video použijte místo náhledu v reálném čase **Stáhnout a přeložit** / **Zahájit překlad**.

### Bloky překladového enginu a VPN

Mohou nastat dva různé bloky s různými opravami:

| Blokovat | Symptom | Opravit |
|-------|---------|-----|
| **Stáhnout** (yt-dlp) | „Přihlaste se a potvrďte, že nejste robot“, HTTP 429 / 403 | **VPN** / otočte IP nebo buďte přihlášeni na YouTube ve svém prohlížeči (soubory cookie se načítají automaticky); nebo nastavte `yt_dlp_cookies_file` v config.json na soubor cookies.txt exportovaný z prohlížeče |
| **Překlad** (bezplatný koncový bod Google) | "Google Translate nelze přeložit... četnost požadavků omezena/blokována" | Použijte **MarianMT** (offline) nebo **Ollama** (místní) - žádný limit počtu požadavků. Pomáhá také VPN. Dávkový tok nyní **spadá zpět do MarianMT automaticky**, když je Google zablokován. |

**PO token (chyba 403, kterou neodstraní ani VPN, ani přihlášení v prohlížeči).** YouTube ve vlnách vynucuje token GVS Proof-of-Origin (PO) pro data videa: stránka se extrahuje správně, pak ale každý stream odpoví HTTP 403 bez ohledu na klienta. Nápravou je poskytovatel PO tokenů pro yt-dlp, `bgutil-ytdlp-pot-provider`: kontejner Docker naslouchající na `127.0.0.1:4416` plus pip plugin ve stejném prostředí Pythonu, které aplikace používá. Když běží oba, `yt-dlp -v` zobrazí `PO Token Providers: bgutil` a chyba 403 zmizí (ověřeno v praxi). Dvě poctivé výhrady. Zaprvé, překoná blokaci tokenu, ne kontrolu na bota vázanou na IP: na již označené IP mohou být stále potřeba cookies prohlížeče popsané v řádku výše. Zadruhé, poskytovatel je software pod licencí GPL-3.0, který si instalujete sami za běhu (jako JS runtime); není součástí této aplikace. Podrobnosti nastavení, verze image a pluginu: [PO Token Guide yt-dlp](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide) a README poskytovatele.

```bash
docker run -d --name bgutil-provider --restart unless-stopped -p 127.0.0.1:4416:4416 brainicism/bgutil-ytdlp-pot-provider
pip install bgutil-ytdlp-pot-provider
```

### Témata a vzhled

Kliknutím na ikonu ozubeného kola v záhlaví otevřete **Nastavení**:

- **Motiv**: Automaticky (sleduje tmavý/světlý režim OS), Graphite (výchozí), Slate, Light, Neon.
- **Vzhledy**: Dex a Handheld (kapesní konzole, pixelové písmo, silné rámečky), CRT a CRT Amber (fosforový monitor z 80. let; video dostane zakřivení a řádkování pomocí shaderu mpv). Výchozí zůstává Graphite.
- **Barva zvýraznění**: výchozí pro motiv nebo modrá, modrozelená, fialová, zelená, jantarová, růžová.
- **Velikost textu**: malá, normální, velká, extra velká.
- **Jazyk rozhraní**: 26 jazyků.

Změny se projeví okamžitě, bez restartu, a uloží se do konfiguračního souboru (`ui_theme`, `ui_accent`, `ui_scale`, `ui_lang`). **Restore defaults** obnoví motiv Graphite, výchozí akcent, normální velikost textu a výchozí pořadí panelů nastavení.

### Příkazový řádek

```bash
python video_translator_gui.py video.mp4 --lang-target en
python -m videotranslator video.mp4 --lang-target en
videotranslatorai video.mp4 --lang-target en
```

**Všechny možnosti:**

| Možnost CLI | Popis | Výchozí |
|------|-------------|---------|
| `--output` / `-o` | Cesta výstupního souboru | auto |
| `--output-dir` | Složka přeložených souborů (jedno místo, Windows a Linux) | `<videos>/VideoTranslatorAI` |
| `--preflight` | Spustit místní diagnostiku a výstup bez překladu | - |
| `--preflight-lipsync` | S`--preflight`, požadovat balíky Wav2Lip (dlib, facexlib, basicsr) | - |
| `--preflight-player` | S`--preflight`, požadovat integrovaný přehrávač (python-mpv + libmpv) | - |
| `--model` | Šeptající model (`tiny`až`large-v3-turbo`) | `small` |
| `--lang-source` | Zdrojový jazyk (`auto`pro automatický detektor) | `auto` |
| `--lang-target` | Kód cílového jazyka (např.`it`,`fr`,`de`) | `it` |
| `--voice` | Hlasové jméno Edge-TTS | auto |
| `--tts-rate` | Nastavení rychlosti TTS (např.`+10%`,`-20%`) | `+0%` |
| `--subs-only` | Generovat`.srt`pouze přeskočit dabing | - |
| `--no-subs` | Přeskočit`.srt`generování | - |
| `--no-demucs` | Přeskočit hlasové/hudební oddělení | - |
| `--no-original-audio` | Nepřidávejte zdrojový zvuk jako alternativní stopu | - |
| `--translation-engine` | `google`,`deepl`,`marian`, nebo`llm_ollama` | `google` |
| `--deepl-key` | DeepL zdarma API klíč | - |
| `--ollama-model` | Štítek modelu Ollama | `qwen3:8b` |
| `--ollama-url` | Ollama démon URL | `http://localhost:11434` |
| `--ollama-no-slot-aware` | Zakázat slot-aware promotion (rychlejší, méně omezující) | - |
| `--ollama-thinking` | Povolit režim myšlení Qwen3 (pomaleji, méně idiom/grammar chyb) | off |
| `--no-document-context` | Zakázat kontext na úrovni dokumentu vložený do Ollama podnětů | - |
| `--no-cove` | Zakázat druhý průchod Řetězce ověření (Ollama) | - |
| `--diarize` | Povolit diarizaci reproduktoru (pyannote) | - |
| `--hf-token` | ObjímáníFace token pro diarizaci (odpadne zpět do konfiguračního souboru) | - |
| `--lipsync` | Použít Wav2Lip synchronizace rtů po dabing (první spuštění ke stažení ~416 MB) | - |
| `--xtts` | Použít Coqui XTTS v2 hlasové klonování (~1.8 GB first run) | - |
| `--xtts-speed` | XTTS nativní faktor rychlosti (0,5-2.0); automaticky naladěný na pár jazyků, pokud je vynechán | auto |
| `--voicebox` | Klonovat hlas přes běžící Voicebox server | - |
| `--voicebox-url` | Adresa hlasové schránky | `http://127.0.0.1:17493` |
| `--voicebox-engine` | Hlasový motor (`chatterbox`,`qwen`, ...) | `chatterbox` |
| `--hotwords` | Komunikace oddělená hotwords k předpojatí Whisper dekódování | - |
| `--hotwords-file` | JSON soubor s hotwords (flat list nebo per-language dict) | - |
| `--no-slot-expansion` | Zakázat chytrý slot expanze / čas výpůjčky pro úzké segmenty | - |
| `--no-sentence-repair` | Zakázat inteligentní opravu s omezením trestu | - |
| `--no-whisper-sanity` | Vypněte kontrolu po šeptání. | - |
| `--no-overlap-fade` | Zakázat překrytí vyblednout, vrátit se k tvrdé-truncate při překročení TTS | - |
| `--difficulty-override` | Profil obtížnosti (`easy`,`medium`,`hard`) | auto |
| `--no-difficulty-profile` | Zakázat orchestrátora s profilem obtížnosti (použijte MEDIUM) | - |
| `--batch` | Zpracovat více souborů | - |
| `--extract-audio` | Extrahovat audio stopu místo překladu | - |
| `--audio-format` | Výstupní formát pro`--extract-audio`(`mp3`/`m4a`/`opus`/`ogg`/`flac`/`wav`) | `mp3` |
| `--audio-bitrate` | Bitrát (kbps) pro ztrátový`--audio-format`(např. 320) | auto |
| `--instrumental` | S`--extract-audio`, udržet pouze instrumentální (Demucs) | - |

### integrační testy s reálnými modely

Výchozí testovací sada se vyhýbá stahování skutečných modelů a dlouhé práci s GPU. Chcete-li spustit empirické kontroly nainstalovaného místního zásobníku:

```bash
VTAI_RUN_HEAVY_SMOKE=1 python -m unittest discover -s tests -p "test_heavy_smoke.py" -v
```

Tyto kontroly ověřují skutečné importy Wav2Lip, dostupnost Torch CUDA, dostupnost démona Ollama a faster-Whisper na syntetickou řeč. Záměrně selžou nebo přeskakují, když místní ovladač/démon/stav modelu není připraven.

**Příklady:**

```bash
# Přeložte italské video do angličtiny s místním MarianMT
# (stáhne ~298 MB model při prvním použití, poté plně offline)
python video_translator_gui.py video.mp4 --lang-source it --lang-target en --translation-engine marian

# Překlad s klonováním hlasu + identifikace mluvících lidí (diarizace)
python video_translator_gui.py interview.mp4 --lang-target en --diarize --hf-token hf_xxx

# Překládejte pomocí synchronizace rtů
python video_translator_gui.py video.mp4 --lang-target en --lipsync

# Pouze titulky (bez dabingu)
python video_translator_gui.py video.mp4 --lang-target fr --subs-only
```

## Modely Whisper

| Model | Velikost | Rychlost | Přesnost |
|-------|------|-------|----------|
| tiny | 75 MB | ⚡⚡⚡⚡ | ★☆☆☆ |
| base | 145 MB | ⚡⚡⚡ | ★★☆☆ |
| small | 465 MB | ⚡⚡ | ★★★☆ |
| medium | 1,5 GB | ⚡ | ★★★★ |
| large-v2/v3 | 3 GB | 🐢 | ★★★★★ |
| large-v3-turbo | 1,6 GB | ⚡⚡ | ★★★★½ |

> `large-v3-turbo` je destilovaná verze `large-v3` (4 vrstvy dekodéru oproti 32) - téměř velká kvalita při rychlosti zhruba `medium`. Doporučená výchozí hodnota na moderním GPU, když záleží na rychlosti přepisu; pokles kvality u vícejazyčného materiálu je malý.

> Modely se stahují automaticky při prvním použití.

> Nevíte, který model se hodí k vašemu počítači? Otevřete **Modely pro tento počítač** v nastavení modelu: doporučí jeden podle hardwaru a umí ho změřit.

## Samostatný modul CLI

Modulární balíček odhaluje čtyři uživatelské nástroje, které lze vyvolat přímo bez spouštění celého kanálu:

```bash
# Pre-flight video pro přítomnost obličeje (Wav2Lip by přeskočit, pokud chybí).
python3 -m videotranslator.face_detector path/to/video.mp4
# východ 0 = přítomný obličej, východ 1 = žádný obličej

# Analyzujte soubor *_metrics.csv vytvořený společností build_dubbed_track.
# Hlásí P50/P75/P90/P95 z pre_stretch_ratio, porucha pásma slyšitelnosti,
# rozšíří využití motoru a prvních N nejhorších odlehlých hodnot s jejich cílovým textem.
python3 -m videotranslator.metrics_csv path/to/video_metrics.csv

# Dezinfikuje text pro TTS (přepíše dvojtečky, středníky, elipsy, pomlčky).
echo "alle 10:30 ho detto: andiamo!" | python3 -m videotranslator.tts_text_sanitizer

# Odhadněte obtížnost dabingu hlasu ze souboru segmentů .srt nebo .json PŘED spuštěním TTS.
python3 -m videotranslator.difficulty_detector path/to/video_it.srt --target-lang it --expansion 1.25
```

Každý nástroj má `-h`/`--help` pro plné možnosti. Jsou soběstačné a opakovaně používají stejné moduly, na které se spoléhá potrubí hlasového dabingu, takže jejich výstup zůstává konzistentní s běhovým prostředím.

## Licence

MIT

### Komponenty třetích stran

Kód úložiště je MIT. Instalační programy stahují komponenty níže ze svých vlastních zdrojů v době instalace; projekt je nepřerozděluje.

- **libmpv** (https://github.com/mpv-player/mpv), motor integrovaného přehrávače videa. Windows: nejprve je vyzkoušeno sestavení LGPL od zhongfly (https://github.com/zhongfly/mpv-winbuild); záložní GPL sestavení od shinchiro (https://sourceforge.net/projects/mpv-player-windows/files/libmpv/). `mpv-runtime\BUILD.txt` zaznamenává zdroj, verzi licence a potvrzení mpv a text licence je umístěn vedle knihovny DLL. Linux: distribuční balíček (`libmpv2`, `libmpv1`, `mpv-libs` nebo `mpv`).
- **FFmpeg** uvnitř libmpv (LGPL nebo GPL, po sestavení libmpv).
- **python-mpv** (`mpv` na PyPI), GPLv2+ nebo LGPLv2.1+.
- **7-Zip `7zr.exe`** 26.03 (LGPL), používaný instalačním programem Windows k extrahování libmpv a následně odstraněn.
- **Zavaděč Vulkan** (Khronos, MIT a Apache-2.0), stažen do systému Windows pouze v případě, že chybí `vulkan-1.dll`.
- **edge-tts** (LGPLv3), používaný kanálem dabingu.
- **Modely MarianMT** (Helsinki-NLP), stažené z Hugging Face Hub při prvním použití pod vlastními licencemi (Apache-2.0 pro modely `opus-mt`, CC-BY-4.0 pro `opus-mt-tc-big`).
- **Voicebox** (MIT, https://github.com/jamiepine/voicebox), volitelný, uživatel ho instaluje zvlášť; jeho enginy mají vlastní licence (Chatterbox MIT se zvukovým vodoznakem, váhy TADA pod licencí Llama 3.2 Community License).
- **ElevenLabs** (https://elevenlabs.io), volitelná online služba používaná s vlastním účtem a klíčem API uživatele podle jejích vlastních podmínek.
- Písma **Pixelify Sans** a **VT323** (SIL Open Font License 1.1), která používají vzhledy: jediné soubory třetích stran obsažené v repozitáři, v `assets/fonts` vedle textů licencí.
