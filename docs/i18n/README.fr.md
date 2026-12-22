# 🎬 Video Translator AI

[Français](../../README.md) | [Toutes les traductions](README.md)

**Lire cette page dans :** [Bahasa Indonesia](README.id.md) · [Čeština](README.cs.md) · [Dansk](README.da.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Magyar](README.hu.md) · [Nederlands](README.nl.md) · [Norsk](README.no.md) · [Polski](README.pl.md) · [Português](README.pt.md) · [Română](README.ro.md) · [Suomi](README.fi.md) · [Svenska](README.sv.md) · [Tiếng Việt](README.vi.md) · [Türkçe](README.tr.md) · [Ελληνικά](README.el.md) · [Русский](README.ru.md) · [Українська](README.uk.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

[![tests](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml/badge.svg)](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml)

Outil de doublage vocal vidéo alimenté par l'IA qui transcrit, traduit et redouble automatiquement les vidéos dans 26 langues, avec des options de traitement local et aucune clé API requise par défaut. La reconnaissance vocale Whisper s'exécute localement ; Edge-TTS, Google Translate et DeepL nécessitent une connexion Internet. Les fonctionnalités optionnelles (DeepL, identification des personnes parlant (diarisation)) peuvent nécessiter une clé API ou un jeton d'accès.

![La fenêtre principale de Video Translator AI : lecteur vidéo et panneaux de traduction](../../assets/screenshot.png)

> **v2.0** - package modulaire, traduction Ollama locale, orchestration de profil de qualité, métadonnées Python installables et tests d'intégration opt-in avec des modèles réels. Voir [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases) et l'historique des validations pour la liste complète des modifications.

> **v2.1.0** - Programme d'installation Windows renforcé (runtime Microsoft Visual C++, journal d'installation clair, mise à jour automatique depuis GitHub Releases), journaux plus propres (une barre de progression qui avance par téléchargement), décodage vidéo logiciel sur les machines sans GPU, et boutons de transport relevés. Voir [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases).

## Comment ça marche

1. **Transcription** - [faster-Whisper](https://github.com/SYSTRAN/faster-whisper) transcrit l'audio (accélération GPU)
2. **Séparation voix/musique** - [Demucs](https://github.com/facebookresearch/demucs) isole les voix de la musique de fond
3. **Traduction** - MarianMT (local, hors ligne), Google Translate, DeepL Free ou **Ollama LLM** (Qwen3, traductions concises compatibles avec les emplacements)
4. **identification des personnes qui parlent (diarisation)** *(facultatif)* - [pyannote-audio](https://github.com/pyannote/pyannote-audio) identifie qui parle dans chaque segment
5. **doublage vocal** - [Edge-TTS](https://github.com/rany2/edge-tts) (plus de 400 voix) ou [Coqui XTTS v2](https://github.com/coqui-ai/TTS) (clonage vocal, pour chaque intervenant de la conversation)
6. **Mixage** - voix doublée mixée avec une musique de fond originale
7. **Normalisation** - audio final normalisé à -23 LUFS (norme de diffusion EBU R128)
8. **Lip Sync** *(facultatif)* - [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) synchronise les mouvements de la bouche avec l'audio doublé

## Caractéristiques

- 🖥️ Interface graphique thématique (Tkinter) - aucune ligne de commande nécessaire ; Thèmes Graphite, Slate, Light et Neon, couleurs d'accentuation, taille du texte et panneaux de paramètres que vous pouvez réorganiser en faisant glisser
- 🕹️ **Habillages** - des styles ludiques dans les paramètres : Dex et Handheld rappellent une console de poche (police pixel, cadres épais), CRT et CRT Amber un moniteur à phosphore des années 80, avec courbure et lignes de balayage jusque sur la vidéo
- 🔊 **Écoutez avant de choisir** - une icône de haut-parleur à côté de la voix fait entendre une phrase d'essai dans la langue cible (Edge-TTS) ou l'extrait gratuit d'une voix ElevenLabs
- 🌍 **26 langues cibles** avec plusieurs voix par langue
- 🌐 **UI en 26 langues** - l'interface elle-même s'adapte à votre langue
- 🎬 **Support YouTube et URL** - collez n'importe quel lien YouTube et traduisez directement (propulsé par yt-dlp)
- ▶️ **Lecteur vidéo intégré** (libmpv/mpv) - commandes de transport à code couleur, liste de lecture, audio A/B original ou doublé, basculement des sous-titres, instantané, plein écran, dossier ouvert
- ⏱️ **Traduction en temps réel** - regardez un fichier local ou un lien vidéo à la demande avec des sous-titres traduits et un curseur de retard ; moteurs MarianMT / Google / DeepL / Ollama. Le doublage utilise Edge-TTS ou, en option, des voix ElevenLabs via une seconde instance mpv ; les phrases qui se chevauchent attendent, accélèrent ou s'estompent. Les diffusions en direct ne sont pas encore prises en charge.
- 🎵 Séparation voix/musique via Demucs (conserve la musique de fond)
- 🔇 **Muet l'audio original**, disponible avant et pendant la traduction en direct, coupe la bande sonore de la vidéo tout en gardant la voix traduite audible. Désactivez-le pour restaurer l'audio d'origine ; il se réinitialise à la fin de la session en direct.
- 🧠 **MarianMT** - traduction neuronale entièrement locale et hors ligne (Helsinki-NLP, pas de limite de débit de requête, pas de clé API)
- 🤖 **Traduction Ollama LLM** *(nouveau dans la v2.0)* - LLM local (Qwen3, Llama, Mistral) produisant des traductions concises compatibles avec les slots pour le doublage vocal naturel, détecte/installe/démarre/extrait automatiquement le modèle lors de la première utilisation
- 🎙️ **Clonage vocal** - Coqui XTTS v2 clone la personne qui parle avec la voix de l'audio d'origine dans la langue cible (modèle de ~ 1,8 Go), avec une vitesse adaptative par segment et une nouvelle tentative multi-graines sur les hallucinations
- 👥 **identification des personnes parlant (diarisation)** - pyannote-audio 3.1 identifie plusieurs personnes parlant ; XTTS clone chaque voix séparément
- 💋 **Lip Sync** - Wav2Lip GAN synchronise les mouvements de la bouche avec l'audio doublé (modèle ~ 416 Mo)
- 🔊 **Normalisation audio** - normalisation automatique du volume sonore -23 LUFS (EBU R128)
- ✏️ Éditeur de sous-titres - vérifiez et corrigez les sous-titres avant le doublage vocal
- 📦 Traitement par lots : traduisez plusieurs vidéos ou URL à la fois
- ⚡ Accélération GPU via CUDA (revient automatiquement au CPU)
- 📄 Exportation facultative des sous-titres `.srt`
- 🔁 **DeepL Free** Moteur de traduction (facultatif - 500 000 caractères/mois, nécessite une clé API gratuite)
- 🔧 **Installation automatique** - les packages Python manquants et ffmpeg sont installés automatiquement au premier lancement
- 🧮 **Modèles pour ce PC** - détecte le CPU, la RAM, le GPU, la VRAM et le disque libre, recommande des modèles de reconnaissance vocale, de traduction et de voix pour la vitesse, l'équilibre ou la qualité, télécharge et vérifie les modèles Whisper et les mesure sur votre propre vidéo
- 🗣️ **Voix ElevenLabs** *(en option, en ligne, payantes)* - des voix multilingues naturelles pour le doublage en direct avec votre propre clé API ; si la clé ou le quota échoue, Edge-TTS prend le relais
- 🧬 **Clonage vocal avec Voicebox** *(en option)* - clone la voix de la personne qui parle via un serveur local [Voicebox](https://github.com/jamiepine/voicebox) séparé ; s'il n'est pas lancé, la vidéo utilise Edge-TTS

## Langues prises en charge

arabe, chinois, tchèque, danois, néerlandais, anglais, finnois, français, allemand, grec, hindi, hongrois, indonésien, italien, japonais, coréen, norvégien, polonais, portugais, roumain, russe, espagnol, suédois, turc, ukrainien, vietnamien

## Catalogue vocal

Le catalogue vocal Edge-TTS est défini dans `LANGUAGES` en haut de `video_translator_gui.py`. Ce dictionnaire est la source de vérité pour les noms de langue cible, les boutons radio vocaux de l'interface graphique et la voix de secours CLI lorsque `--voice` est omis.

Les notes de maintenance de Claude/projet reflètent cet emplacement dans `CLAUDE.md` sous **Voice Catalog Source Of Truth**, afin que les futurs agents de code sachent où mettre à jour les voix et où le README pointe les utilisateurs.

## Moteurs de traduction

| Moteur | Configuration | Limites | Qualité |
|--------|-------|--------|---------|
| **Google Translate** *(par défaut)* | Aucun | Scraping non officiel - peut être limité sur les grandes vidéos | ★★★★ |
| **MarianMT** | Aucun - téléchargements ~ 298 Mo par paire de langues lors de la première utilisation | Aucun - entièrement hors ligne après le téléchargement | ★★★★ |
| **DeepL Free** | Clé API gratuite sur [deepl.com](https://www.deepl.com/pro-api) | 500 000 caractères/mois | ★★★★★ |
| **Ollama LLM** *(recommandé pour le doublage vocal - nouveau dans la v2.0)* | Auto-installé lors de la première utilisation (~ 1 Go Ollama + modèle 5 Go) | Aucun - entièrement local | ★★★★★ |

> **MarianMT** utilise des modèles [Helsinki-NLP/opus-mt](https://huggingface.co/Helsinki-NLP), mis en cache localement après le premier téléchargement. Nécessite une langue source explicite (détection automatique non prise en charge - sélectionnez la langue source manuellement). Les packages Python requis (`sacremoses`, `sentencepiece`) sont installés automatiquement lors de la première sélection s'ils sont manquants.

> **Ollama LLM** *(nouveau dans la v2.0)* est le moteur recommandé pour le doublage vocal car il produit des traductions tenant compte du créneau horaire cible. Là où MarianMT traduit littéralement et produit l'italien/espagnol/français environ 25 % plus longtemps que l'anglais (forçant une compression audio audible sur le TTS), le LLM est invité à garder chaque segment concis et naturel pour la diffusion orale, atteignant un rapport de caractères typique de 0,85 à 0,95 par rapport à la source. Le modèle par défaut est `qwen3:8b` (5,2 Go sur disque, ~6 Go de VRAM) ; `qwen3:4b-instruct` (~ 3 Go) est l'option légère, `qwen3:14b` celle de qualité supérieure. Le pipeline détecte automatiquement le binaire Ollama, l'installe automatiquement via le programme d'installation officiel lors de la première utilisation (avec une fenêtre contextuelle de consentement), démarre le démon et extrait le modèle choisi - aucune configuration manuelle n'est requise. Passe automatiquement à Google Translate si quelque chose manque.

## Clonage vocal (XTTS v2)

Lorsqu'elle est activée, l'application extrait la voix de l'orateur de la vidéo originale et l'utilise comme référence pour cloner la voix dans la langue cible.

- Langues prises en charge : AR, ZH, CS, DE, EN, ES, FR, HI, HU, IT, JA, KO, NL, PL, PT, RU, TR (17/26)
- Pour les 9 langues restantes, Edge-TTS est utilisé automatiquement comme solution de secours
- Modèle (~ 1,8 Go) téléchargé automatiquement lors de la première utilisation sur `~/.local/share/tts/`
- **Référence filtrée VAD** (v1.4) : 10 à 15 s de parole continue sélectionnée à partir de l'audio d'origine via [silero-vad](https://github.com/snakers4/silero-vad) pour une meilleure qualité de clonage vocal
- **Vitesse de génération** configurable (`xtts_speed`, `1.25` par défaut) : des valeurs plus élevées réduisent les artefacts de compression audio après traitement lorsque le texte traduit est plus long que l'emplacement source. Régler via `~/.config/videotranslatorai/config.json` ou CLI `--xtts-speed`
- Fonctionne sur CUDA ou CPU

## identification des personnes parlant (diarisation) (pyannote-audio)

Lorsqu'elle est activée, l'application identifie qui parle dans chaque segment. Combiné avec le clonage vocal, la voix de chaque locuteur est clonée séparément - ​​idéal pour les interviews, les podcasts et les vidéos à plusieurs.

- Nécessite un [jeton HuggingFace](https://huggingface.co/settings/tokens) gratuit (inscription unique)
- **Jeton stocké de manière sécurisée** (v1.4) via le trousseau du système d'exploitation : Windows Credential Manager, macOS Keychain, Linux Secret Service. Migration automatique à partir du stockage JSON en texte brut précédent
- Après le premier téléchargement, fonctionne entièrement hors ligne
- Modèle : `pyannote/speaker-diarization-3.1`

## Synchronisation labiale (Wav2Lip)

Lorsqu'elle est activée, l'application applique Wav2Lip GAN pour synchroniser les mouvements de la bouche du sujet avec l'audio doublé - la personne semble parler la langue traduite.

- Modèle (~ 416 Mo) et référentiel clonés automatiquement lors de la première utilisation sur `~/.local/share/wav2lip/`
- Fonctionne sur CUDA (recommandé) ou CPU
- Augmente considérablement le temps de traitement
- Fonctionne mieux sur les vidéos avec un seul visage clairement visible

## Modèles pour ce PC

Paramètres avancés > Modèle > **Modèles pour ce PC** ouvre une fenêtre qui lit le matériel (CPU, RAM, GPU et VRAM utilisable, disque libre) sans rien modifier et recommande un modèle pour chaque étape : reconnaissance vocale pour les fichiers et le direct, traduction et voix.

- Choisissez **Vitesse**, **Équilibré** ou **Qualité** : chaque recommandation indique ses raisons.
- Les autres options restent sélectionnables et sont évaluées pour ce PC : adapté, limite, trop gros, disque insuffisant ou service en ligne.
- **Télécharger** récupère un modèle Whisper manquant, avec progression et Annuler, puis vérifie chaque fichier avec les sommes de contrôle de Hugging Face ; rien n'est téléchargé avant d'appuyer sur ce bouton.
- **Benchmark** mesure le modèle choisi sur la vidéo chargée (chargement, première phrase, vitesse) ; l'audio ne quitte jamais le PC.
- **Appliquer** règle les modèles ; **Restaurer les précédents** rétablit le choix antérieur. Les GPU NVIDIA sont utilisés via CUDA ; les GPU AMD (ROCm) et Apple sont affichés, mais les modèles vocaux y tournent sur le CPU.

## Voicebox (clonage vocal par un serveur local)

[Voicebox](https://github.com/jamiepine/voicebox) (MIT) est un programme séparé qui clone les voix. Installez-le et lancez-le à part ; cette application appelle seulement son API locale et ne l'installe jamais.

- Paramètres avancés > Clonage vocal > **Voicebox** : indiquez l'adresse (par défaut `http://127.0.0.1:17493`), le moteur (`chatterbox` par défaut) et appuyez sur **Vérifier**.
- Pour chaque vidéo, une voix temporaire est clonée à partir d'un extrait propre de la personne qui parle (une par locuteur avec la diarisation), puis supprimée.
- Seule une adresse sur ce PC est acceptée, car l'API de Voicebox n'a pas d'authentification.
- Si Voicebox ne répond pas ou ne prend pas en charge la langue cible, la vidéo est doublée avec Edge-TTS.

## Extraction audio

Extrayez l'audio d'un fichier local ou d'une URL au lieu de le traduire. Choisissez un format (MP3, M4A, Opus, OGG, FLAC ou WAV) et, pour les formats avec perte, un débit. Le mode instrumental seulement supprime la voix avec Demucs et ne garde que la musique.

En ligne de commande:

```bash
python video_translator_gui.py video.mp4 --extract-audio --audio-format mp3 --audio-bitrate 320
python video_translator_gui.py video.mp4 --extract-audio --instrumental --audio-format flac
```

Dans l'interface graphique, les commandes d'extraction audio se trouvent dans la carte Entrée: choisissez un format et un débit, activez l'option instrumental seulement pour ne garder que la musique, puis appuyez sur Extraire.

## Exigences

- Python 3.10+ (le programme d'installation de Windows provisionne automatiquement la version 3.11.9)
- Windows 10/11 (x64), Linux ou macOS
- **GPU NVIDIA fortement recommandé** - voir le tableau GPU ci-dessous
- 20 Go d'espace disque libre pour une installation complète (PyTorch CUDA, Whisper large-v3, XTTS, Wav2Lip)

> **ffmpeg et tous les packages Python sont installés automatiquement** au premier lancement s'ils sont manquants. Aucune configuration manuelle requise.

**Dépendance système facultative** - `rubberband-cli` (Linux : `sudo apt install rubberband-cli`, macOS : `brew install rubberband`). Une fois installé, il est utilisé pour l'étirement temporel préservant la hauteur dans la bande de qualité contrôlée par le profil (par défaut 1,15-1,50, jusqu'à 1,65 pour le contenu dur), supprimant l'effet "tamia" résiduel sur les voix XTTS clonées. Le pipeline fonctionne inchangé sans cela (repli automatique vers ffmpeg `atempo`). Les profils de qualité préfèrent désormais les tentatives de traduction très courtes plutôt que les accélérations audio extrêmes.

### Prise en charge des GPU

Le pipeline utilise cinq composants accélérés par GPU (faster-whisper, Demucs, XTTS, Wav2Lip, pyannote). La couverture GPU n’est pas uniforme selon les fournisseurs :

| GPU | Windows | Linux | Remarques |
|-----|---------|-------|-------|
| **NVIDIA** (RTX 20xx ou version ultérieure, pilote CUDA 12.4) | ✅ pleine accélération | ✅ pleine accélération | **Recommandé.** Les 5 composants fonctionnent sur GPU. |
| **AMD** (Radeon) | ⚠️ incomplet (DirectML ne prend pas en charge XTTS et faster-whisper) | ⚠️ partiel (ROCm fonctionne pour Demucs/XTTS/pyannote mais faster-whisper ne prend en charge que CUDA) | Fonctionne mais la transcription Whisper reste sur CPU et domine le temps total. |
| **Intel Arc** | ⚠️ Prise en charge immature de PyTorch XPU | ⚠️ pareil | Pas testé. |
| **Aucun (CPU uniquement)** | ✅ fonctionne | ✅ fonctionne | Attendez-vous à **10-20× plus lent** qu'en temps réel. Un clip de 5 minutes peut prendre plus de 50 minutes rien que pour être transcrit avec Whisper large-v3. |

**VRAM NVIDIA recommandée :**

| VRAM | Cartes graphiques courantes | Expérience |
|------|---------------|-----------|
| 6 Go | GTX 1660, RTX 2060 | Utilisable, ne peut pas exécuter XTTS + Wav2Lip simultanément |
| 8 Go | RTX 3060Ti, 4060 | Pipeline complet, pas de marge |
| **12 Go+** | **RTX 3060 12 Go, 4070, 4080** | **Recommandé - confortable** |
| 24 Go | RTX 3090, 4090 | Capacité disponible pour les gros lots |

## Mise en place

### Windows

Étape par étape, sans ligne de commande. Testé sur un PC Windows 11 vierge.

1. **Téléchargez** le projet : le bouton vert **Code** → **Download ZIP**, ou la dernière archive depuis [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases). Extrayez-la dans un dossier quelconque, par exemple le Bureau.
2. **Installez** : clic droit sur `setup_windows.bat` → **Exécuter en tant qu'administrateur** → appuyez sur `1` (Install). Si SmartScreen affiche "Windows a protégé votre ordinateur", cliquez sur **Informations complémentaires** → **Exécuter quand même** : le script est du texte brut, vous pouvez l'ouvrir avec le Bloc-notes.
3. **Patientez** : sur un PC neuf avec une connexion rapide, cela prend environ 15 minutes et 8 Go de disque. Le programme d'installation télécharge et met en place, dans cet ordre :
   - Python 3.11 (à l'échelle du système) et le runtime Microsoft Visual C++, s'ils manquent
   - les packages Python : PyTorch (CUDA 12.4 avec un GPU NVIDIA, sinon la version CPU), faster-whisper, Demucs, coqui-tts, pyannote et la pile Wav2Lip
   - Git for Windows (pour Wav2Lip), ffmpeg et le lecteur vidéo intégré (libmpv dans `mpv-runtime` ; facultatif, tout le reste fonctionne sans lui)
   - un **raccourci sur le Bureau** pour chaque compte Windows du PC et un dossier **Menu Démarrer** avec l'application et **Mettre à jour Video Translator AI**
4. **Démarrez**-le depuis le raccourci du Bureau ou le Menu Démarrer. Sans GPU NVIDIA, l'application fonctionne sur le CPU, seulement plus lentement : choisissez un petit modèle Whisper.

> Tout est installé à l'échelle du système sous `%ProgramFiles%\VideoTranslatorAI`, si bien que chaque utilisateur Windows de la machine trouve le raccourci prêt. Chaque exécution de `setup_windows.bat` écrit un journal dans `%USERPROFILE%\VideoTranslatorAI-setup.log` : joignez-le quand vous signalez un problème. Si le programme d'installation se termine par **INSTALLATION INCOMPLÈTE**, relancez-le et choisissez `[2] Repair / Update`. Les outils de construction VS C++ ne sont pas nécessaires : le fork `coqui-tts` maintenu fournit des packages de roues précompilés.

### Linux/MacOS

```bash
# Python 3.11 à 3.13 requis (PyTorch n'a pas encore de paquets pour 3.14) : sur une distribution dont python3 est 3.14, utilisez python3.13 dans les commandes ci-dessous
# Cloner le dépôt
git clone https://github.com/HeartB1t/VideoTranslatorAI.git
cd VideoTranslatorAI

# Facultatif : installez la pile NVIDIA CUDA 12.4 PyTorch testée à l'avance
pip install --break-system-packages --index-url https://download.pytorch.org/whl/cu124 -r requirements/gpu-cu124.txt

# Facultatif : préinstallez tous les packages d'exécution Python au lieu de laisser l'interface graphique
# installer les packages manquants lors de la première exécution
pip install --break-system-packages -r requirements.txt

# En option : le lecteur vidéo intégré (libmpv de la distribution, python-mpv de PyPI)
sudo apt install libmpv2        # Fedora : mpv-libs, Arch : mpv, openSUSE : libmpv2
pip install --break-system-packages -r requirements/player.txt

# Facultatif : installez le projet en tant que package Python modifiable
pip install --break-system-packages --no-deps -e .

# Lancer depuis la source
python video_translator_gui.py

# Ou, après l'installation des modifications/du package
videotranslatorai
videotranslatorai --preflight
```

> Pour démarrer depuis les sources, Python, Tkinter et pip doivent déjà être installés. L’installation automatique des dépendances se fait dans l’interface graphique ; la CLI signale les dépendances manquantes.

> Au premier lancement, l'interface graphique détecte tous les packages manquants (faster-whisper, Demucs, Edge-TTS, etc.) et les installe automatiquement, en diffusant la sortie dans la fenêtre de journal. ffmpeg est également installé automatiquement via `apt-get` / `dnf` / `pacman` (Linux) ou téléchargé depuis GitHub (Windows). Lancée avec un Python que PyTorch ne prend pas en charge, l'application redémarre d'elle-même avec un Python pris en charge trouvé sur le PC.

> L'en-tête affiche un badge **Joueur**. Lorsque libmpv ou python-mpv est manquant, le volet de gauche indique ce qui manque et propose **Installer le lecteur** : sous Linux, il utilise le gestionnaire de paquets via pkexec (puis `sudo -n`) et affiche la commande manuelle lorsque ni l'un ni l'autre ne fonctionne ; sous Windows, il demande avant de télécharger libmpv pour l'utilisateur actuel (environ 32 Mo).

### Profils d'exigences

Conservez `requirements/` à côté de `requirements.txt` et de `setup_windows.bat`. Ces profils sont nécessaires à l’installation et à la réparation. Le fichier `requirements.txt` à la racine inclut tous les profils d’exécution ; `requirements/dev.txt` sert uniquement au développement et aux tests.

| Fichier | Objectif |
|------|---------|
| `requirements.txt` | Installation d'exécution complète et rétrocompatible. |
| `requirements/core.txt` | Packages de pipeline par défaut utilisés par GUI/CLI. |
| `requirements/optional.txt` | XTTS, tokenizers MarianMT, diarisation, VAD, porte-clés. |
| `requirements/wav2lip.txt` | Runtime Wav2Lip et pile de détection de visage (`new-basicsr`, `facexlib`, `dlib`). |
| `requirements/gpu-cu124.txt` | Pile PyTorch testée avec les roues NVIDIA CUDA 12.4. |
| `requirements/player.txt` | Lecteur vidéo intégré : python-mpv (nécessite libmpv du système ou du programme d'installation Windows). |
| `requirements/dev.txt` | Dépendances légères utilisées par les tests CI/unitaires. |

## Mettre à jour

### Windows

Menu Démarrer → **Video Translator AI** → **Mettre à jour Video Translator AI** (demande les droits administrateur), ou exécutez `setup_windows.bat` en tant qu'administrateur et choisissez `[2] Repair / Update`. Le programme d'installation vérifie [GitHub Releases](https://github.com/HeartB1t/VideoTranslatorAI/releases) : si une version plus récente existe, il télécharge la version, vérifie sa somme de contrôle SHA256 et l'installe ; sinon, il répare les fichiers actuels. Vos paramètres, clés enregistrées, modèles téléchargés et vidéos traduites sont conservés. Sans connexion Internet, la mise à jour est ignorée et la réparation se poursuit.

### Linux/MacOS

```bash
cd VideoTranslatorAI
git pull
pip install --break-system-packages -r requirements.txt
```

## Désinstaller

### Windows

Exécutez `setup_windows.bat` (clic droit → **Exécuter en tant qu'administrateur**) et choisissez `[3] Uninstall` dans le menu. Trois sous-modes de désinstallation sont proposés :

| Mode | Administrateur requis | Portée |
|------|----------------|-------|
| **[1] Désinstallation complète - un clic** | ✅ | Supprime le dossier de l'application, le raccourci du Bureau et les entrées du menu Démarrer, ffmpeg du PATH de la machine, le cache de modèle HF de chaque utilisateur (Whisper/XTTS) et la configuration (`HF token`), ainsi que tous les packages Python AI installés par le programme d'installation. À la fin, il demande également (opt-in) s'il faut désinstaller silencieusement **Python 3.11** et **Git for Windows** via leurs chaînes de désinstallation silencieuse de registre. La désinstallation de Python 3.11 supprime aussi les packages que pip a installés pour lui dans le dossier de l'utilisateur actuel (`%APPDATA%\Python\Python311`), sauf si un autre Python 3.11 reste installé. |
| **[2] Utilisateur actuel uniquement** | ❌ | Supprime uniquement la configuration VTAI de l'utilisateur en cours d'exécution, le cache HF/XTTS et l'installation héritée par utilisateur. **Laisse l'installation à l'échelle du système intacte** afin que les autres comptes Windows sur le PC puissent continuer à utiliser l'application. |
| **[3] Personnalisé - granulaire** | ✅ pour les éléments système, ❌ pour les éléments utilisateur | Invite O/N pour chaque catégorie : dossier d'application, raccourci, CHEMIN de la machine, installations héritées par utilisateur, configurations/caches par utilisateur, puis packages Python regroupés (TTS, pile PyTorch, Whisper+ctranslate2, Demucs, dépôts Wav2Lip, pyannote, utilitaires de pipeline), et enfin Python 3.11 et Git en option. |

Chaque mode supprime aussi ce que le programme conserve pour l'utilisateur : configuration et journaux quotidiens (`%APPDATA%\VideoTranslatorAI`), données du programme avec les runtimes du lecteur, de JavaScript et de Wav2Lip (`%LOCALAPPDATA%\VideoTranslatorAI`), fichiers temporaires du temps réel (`%TEMP%\VideoTranslatorAI`), les modèles MarianMT et les clés enregistrées (jeton HF, ElevenLabs) du Gestionnaire d'identification Windows. Les clés sont propres à chaque compte Windows : chaque compte supprime les siennes avec `[2]`.

**Jamais supprimé automatiquement :** Outils de construction Visual Studio C++ (s'ils sont présents dans des exécutions plus anciennes) et le runtime Microsoft Visual C++, partagé par d'autres programmes. Utilisez *Applications et fonctionnalités* dans les paramètres Windows pour les supprimer manuellement si vous le souhaitez. Le journal d'installation `%USERPROFILE%\VideoTranslatorAI-setup.log` est conservé volontairement.

### Linux/MacOS

Pas de programme de désinstallation dédié - supprimez manuellement :

```bash
# Packages Python installés par l'installateur automatique de l'interface graphique
pip uninstall -y faster-whisper demucs soundfile edge-tts deep-translator pydub \
    yt-dlp pyloudnorm sentencepiece sacremoses pyannote.audio torchcodec \
    coqui-tts transformers torch torchaudio torchvision new-basicsr basicsr facexlib dlib ctranslate2 mpv

# Données utilisateur et caches de modèles
rm -rf ~/.cache/huggingface/hub/models--*whisper*
rm -rf ~/.cache/huggingface/hub/models--*XTTS* ~/.cache/huggingface/hub/models--*coqui*
rm -rf ~/.cache/huggingface/hub/models--*pyannote*
rm -rf ~/.local/share/tts ~/.local/share/wav2lip ~/.cache/wav2lip
rm -rf ~/.config/videotranslatorai          # config (thèmes, ordre des panneaux, paramètres)
rm -rf ~/.local/share/fonts/VideoTranslatorAI   # polices des habillages
rm -rf ~/.cache/huggingface/hub/models--Helsinki-NLP--opus-mt*   # modèles de traduction MarianMT
rm -rf ~/.local/share/VideoTranslatorAI                          # données du programme (runtime JavaScript pour yt-dlp)
rm -rf "${TMPDIR:-/tmp}/VideoTranslatorAI"                       # fichiers temporaires du temps réel
# clés enregistrées (jeton HF, ElevenLabs)
python3 -c "import keyring; [keyring.delete_password('VideoTranslatorAI', u) for u in ('hf_token', 'elevenlabs_api_key') if keyring.get_password('VideoTranslatorAI', u)]"
rm -f  ~/.videotranslatorai_config.json     # configuration héritée des versions <= 1.9, si présente
```

## Utilisation

### Diagnostic

```bash
python video_translator_gui.py --preflight
python video_translator_gui.py --preflight --preflight-lipsync
python video_translator_gui.py --preflight --preflight-player
python -m videotranslator --preflight
```

Exécute les diagnostics de l'environnement local sans démarrer la traduction ni installer quoi que ce soit. `--preflight-lipsync` traite les packages de visage Wav2Lip comme requis, ce qui est utile avant d'activer **Lip Sync**. L'interface graphique expose la même vérification de base à partir du bouton **Diagnostics** du panneau de journal. `--preflight-player` traite le lecteur vidéo intégré (python-mpv et une libmpv chargeable) selon les besoins. `python -m videotranslator.libmpv_runtime check` sonde libmpv seul (sortie 0 prête, 2 indisponible).

**Fichier journal :** tout ce qu'affiche le panneau Journal (chaque clic et chaque choix, les résultats, les étapes du traitement, les erreurs avec leurs détails) est aussi enregistré dans `logs/videotranslator.log` à côté de la configuration : `~/.config/videotranslatorai/logs/` sous Linux, `%APPDATA%\VideoTranslatorAI\logs\` sous Windows. Un fichier par jour, les 7 derniers jours sont conservés ; le bouton **Diagnostic** indique le chemin. Joignez-le quand vous signalez un problème. Les clés API et le texte saisi dans les champs ne sont jamais écrits. Chaque ligne indique l'heure, le niveau (info, avertissement, erreur, dans la langue de l'interface, avertissements et erreurs colorés dans le panneau) et le domaine, par exemple [ui] pour les clics, [job] pour les traductions, [live] pour le temps réel ; chaque démarrage écrit un en-tête avec la version, le système, le GPU et les réglages.

### GUI

```bash
python video_translator_gui.py
```

**Mise en page :** les paramètres de traduction par lots se trouvent dans la colonne de droite, sous la forme d'une pile de panneaux de paramètres : **Saisie**, **Traduction**, **Profil de flux de travail**, **Démarrer** et les sections avancées réductibles (modèle, moteur de traduction, audio, clonage vocal, synchronisation labiale, diarisation, options, mots clés). La grande zone sur la gauche est le **lecteur vidéo intégré** (transport, playlist, audio A/B original ou doublé, sous-titres, instantané, plein écran), avec la barre de **traduction en temps réel** en dessous. Faites glisser une carte par son titre ou par la poignée **≡** pour la déplacer vers le haut ou le bas de la colonne ; la commande est enregistrée (`ui_panel_order`) et restaurée au prochain démarrage. Le panneau de journal en bas peut être masqué avec **Masquer le journal**. Au démarrage, la fenêtre s'ouvre centrée sur le moniteur actuel (celui sous le pointeur) et agrandie, elle se comporte donc bien sur une configuration multi-moniteurs.

**Commandes du lecteur vidéo :** les icônes utilisent des couleurs fonctionnelles cohérentes dans chaque thème, indépendamment de la couleur d'accentuation sélectionnée :

| Contrôle | Couleur |
|---------|--------|
| Lire la vidéo | Vert |
| Pause (remplace Play pendant la lecture) | Ambre |
| Arrêter la lecture | Rouge corail |
| Précédent / retour 10 s / avant 10 s / suivant | Bleu |
| Instantané | Violette |
| Ouvrir le dossier | Or |

Le survol ajoute un arrière-plan légèrement teinté. Les commandes indisponibles sont neutres ; la navigation dans la playlist reste utilisable après l'arrêt. Les info-bulles et les indicateurs de focus du clavier restent disponibles, la couleur n'est donc pas le seul moyen d'identifier les actions.

**À partir de fichiers locaux :**
1. Cliquez sur **Ajouter** pour sélectionner un ou plusieurs fichiers vidéo
2. Choisissez la langue source et la langue cible
3. Ouvrez la section **Modèle** et sélectionnez un modèle Whisper (`small` est un bon équilibre entre vitesse/précision)
4. Choisissez une voix et ajustez la vitesse TTS si nécessaire
5. *(Facultatif)* Dans **Moteur de traduction**, sélectionnez **Google** (par défaut), **MarianMT** (local/hors ligne), **DeepL Free** ou **Ollama LLM** (local, recommandé pour le doublage vocal).
6. *(Facultatif)* Activer le **Clonage vocal** (XTTS v2) et/ou **l'identification des personnes qui parlent (diarisation)**
7. *(Facultatif)* Activer **La synchronisation labiale** (Wav2Lip)
8. Cliquez sur **Démarrer la traduction**

**Depuis YouTube (ou tout site pris en charge) :**
1. Collez une ou plusieurs URL dans le champ **URL** (une par ligne).
2. Configurez la langue, le modèle et la voix comme d'habitude
3. Cliquez sur **⬇ Télécharger et traduire**

> yt-dlp prend en charge YouTube, Vimeo, Twitter/X, TikTok et [plus de 1 000 autres sites](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md).

> ⚠️ **Avis d'utilisation équitable :** Le téléchargement de vidéos via yt-dlp est considéré comme un accès automatisé par des plateformes comme YouTube et peut enfreindre leurs conditions d'utilisation. Une utilisation intensive ou répétée de la même adresse IP peut entraîner des blocages temporaires (erreurs HTTP 429 / connexion requise). Utilisez un VPN ou faites pivoter votre IP si vous rencontrez des échecs de téléchargement. Cet outil est destiné uniquement à un usage personnel et non commercial. La redistribution du contenu traduit peut enfreindre les droits d'auteur - respectez toujours les droits du créateur original. Un 403 qui persiste même avec un VPN et une connexion au navigateur est généralement le PO token : voir la note sous le tableau de dépannage plus bas.

### Traduction en temps réel (sous-titres et doublage vocal expérimental)

Regardez un fichier local ou un lien vidéo résolu à la demande avec des sous-titres traduits et une traduction vocale facultative. Utilisez la barre sous le lecteur :

**À partir d'un lien :**

1. Collez un lien dans le champ **URL**
2. Définissez la langue source et cible, choisissez une voix et ajustez le curseur **Délai**
3. Sélectionnez **Voix doublée** et/ou **Sous-titres**.
4. Pour entendre uniquement la voix traduite, sélectionnez **Muet l'audio original** avant de commencer (en italien : **Silenzia originale**, à côté de la case à cocher des sous-titres).
5. Cliquez sur **Traduire en temps réel** : le lien est résolu et la traduction démarre.

**À partir d'un fichier chargé :** chargez une vidéo dans le lecteur (Saisie -> Ajouter, puis sélectionnez-la), laissez le champ URL vide, choisissez les mêmes paramètres en direct et cliquez sur **Traduire en temps réel**. Une URL est prioritaire lorsque le champ n'est pas vide.

- **Moteur :** MarianMT (hors ligne, par défaut), Google, DeepL ou Ollama. La reconnaissance vocale (Whisper) s'exécute localement. Les modèles hors ligne nécessitent un téléchargement initial.
- **Retard :** sur un fichier en mode différé, le nombre de secondes de traduction mises en réserve avant que l'image reprenne après une pause (au moins 8 s avec la voix, 4 s avec les seuls sous-titres). Si l'image s'arrête sans cesse, la réserve augmente de 4 s jusqu'à 30 s et la barre l'indique.
- **Doublage vocal :** lecture vocale expérimentale Edge-TTS via une deuxième instance mpv. Il nécessite un accès Internet et est distinct du clonage vocal par lots.
- **Voix ElevenLabs :** en option, dans Paramètres avancés > Clonage vocal > **Voix en direct ElevenLabs**. Saisissez votre clé API, vérifiez-la, choisissez un modèle qui parle la langue cible et une voix. Le texte traduit est envoyé à ElevenLabs (payant au caractère) ; la clé reste dans le trousseau du système. Si la clé ou le quota échoue, Edge-TTS prend la suite. Elle s'ouvre aussi depuis le bouton **ElevenLabs…** de la barre temps réel, dont la ligne indique quelle voix le doublage utilisera.
  - Forfait gratuit ElevenLabs (vérifié le 27 septembre 2026) : via l'API, seules les voix par défaut (Roger, Sarah, George, River...) fonctionnent, avec 10 000 caractères par mois et au plus 4 requêtes simultanées. La fenêtre signale les voix qui demandent un forfait payant.
  - Les voix de la bibliothèque ElevenLabs, les voix clonées et davantage de caractères demandent un abonnement ElevenLabs payant, acheté auprès d'ElevenLabs à ses propres prix et conditions ([ElevenLabs pricing](https://elevenlabs.io/pricing)). VideoTranslatorAI reste gratuit, n'est pas affilié à ElevenLabs et n'en a pas besoin : Edge-TTS est la voix gratuite par défaut.
  - Modèles pour le temps réel, premier son après environ : Flash v2.5 0,2 s, Turbo v2.5 0,2 s, v3 Conversational 0,4 s. Multilingual v2 (0,9 s) et v3 (1-2 s) sonnent plus riches mais prennent du retard sur la vidéo ; Turbo v2 et Flash v2 ne parlent qu'anglais.
  - Quand ElevenLabs refuse une réplique (clé, forfait, voix ou modèle introuvable, langue, caractères épuisés, trop de requêtes), la barre temps réel indique pourquoi et le journal garde le message d'origine d'ElevenLabs.
- **Muet l'audio original :** disponible avant le démarrage et pendant la traduction. Il coupe toute la bande originale, y compris la musique et les effets, mais laisse la voix traduite audible. Cela n’isole pas la personne qui parle dans l’audio original. Désactivez-le pour restaurer la bande sonore ; il se réinitialise à la fin de la session en direct. Le bouton du haut-parleur du lecteur est la fonction de sourdine générale, et non cette commande indépendante.
- **Pause et recherche :** les commandes du lecteur vidéo sont connectées à la session en direct ; La synchronisation audio de bout en bout nécessite encore des tests d'acceptation spécifiques à la plate-forme.
- **Limites actuelles :** l'étalonnage de la synchronisation audio et la validation sous Windows restent à faire. Les diffusions en direct encore en cours ne sont pas prises en charge ; l'étiquette du mode direct n'implique pas l'ingestion progressive d'une diffusion en cours.

Pour une vidéo doublée enregistrée, utilisez **Télécharger et traduire** / **Démarrer la traduction** au lieu de l'aperçu en temps réel.

### Blocs moteurs de traduction et VPN

Deux blocages différents peuvent survenir, avec des correctifs différents :

| Bloquer | Symptôme | Corriger |
|-------|---------|-----|
| **Télécharger** (yt-dlp) | "Connectez-vous pour confirmer que vous n'êtes pas un robot", HTTP 429 / 403 | **VPN** / alterner IP, ou être connecté à YouTube dans votre navigateur (les cookies sont lus automatiquement); ou définissez `yt_dlp_cookies_file` dans config.json vers un cookies.txt exporté du navigateur |
| **Traduction** (point de terminaison Google gratuit) | "Google Translate n'a pas pu traduire... taux de requêtes limité/bloqué" | Utilisez **MarianMT** (hors ligne) ou **Ollama** (local) - aucune limite de débit de requête. Un VPN aide également. Le flux de lots **revient désormais automatiquement** à MarianMT lorsque Google est bloqué. |

**PO token (un 403 que ni le VPN ni la connexion au navigateur ne lèvent).** YouTube impose par vagues un jeton GVS Proof-of-Origin (PO) pour les données de la vidéo : la page s'extrait correctement, puis chaque flux répond HTTP 403, quel que soit le client. Le remède est un fournisseur de PO token pour yt-dlp, `bgutil-ytdlp-pot-provider` : un conteneur Docker à l'écoute sur `127.0.0.1:4416` plus un plugin pip dans le même environnement Python que celui de l'application. Les deux en marche, `yt-dlp -v` affiche `PO Token Providers: bgutil` et le 403 disparaît (vérifié sur le terrain). Deux mises en garde honnêtes. D'abord, il contourne le blocage du jeton, pas la vérification anti-bot liée à l'IP : sur une IP déjà signalée, les cookies du navigateur décrits dans la ligne ci-dessus peuvent rester nécessaires. Ensuite, le fournisseur est un logiciel GPL-3.0 que vous installez vous-même à l'exécution (comme le runtime JS) ; il n'est pas inclus dans cette application. Détails d'installation, versions de l'image et du plugin : le [PO Token Guide de yt-dlp](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide) et le README du fournisseur.

```bash
docker run -d --name bgutil-provider --restart unless-stopped -p 127.0.0.1:4416:4416 brainicism/bgutil-ytdlp-pot-provider
pip install bgutil-ytdlp-pot-provider
```

### Thèmes et apparence

Cliquez sur l'icône en forme d'engrenage dans l'en-tête pour ouvrir les **Paramètres** :

- **Thème** : Automatique (suit le mode sombre/clair du système d'exploitation), Graphite (par défaut), Slate, Light, Neon.
- **Habillages** : Dex et Handheld (console de poche, police pixel, cadres épais), CRT et CRT Amber (moniteur à phosphore des années 80 ; la vidéo reçoit aussi courbure et lignes de balayage grâce à un shader mpv). Graphite reste le thème par défaut.
- **Couleur d'accent** : par défaut par thème, ou bleu, sarcelle, violet, vert, ambre, rose.
- **Taille du texte** : petit, normal, grand, très grand.
- **Langue de l'interface** : 26 langues.

Les modifications s'appliquent immédiatement, sans redémarrage, et sont enregistrées dans le fichier de configuration (`ui_theme`, `ui_accent`, `ui_scale`, `ui_lang`). **Restaurer les paramètres par défaut** ramène le thème Graphite, l'accent par défaut, la taille normale du texte et l'ordre par défaut des panneaux de paramètres.

### Ligne de commande

```bash
python video_translator_gui.py video.mp4 --lang-target en
python -m videotranslator video.mp4 --lang-target en
videotranslatorai video.mp4 --lang-target en
```

**Toutes les options :**

| Option CLI | Descriptif | Par défaut |
|------|-------------|---------|
| `--output` / `-o` | Chemin du fichier de sortie | auto |
| `--output-dir` | Dossier pour les fichiers traduits (un endroit, Windows et Linux) | `<videos>/VideoTranslatorAI` |
| `--preflight` | Exécuter des diagnostics locaux et sortir sans traduire | - |
| `--preflight-lipsync` | Avec`--preflight`, nécessite les paquets Wav2Lip (dlib, facexlib, basicsr) | - |
| `--preflight-player` | Avec`--preflight`, nécessite le lecteur intégré (python-mpv + libmpv) | - |
| `--model` | Modèle Whisper (`tiny`à l ' Assemblée générale`large-v3-turbo`(En milliers de dollars des États-Unis) | `small` |
| `--lang-source` | Langue source (`auto`pour détection automatique) | `auto` |
| `--lang-target` | Code de langue cible (p. ex.`it`,`fr`,`de`(En milliers de dollars des États-Unis) | `it` |
| `--voice` | Nom de la voix Edge-TTS | auto |
| `--tts-rate` | Réglage de la vitesse TTS (par exemple:`+10%`,`-20%`(En milliers de dollars des États-Unis) | `+0%` |
| `--subs-only` | Générer`.srt`Seulement, sautez le doublage | - |
| `--no-subs` | Sauter`.srt`génération | - |
| `--no-demucs` | Sauter la séparation voix/musique | - |
| `--no-original-audio` | Ne pas ajouter l'audio source comme une piste alternative | - |
| `--translation-engine` | `google`,`deepl`,`marian`, ou`llm_ollama` | `google` |
| `--deepl-key` | Clé de l'API libre DeepL | - |
| `--ollama-model` | Étiquette modèle Ollama | `qwen3:8b` |
| `--ollama-url` | URL du démon Ollama | `http://localhost:11434` |
| `--ollama-no-slot-aware` | Désactivez l'appel à la machine à sous (plus rapide, moins contrainte) | - |
| `--ollama-thinking` | Activer le mode de pensée Qwen3 (inférieur, moins d'erreurs d'idiome/grammaire) | off |
| `--no-document-context` | Désactiver le contexte au niveau du document injecté dans les invites Ollama | - |
| `--no-cove` | Désactiver la deuxième passe de la chaîne de vérification (Ollama) | - |
| `--diarize` | Activer la diarisation des haut-parleurs (pyannote) | - |
| `--hf-token` | Jeton HuggingFace pour la diarisation (chute dans le fichier de configuration) | - |
| `--lipsync` | Appliquez Wav2Lip lip sync après le doublage (premier tirage téléchargements ~416 MB) | - |
| `--xtts` | Utiliser Coqui XTTS v2 clonage vocal (~1,8 Go première sortie) | - |
| `--xtts-speed` | XTTS native speed factor (0,5-2.0); automatique par paire de langues si omis | auto |
| `--voicebox` | Cloner la voix à travers un serveur Voicebox en cours d'exécution | - |
| `--voicebox-url` | Adresse de la boîte vocale | `http://127.0.0.1:17493` |
| `--voicebox-engine` | Moteur de boîte vocale (`chatterbox`,`qwen`, ...) | `chatterbox` |
| `--hotwords` | Mots chauds séparés par des virgules pour biaiser le décodage de Whisper | - |
| `--hotwords-file` | Fichier JSON avec mots-clés (liste plate ou par langue) | - |
| `--no-slot-expansion` | Désactiver l'extension de smart slot / l'emprunt de temps pour les segments serrés | - |
| `--no-sentence-repair` | Désactiver la réparation smart phrase-boundary | - |
| `--no-whisper-sanity` | Désactiver le contrôle de santé post-Whisper | - |
| `--no-overlap-fade` | Désactiver le chevauchement s'estompe, revenir à la tronque dure sur le dépassement TTS | - |
| `--difficulty-override` | Forcer le profil de difficulté (`easy`,`medium`,`hard`(En milliers de dollars des États-Unis) | auto |
| `--no-difficulty-profile` | Désactivez l'orchestreur à profil de difficulté (utilisez MEDIUM) | - |
| `--batch` | Traiter plusieurs fichiers | - |
| `--extract-audio` | Extraire la piste audio au lieu de traduire | - |
| `--audio-format` | Format de sortie pour`--extract-audio`(`mp3`*/`m4a`*/`opus`*/`ogg`*/`flac`*/`wav`(En milliers de dollars des États-Unis) | `mp3` |
| `--audio-bitrate` | Débit (kbps) pour une perte`--audio-format`(par exemple 320) | auto |
| `--instrumental` | Avec`--extract-audio`, ne garder que l'instrumental (Demucs) | - |

### tests d'intégration avec des modèles réels

La suite de tests par défaut évite les téléchargements de modèles réels et les longs travaux sur le GPU. Pour exécuter des vérifications empiriques d'adhésion pour la pile locale installée :

```bash
VTAI_RUN_HEAVY_SMOKE=1 python -m unittest discover -s tests -p "test_heavy_smoke.py" -v
```

Ces vérifications valident les importations Wav2Lip réelles, la disponibilité de Torch CUDA, la disponibilité du démon Ollama et faster-Whisper sur la parole synthétique. Ils échouent ou sautent intentionnellement lorsque l’état du pilote/démon/modèle local n’est pas prêt.

**Exemples :**

```bash
# Traduire une vidéo italien en anglais avec MarianMT local
# (télécharge le modèle d'environ 298 Mo lors de la première utilisation, puis entièrement hors ligne)
python video_translator_gui.py video.mp4 --lang-source it --lang-target en --translation-engine marian

# Traduire avec clonage vocal + identification des interlocuteurs (diarisation)
python video_translator_gui.py interview.mp4 --lang-target en --diarize --hf-token hf_xxx

# Traduire avec la synchronisation labiale
python video_translator_gui.py video.mp4 --lang-target en --lipsync

# Sous-titres uniquement (pas de doublage vocal)
python video_translator_gui.py video.mp4 --lang-target fr --subs-only
```

## Modèles Whisper

| Modèle | Taille | Vitesse | Précision |
|-------|------|-------|----------|
| tiny | 75 Mo | ⚡⚡⚡⚡ | ★☆☆☆ |
| base | 145 Mo | ⚡⚡⚡ | ★★☆☆ |
| small | 465 Mo | ⚡⚡ | ★★★☆ |
| medium | 1,5 Go | ⚡ | ★★★★ |
| large-v2/v3 | 3 Go | 🐢 | ★★★★★ |
| large-v3-turbo | 1,6 Go | ⚡⚡ | ★★★★½ |

> `large-v3-turbo` est une version distillée de `large-v3` (4 couches de décodeur contre 32) - qualité quasi-grande à une vitesse d'environ `medium`. Valeur par défaut recommandée sur un GPU moderne lorsque la vitesse de transcription est importante ; la baisse de qualité sur le matériel multilingue est mineure.

> Les modèles sont téléchargés automatiquement lors de la première utilisation.

> Vous ne savez pas quel modèle convient à votre PC ? Ouvrez **Modèles pour ce PC** dans les réglages du modèle : il en recommande un selon votre matériel et peut le mesurer.

## CLI de module autonome

Le package modulaire expose quatre outils destinés à l'utilisateur qui peuvent être invoqués directement sans lancer le pipeline complet :

```bash
# Pré-volez une vidéo pour la présence du visage (Wav2Lip sauterait en cas d'absence).
python3 -m videotranslator.face_detector path/to/video.mp4
# sortie 0 = visage présent, sortie 1 = pas de visage

# Analysez un *_metrics.csv produit par build_dubbed_track.
# Rapports P50/P75/P90/P95 de pre_stretch_ratio, répartition de la bande d'audibilité,
# étendre l'utilisation du moteur et les N pires valeurs aberrantes avec leur texte cible.
python3 -m videotranslator.metrics_csv path/to/video_metrics.csv

# Désinfecte le texte pour TTS (réécrit les deux-points, les points-virgules, les points de suspension, les tirets).
echo "alle 10:30 ho detto: andiamo!" | python3 -m videotranslator.tts_text_sanitizer

# Estimez la difficulté de doublage vocal à partir d’un fichier de segments .srt ou .json AVANT d’exécuter TTS.
python3 -m videotranslator.difficulty_detector path/to/video_it.srt --target-lang it --expansion 1.25
```

Chaque outil dispose de `-h`/`--help` pour des options complètes. Ils sont autonomes et réutilisent les mêmes modules sur lesquels repose le pipeline de doublage vocal, de sorte que leur sortie reste cohérente avec le runtime.

## Licence

MIT

### Composants tiers

Le code du référentiel est MIT. Les installateurs téléchargent les composants ci-dessous à partir de leurs propres sources au moment de l'installation ; le projet ne les redistribue pas.

- **libmpv** (https://github.com/mpv-player/mpv), le moteur du lecteur vidéo intégré. Windows : la version LGPL de zhongfly (https://github.com/zhongfly/mpv-winbuild) est essayée en premier ; une version GPL épinglée par shinchiro (https://sourceforge.net/projects/mpv-player-windows/files/libmpv/) est la solution de secours. `mpv-runtime\BUILD.txt` enregistre la source, la version de licence et la validation mpv, et le texte de la licence se trouve à côté de la DLL. Linux : le package de distribution (`libmpv2`, `libmpv1`, `mpv-libs` ou `mpv`).
- **FFmpeg** dans libmpv (LGPL ou GPL, suivant la version libmpv).
- **python-mpv** (`mpv` sur PyPI), GPLv2+ ou LGPLv2.1+.
- **7-Zip `7zr.exe`** 26.03 (LGPL), utilisé par le programme d'installation de Windows pour extraire libmpv et supprimé par la suite.
- **Chargeur Vulkan** (Khronos, MIT et Apache-2.0), téléchargé sous Windows uniquement lorsque `vulkan-1.dll` est manquant.
- **edge-tts** (LGPLv3), utilisé par le pipeline de doublage vocal.
- **Modèles MarianMT** (Helsinki-NLP), téléchargés à partir du Hugging Face Hub lors de la première utilisation sous leurs propres licences (Apache-2.0 pour les modèles `opus-mt`, CC-BY-4.0 pour `opus-mt-tc-big`).
- **Voicebox** (MIT, https://github.com/jamiepine/voicebox), en option, installé séparément par l'utilisateur ; ses moteurs ont leurs propres licences (Chatterbox MIT avec un filigrane audio, poids TADA sous la Llama 3.2 Community License).
- **ElevenLabs** (https://elevenlabs.io), service en ligne facultatif utilisé avec le compte et la clé API de l'utilisateur, selon ses propres conditions.
- Polices **Pixelify Sans** et **VT323** (SIL Open Font License 1.1), utilisées par les habillages : les seuls fichiers tiers fournis dans le dépôt, dans `assets/fonts` à côté de leurs textes de licence.
