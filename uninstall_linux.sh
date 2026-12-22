#!/usr/bin/env bash
# Removes what Video Translator AI installed or downloaded for the current
# user on Linux (it also knows the macOS folders). It lists everything first
# and asks before each group. It never uses sudo and never touches your videos,
# your subtitles or the output folder. Run "bash uninstall_linux.sh --help".
#
# Written for bash 3.2 too (macOS): no associative arrays, no mapfile.
#
# shellcheck disable=SC2030,SC2031  # PYTHON is changed in a subshell on purpose
set -u
shopt -s nullglob

# The same lists as PKG_ALL, PKG_SHARED, HUB_MODELS, HUB_PREFIX, TORCH_MODELS
# and XTTS_MODEL in setup_windows.bat, plus the package of "pip install -e .".
# A test compares them.
PACKAGES="coqui-tts transformers silero-vad torch torchaudio torchvision torchcodec
 faster-whisper ctranslate2 av demucs new-basicsr basicsr facexlib dlib dlib-bin
 opencv-python librosa pyannote.audio yt-dlp edge-tts deep-translator pydub
 audioop-lts pyloudnorm soundfile sacremoses sentencepiece keyring mpv python-mpv
 videotranslatorai"
SHARED_PACKAGES="numpy requests tqdm"
# Folders of the Hugging Face cache (models--owner--name): whole names, so the
# models of other programs stay, and the start of the many MarianMT ones.
HUB_MODELS="Systran--faster-whisper-tiny Systran--faster-whisper-base
 Systran--faster-whisper-small Systran--faster-whisper-medium
 Systran--faster-whisper-large-v2 Systran--faster-whisper-large-v3
 mobiuslabsgmbh--faster-whisper-large-v3-turbo tts-hub--XTTS-v2
 coqui--XTTS-v2 adefossez--HTDemucs Helsinki-NLP--opus-tatoeba-en-ja
 pyannote--speaker-diarization-3.1 pyannote--speaker-diarization-community-1
 pyannote--segmentation-3.0 pyannote--wespeaker-voxceleb-resnet34-LM"
HUB_PREFIX="Helsinki-NLP--opus-mt-"
TORCH_MODELS="955717e8-8726e21a.th s3fd-619a316812.pth"
XTTS_MODEL="tts_models--multilingual--multi-dataset--xtts_v2"

HERE=$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
DRY_RUN=0
ASSUME_YES=0
PYTHON_ARG=""
APP_PYTHON=1
FAILED=0

usage() {
    cat <<USAGE
Usage: bash uninstall_linux.sh [--dry-run] [--yes] [--python PATH]

  --dry-run       only list what would be removed
  --yes           answer yes to every question (the models of Ollama stay)
  --python PATH   the Python the app runs with, or its virtual environment
                  (default: python3)
USAGE
}

die() { echo "Error: $*" >&2; exit 2; }
# pip turns Ctrl-C into an ordinary error: without this the script would go on.
trap 'echo; echo "Interrupted: run it again to finish."; exit 130' INT TERM

# One line for the user, printed once even when several scans meet the same thing.
NOTES=$'\n'
note() {
    case "$NOTES" in *$'\n'"$*"$'\n'*) return ;; esac
    NOTES=$NOTES$*$'\n'
    echo "  ! $*"
}

while [ $# -gt 0 ]; do
    case "$1" in
        --dry-run) DRY_RUN=1 ;;
        --yes|-y) ASSUME_YES=1 ;;
        --python) [ $# -ge 2 ] && [ -n "$2" ] || die "--python needs a path"
                  PYTHON_ARG=$2; shift ;;
        --python=?*) PYTHON_ARG=${1#--python=} ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; die "unknown option: $1" ;;
    esac
    shift
done

case "${HOME:-}" in
    /*) ;;
    *) die "HOME is not set to an absolute path" ;;
esac
[ -d "$HOME" ] || die "HOME is not a folder: $HOME"
HOME_REAL=$(cd -P -- "$HOME" && pwd -P) || die "HOME cannot be opened: $HOME"
[ ! "$HOME_REAL" -ef / ] || die "HOME is the root folder: nothing done"
if [ "$(id -u)" = 0 ] && [ -n "${SUDO_USER:-}" ] && [ "${SUDO_USER:-}" != root ]; then
    die "run it as your user, without sudo: it only removes files of the current user"
fi

# ---------------------------------------------------------------------------
# Python: the interpreter that holds the packages and reaches the keyring.
# ---------------------------------------------------------------------------

# Modes: "find" (exit 0 when faster-whisper is there), "list" (what can be
# removed), "output" (folders of the translated videos), "keys"/"delete-keys".
IFS= read -r -d '' PY_CODE <<'PY' || true
import os
import re
import sys
from importlib import metadata

SERVICE, USERS = "VideoTranslatorAI", ("hf_token", "elevenlabs_api_key")
CUDA = re.compile(r"(nvidia|cuda)-.+|triton")


def norm(name):
    return re.sub(r"[-_.]+", "-", name or "").lower()


def name_of(dist):
    return norm(dist.metadata["Name"])


def ours(dist):
    """Whether pip can remove it without rights we do not have: a package of
    the distribution (apt, dnf) has another installer or no list of files."""
    installer = (dist.read_text("INSTALLER") or "").strip().lower()
    return (installer in ("pip", "uv") and dist.read_text("RECORD") is not None
            and os.access(str(dist.locate_file("")), os.W_OK))


def size_kb(dist):
    total = 0
    for item in dist.files or ():
        try:
            total += os.lstat(str(dist.locate_file(item))).st_size
        except OSError:
            pass
    return total // 1024


def needs(dist):
    # Optional ones count too: tensorflow[and-cuda] names its libraries so.
    for line in dist.requires or ():
        yield norm(re.split(r"[\s<>=!~;\[(@]", line, maxsplit=1)[0])


def list_packages(wanted):
    wanted = {norm(name) for name in wanted}
    dists = [dist for dist in metadata.distributions() if name_of(dist)]
    mine = [dist for dist in dists if name_of(dist) in wanted]
    removed = {name_of(dist) for dist in mine if ours(dist)}
    # PyTorch for Linux brings gigabytes of CUDA libraries as packages of their
    # own: they go with it, unless the user or another package needs them.
    cuda = {}
    if "torch" in removed:
        cuda = {name_of(dist): dist for dist in dists
                if CUDA.fullmatch(name_of(dist)) and ours(dist) and dist.read_text("REQUESTED") is None}
    changed = True
    while changed:
        used = {need for dist in dists if name_of(dist) not in removed and name_of(dist) not in cuda
                for need in needs(dist)}
        changed = bool(used & set(cuda))
        for name in used & set(cuda):
            del cuda[name]
    for dist in mine + list(cuda.values()):
        kind = "cuda" if name_of(dist) in cuda else "own" if ours(dist) else "system"
        print(kind, name_of(dist), dist.version, size_kb(dist), dist.locate_file(""), sep="\t")


def output_folders(configs):
    import json
    for path in configs:
        try:
            with open(path, encoding="utf-8") as handle:
                folder = json.load(handle).get("output_dir")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(folder, str) and folder.strip():
            print(os.path.realpath(os.path.expanduser(folder.strip())))


def keys(delete):
    try:
        import keyring
    except ImportError:
        return 3
    try:
        for user in USERS:
            if keyring.get_password(SERVICE, user) is not None:
                if delete:
                    keyring.delete_password(SERVICE, user)
                print(user)
    except Exception as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 4
    return 0


mode, args = sys.argv[1], sys.argv[2:]
if mode == "find":
    sys.exit(0 if any(name_of(dist) == "faster-whisper" for dist in metadata.distributions()) else 1)
if mode == "list":
    list_packages(args)
elif mode == "output":
    output_folders(args)
else:
    sys.exit(keys(mode == "delete-keys"))
PY

# From /, so that no file of the current folder is imported by mistake.
py() { (cd / && PYTHONIOENCODING=utf-8 "$PYTHON" -c "$PY_CODE" "$@" </dev/null); }

find_python() {
    local name path others=""
    if [ -n "$PYTHON_ARG" ]; then
        PYTHON=$PYTHON_ARG
        [ -d "$PYTHON" ] && PYTHON=${PYTHON%/}/bin/python
        case "$PYTHON" in
            */*) # absolute, but not resolved: the link is what makes it a venv
                 path=$(cd -- "$(dirname -- "$PYTHON")" 2>/dev/null && pwd) || die "not found: $PYTHON"
                 PYTHON=$path/$(basename -- "$PYTHON") ;;
            *) PYTHON=$(command -v -- "$PYTHON") || die "not found: $PYTHON_ARG" ;;
        esac
        { [ -f "$PYTHON" ] && [ -x "$PYTHON" ]; } || die "not a Python: $PYTHON"
        (cd / && "$PYTHON" -c "import importlib.metadata") 2>/dev/null || die "Python 3.8 or newer is needed: $PYTHON"
        return
    fi
    # The app restarts itself in one of these when python3 is too new for
    # PyTorch, so the packages can be there instead.
    PYTHON=""
    for name in python3 python3.13 python3.12 python3.11 python3.10 python3.9; do
        path=$(command -v "$name") || continue
        case "$path" in /*) ;; *) continue ;; esac
        if [ -z "$PYTHON" ]; then
            PYTHON=$path
            py find 2>/dev/null && continue
            PYTHON=""
        elif [ "$path" -ef "$PYTHON" ]; then
            continue
        elif (PYTHON=$path; py find 2>/dev/null); then
            others="$others $path"
        fi
    done
    if [ -z "$PYTHON" ]; then
        # Good for the keyring and the settings, but its packages are not of
        # the app: they can belong to another project.
        APP_PYTHON=0
        PYTHON=$(command -v python3) || PYTHON=""
        [ -z "$PYTHON" ] || note "The packages of the app are not in $PYTHON: if it runs in another Python or in a virtual environment, run this again with --python PATH"
    fi
    [ -z "$others" ] || note "The packages of the app are also in:$others (run this again with --python)"
}

# ---------------------------------------------------------------------------
# The list of files. Every path is base + relative part: the base is the home
# or a folder named by an environment variable, and no link is followed below it.
# ---------------------------------------------------------------------------

ITEM_GROUP=(); ITEM_BASE=(); ITEM_REL=(); ITEM_PATH=(); ITEM_KB=()
EMPTY_GROUP=(); EMPTY_BASE=(); EMPTY_REL=()
PROTECTED=()
RESOLVED=""

# Sets RESOLVED to the real path of $1/$2, or fails when it must not be used.
resolve() {
    local base=$1 rest=$2 part current
    RESOLVED=""
    case "$base" in /*) ;; *) return 1 ;; esac
    [ -d "$base" ] || return 1
    current=$(cd -P -- "$base" 2>/dev/null && pwd -P) || return 1
    if [ "$current" -ef / ] || [ ! -d "$current" ] || [ -z "$rest" ]; then
        note "Refused: $base/$rest"
        return 1
    fi
    while [ -n "$rest" ]; do
        part=${rest%%/*}
        case "$rest" in */*) rest=${rest#*/} ;; *) rest="" ;; esac
        case "$part" in
            .) continue ;;
            ""|..) note "Refused: $base/$2"; return 1 ;;
        esac
        current=$current/$part
        if [ -L "$current" ]; then
            note "Left: $current is a link to $(readlink "$current"), not followed"
            return 1
        fi
        [ -e "$current" ] || return 1
    done
    RESOLVED=$current
}

# Fails when $1 is, or contains, a folder with the videos of the user or a copy
# of the program that the user downloaded.
is_safe() {
    local i=0
    while [ $i -lt ${#PROTECTED[@]} ]; do
        case "${PROTECTED[$i]}/" in
            "$1"/*) note "Left: $1 holds the output folder ${PROTECTED[$i]}"; return 1 ;;
        esac
        i=$((i + 1))
    done
    if [ -e "$1/video_translator_gui.py" ]; then
        note "Left: $1 is a copy of the program, delete it by hand"
        return 1
    fi
}

kb_of() { du -sk -- "$1" 2>/dev/null | { read -r kb _ && echo "$kb" || echo 0; }; }

human() {
    LC_ALL=C awk -v kb="$1" 'BEGIN {
        if (kb >= 1048576) printf "%.1f GB", kb / 1048576
        else if (kb >= 1024) printf "%.0f MB", kb / 1024
        else printf "%d KB", kb }'
}

# add GROUP BASE REL
add() {
    local i=0
    resolve "$2" "$3" && is_safe "$RESOLVED" || return 0
    while [ $i -lt ${#ITEM_PATH[@]} ]; do       # two variables can name one folder
        [ "${ITEM_PATH[$i]}" = "$RESOLVED" ] && return 0
        i=$((i + 1))
    done
    ITEM_GROUP+=("$1"); ITEM_BASE+=("$2"); ITEM_REL+=("$3")
    ITEM_PATH+=("$RESOLVED"); ITEM_KB+=("$(kb_of "$RESOLVED")")
}

# A folder to remove after its group, only when nothing else is left in it.
add_empty() { EMPTY_GROUP+=("$1"); EMPTY_BASE+=("$2"); EMPTY_REL+=("$3"); }

HUB_LOWER=" $(printf %s "$HUB_MODELS" | tr '[:upper:]\n' '[:lower:] ') "
PREFIX_LOWER=$(printf %s "$HUB_PREFIX" | tr '[:upper:]' '[:lower:]')
is_app_model() {
    local name
    case "$1" in models--*) ;; *) return 1 ;; esac
    name=$(printf %s "${1#models--}" | tr '[:upper:]' '[:lower:]')
    case "$HUB_LOWER" in *" $name "*) return 0 ;; esac
    case "$name" in "$PREFIX_LOWER"*) return 0 ;; esac
    return 1
}

# $1/$2 = folder with the layout of a Hugging Face hub cache.
add_hub() {
    local base=$1 rel=$2 root dir name link target hash mine used=" " wanted=""
    [ -d "$base/$rel" ] || return 0
    resolve "$base" "$rel" || return 0
    root=$RESOLVED
    # Newer versions keep the big files once in hub/blobs and link them from
    # the models: only the ones that no other model uses can go.
    for dir in "$root"/*; do
        [ -d "$dir/blobs" ] || continue
        mine=0
        [ -L "$dir" ] || ! is_app_model "${dir##*/}" || mine=1
        for link in "$dir"/blobs/*; do
            [ -L "$link" ] || continue
            target=$(readlink "$link")
            case "$target" in ../../blobs/??/*) ;; *) continue ;; esac
            hash=${target##*/}
            case "$hash" in *[!0-9a-f]*|"") continue ;; esac
            if [ $mine = 1 ]; then wanted="$wanted $hash"; else used="$used$hash "; fi
        done
    done
    # Before the models: they are found through the links in there, so a run
    # that is interrupted here can be finished later.
    if [ -f "$root/blobs/.huggingface-shared-blobs" ]; then
        for hash in $wanted; do
            case "$used" in *" $hash "*) continue ;; esac
            for name in "$hash" "$hash.lock" "$hash.refs"; do
                add models "$base" "$rel/blobs/${hash:0:2}/$name"
            done
            add_empty models "$base" "$rel/blobs/${hash:0:2}"
        done
    fi
    for dir in "$root"/models--*; do
        name=${dir##*/}
        is_app_model "$name" || continue
        add models "$base" "$rel/$name"
        add models "$base" "$rel/.locks/$name"
    done
    add_empty models "$base" "$rel/.locks"
}

# $1/$2 = home folder of PyTorch (torch.hub), $1/$2/pyannote = its pyannote models.
add_torch() {
    local file
    for file in $TORCH_MODELS; do add models "$1" "$2/hub/checkpoints/$file"; done
    add_hub "$1" "$2/pyannote"
    for file in pyannote hub/checkpoints hub; do add_empty models "$1" "$2/$file"; done
}

# Calls $1 with the folder that the variable $2 names as base, and $3 below it.
from_variable() {
    local value=${!2:-}
    [ -n "$value" ] || return 0
    case "$value" in
        /*) ;;
        *) note "$2 is not an absolute path, ignored: $value"; return 0 ;;
    esac
    [ -d "$value" ] || return 0
    if [ "$value" -ef / ]; then
        note "Refused: $2 is the root folder"
        return 0
    fi
    "$1" "$value" "${3:-.}"
}

add_tts() { add models "$1" "$2/$XTTS_MODEL"; add_empty models "$1" "$2"; }

add_settings() {
    local path
    for path in "$1/$2"/config.json "$1/$2"/config.json.*.tmp; do
        add settings "$1" "$2/${path##*/}"
    done
    add settings "$1" "$2/logs"
    add_empty settings "$1" "$2"
}

add_app_data() {
    local path
    add runtimes "$1" "$2/bin/deno"
    add runtimes "$1" "$2/bin/deno.part"
    for path in "$1/$2"/.vtai-ollama-*; do add runtimes "$1" "$2/${path##*/}"; done
    add ollama "$1" "$2/ollama"
    for path in runtimes ollama; do
        add_empty "$path" "$1" "$2/bin"
        add_empty "$path" "$1" "$2"
    done
}

add_ollama_models() {
    add ollama-models "$1" "$2/blobs"
    add ollama-models "$1" "$2/manifests"
}

add_wav2lip() {
    local name
    for name in Wav2Lip wav2lip_gan.pth wav2lip_gan.pth.part; do add models "$1" "$2/$name"; done
    add_empty models "$1" "$2"
}

# shellcheck disable=SC2329  # called through from_variable
add_work() { add models "$1" "$2"; }

# shellcheck disable=SC2329
add_temp() {
    local path dir
    # Not the whole folder: a download or videos of the user can be in one with
    # this name. The app makes the second kind, always private, with mkdtemp.
    for dir in "$1/$2"/VideoTranslatorAI "$1/$2"/VideoTranslatorAI-????????; do
        [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || continue
        case "$dir" in */VideoTranslatorAI-*) [ -n "$(find "$dir" -maxdepth 0 -perm 0700)" ] || continue ;; esac
        for path in "$dir"/live "$dir"/*.glsl "$dir"/*.glsl.part "$dir"/vtai_voice_preview_*; do
            add runtimes "$1" "$2/${dir##*/}/${path##*/}"
        done
        add_empty runtimes "$1" "$2/${dir##*/}"
    done
    for path in "$1/$2"/vidtrans_* \
                "$1/$2"/vtai-extract-* "$1/$2"/vtai-ollama-* "$1/$2"/vtai_voice_preview_* \
                "$1/$2"/vtai_editor_preview_* "$1/$2"/ollama-serve-*.log; do
        [ -O "$path" ] || continue              # /tmp is shared with other users
        add runtimes "$1" "$2/${path##*/}"
    done
}

scan() {
    local name font
    add settings "$HOME" .videotranslatorai_config.json
    if [ "$MAC" = 1 ]; then
        name="Library/Application Support/VideoTranslatorAI"
        add_settings "$HOME" "$name"
        add_app_data "$HOME" "$name"
        add_wav2lip "$HOME" "$name/wav2lip"
        add_empty models "$HOME" "$name"
        add models "$HOME" "Library/Caches/VideoTranslatorAI/wav2lip-work"
        add_empty models "$HOME" "Library/Caches/VideoTranslatorAI"
        add_tts "$HOME" "Library/Application Support/tts"
    else
        add_settings "$HOME" .config/videotranslatorai
        from_variable add_settings XDG_CONFIG_HOME videotranslatorai
        add_app_data "$HOME" .local/share/VideoTranslatorAI
        from_variable add_app_data XDG_DATA_HOME VideoTranslatorAI
        add_wav2lip "$HOME" .local/share/wav2lip
        from_variable add_wav2lip XDG_DATA_HOME wav2lip
        add models "$HOME" .cache/wav2lip
        from_variable add_work XDG_CACHE_HOME wav2lip
        add_tts "$HOME" .local/share/tts
    fi
    for font in PixelifySans.ttf VT323-Regular.ttf; do
        if [ "$MAC" = 0 ]; then
            add runtimes "$HOME" ".local/share/fonts/VideoTranslatorAI/$font"
            add runtimes "$HOME" ".local/share/fonts/VideoTranslatorAI/$font.part"
        elif cmp -s -- "$HERE/assets/fonts/$font" "$HOME/Library/Fonts/$font"; then
            add runtimes "$HOME" "Library/Fonts/$font"      # the folder is shared
        fi
    done
    add_empty runtimes "$HOME" .local/share/fonts/VideoTranslatorAI

    add_hub "$HOME" .cache/huggingface/hub
    from_variable add_hub XDG_CACHE_HOME huggingface/hub
    from_variable add_hub HF_HOME hub
    from_variable add_hub HF_HUB_CACHE
    from_variable add_hub HUGGINGFACE_HUB_CACHE
    from_variable add_hub TRANSFORMERS_CACHE
    from_variable add_hub PYANNOTE_CACHE
    add_torch "$HOME" .cache/torch
    from_variable add_torch XDG_CACHE_HOME torch
    from_variable add_torch TORCH_HOME
    from_variable add_tts XDG_DATA_HOME tts
    from_variable add_tts TTS_HOME tts

    # The temporary folder Python uses: the first of these that exists.
    for name in TMPDIR TEMP TMP; do
        if [ -n "${!name:-}" ] && [ -d "${!name}" ]; then
            from_variable add_temp "$name"
            return
        fi
    done
    add_temp /tmp .
}

# ---------------------------------------------------------------------------
# Show, ask, remove.
# ---------------------------------------------------------------------------

title_of() {
    case "$1" in
        keys) echo "Saved keys (Hugging Face token, ElevenLabs) in the system keyring" ;;
        settings) echo "Settings and logs" ;;
        models) echo "Downloaded models (Whisper, MarianMT, XTTS, Demucs, pyannote, Wav2Lip)" ;;
        runtimes) echo "JavaScript runtime, fonts of the skins and temporary files" ;;
        ollama) echo "Ollama installed by the app" ;;
        ollama-models) echo "Models of Ollama, shared with any other Ollama on this PC" ;;
        packages) echo "Python packages in $PYTHON" ;;
    esac
}

# Prints the items of group $1 and leaves their number in COUNT.
show_group() {
    local i=0 total=0 hidden=0 rel path
    COUNT=0
    while [ $i -lt ${#ITEM_PATH[@]} ]; do
        if [ "${ITEM_GROUP[$i]}" = "$1" ]; then
            [ $COUNT -gt 0 ] || { echo; echo "$(title_of "$1"):"; }
            COUNT=$((COUNT + 1))
            total=$((total + ITEM_KB[i]))
            rel=/${ITEM_REL[$i]}
            path=${ITEM_PATH[$i]}
            # shellcheck disable=SC2088  # only shown
            case "$path" in "$HOME_REAL"/*) path="~/${path#"$HOME_REAL"/}" ;; esac
            case "$rel" in
                */blobs/??/*|*/.locks/*) hidden=$((hidden + ITEM_KB[i])) ;;
                *) printf '  %8s  %s\n' "$(human "${ITEM_KB[$i]}")" "$path" ;;
            esac
        fi
        i=$((i + 1))
    done
    [ $hidden -eq 0 ] || printf '  %8s  %s\n' "$(human $hidden)" "files of these models in the common blobs folder"
    [ $COUNT -eq 0 ] || printf '  %8s  %s\n' "$(human $total)" "in total"
}

# ask QUESTION: the answer is no unless the user says yes.
ask() {
    local answer=""
    if [ $DRY_RUN = 1 ]; then return 1; fi
    if [ $ASSUME_YES = 1 ]; then echo "$1 yes"; return 0; fi
    read -r -p "$1 [y/N]: " answer || echo
    case "$answer" in y|Y|yes|YES|Yes) return 0 ;; *) echo "  Kept."; return 1 ;; esac
}

remove_group() {
    local i=0 left=0
    while [ $i -lt ${#ITEM_PATH[@]} ]; do
        if [ "${ITEM_GROUP[$i]}" = "$1" ] && resolve "${ITEM_BASE[$i]}" "${ITEM_REL[$i]}"; then
            # Checked again: the folder is the one that was listed.
            if [ "$RESOLVED" = "${ITEM_PATH[$i]}" ] && is_safe "$RESOLVED"; then
                rm -rf -- "$RESOLVED" || true
                if [ -e "$RESOLVED" ]; then echo "  Could not remove $RESOLVED"; FAILED=1; left=1; fi
            fi
        fi
        i=$((i + 1))
    done
    i=0
    while [ $i -lt ${#EMPTY_REL[@]} ]; do
        if [ "${EMPTY_GROUP[$i]}" = "$1" ] && resolve "${EMPTY_BASE[$i]}" "${EMPTY_REL[$i]}"; then
            rmdir -- "$RESOLVED" 2>/dev/null || true        # only when empty
        fi
        i=$((i + 1))
    done
    if [ $left = 0 ]; then echo "  Removed."; else echo "  The rest was removed."; fi
}

files_group() {
    printf '%s\n' ${ITEM_GROUP[@]+"${ITEM_GROUP[@]}"} | grep -qx -- "$1" || return 1
    ask "Remove: $(title_of "$1")?" || return 1
    remove_group "$1"
}

remove_keys() {
    [ -n "$KEYS" ] || return 0
    ask "Remove: $(title_of keys)?" || return 0
    if py delete-keys >/dev/null; then echo "  Removed."; else echo "  The keyring refused."; FAILED=1; fi
}

list_packages() {
    PACKAGE_LIST=""; OWN=""
    [ -n "$PYTHON" ] && [ $APP_PYTHON = 1 ] || return 0
    # shellcheck disable=SC2086  # a list of words
    PACKAGE_LIST=$(py list $PACKAGES | sort) || return 0
    OWN=$(printf '%s\n' "$PACKAGE_LIST" | awk -F'\t' '
        $1 != "" && $1 != "system" && !seen[$2]++ { printf "%s%s", sep, $2; sep = " " }')
}

show_packages() {
    [ -n "$PACKAGE_LIST" ] || return 0
    if [ -n "$OWN" ]; then
        echo; echo "$(title_of packages):"
        printf '%s\n' "$PACKAGE_LIST" | LC_ALL=C awk -F'\t' '
            function size(kb) { return kb >= 1048576 ? sprintf("%.1f GB", kb / 1048576) : kb >= 1024 ? sprintf("%.0f MB", kb / 1024) : sprintf("%d KB", kb) }
            $1 != "system" { total += $4 }
            $1 == "own" { printf "  %8s  %s %s\n", size($4), $2, $3 }
            $1 == "cuda" { count++; cuda += $4 }
            END { if (count) printf "  %8s  CUDA libraries that came with PyTorch: %d of nvidia-*, triton\n", size(cuda), count
                  printf "  %8s  in total\n", size(total) }'
        echo "  Other programs that use this Python would lose them too."
        [ $EXTERNALLY_MANAGED = 0 ] || echo "  This Python belongs to the system: only the packages added with pip are listed."
    fi
    printf '%s\n' "$PACKAGE_LIST" | awk -F'\t' '$1 == "system" { print "  ! Left: " $2 " in " $5 " (not installed with pip, or not writable by you)" }'
}

pip_uninstall() {
    # The variable is what --break-system-packages sets: without it pip
    # refuses on Debian, Ubuntu and Fedora. Older versions ignore it.
    (cd / && PIP_BREAK_SYSTEM_PACKAGES=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
        "$PYTHON" -m pip uninstall -y "$@" </dev/null) | grep -v "^  Attempting" || true
    list_packages
}

remove_packages() {
    local weights="" site name rest
    [ -n "$OWN" ] || return 0
    ask "Remove: $(title_of packages)?" || return 0
    if ! (cd / && "$PYTHON" -m pip --version) >/dev/null 2>&1; then
        echo "  pip is missing in this Python. Remove the packages with the tool that installed them:"
        echo "  $OWN"
        FAILED=1
        return 0
    fi
    site=$(printf '%s\n' "$PACKAGE_LIST" | awk -F'\t' '$1 == "own" && $2 == "facexlib" { print $5; exit }')
    # facexlib downloads its weights next to its own code: pip leaves them.
    [ -z "$site" ] || [ ! -d "$site/facexlib/weights" ] || {
        for weights in "$site"/facexlib/weights/*.pth; do add weights "$site" "facexlib/weights/${weights##*/}"; done
        add_empty weights "$site" facexlib/weights
        add_empty weights "$site" facexlib
        remove_group weights >/dev/null
    }
    # Last the two that lead to the others, so that a run that stops halfway can
    # be finished: PyTorch to its CUDA libraries, faster-whisper to this Python.
    # A package can be there twice (Python folder and user folder) and pip
    # removes only the copy it sees first, hence more than one turn.
    for _ in 1 2 3; do
        rest=""
        for name in $OWN; do
            case "$name" in torch|faster-whisper) ;; *) rest="$rest $name" ;; esac
        done
        case " $OWN " in *" torch "*) rest="$rest torch" ;; esac
        # shellcheck disable=SC2086
        [ -z "$rest" ] || pip_uninstall $rest
        [ "$OWN" != faster-whisper ] || pip_uninstall faster-whisper
        [ -n "$OWN" ] || break
    done
    if [ -n "$OWN" ]; then echo "  Still there: $OWN"; FAILED=1; else echo "  Removed."; fi
    [ -z "$weights" ] || remove_group weights >/dev/null      # the folders, now empty
}

# Packages of the system need the administrator: only the command is printed.
show_system_packages() {
    local name found="" command="" check=""
    if command -v apt-get >/dev/null; then
        command="sudo apt remove"; check="dpkg -s"; set -- ffmpeg libmpv2 libmpv1 rubberband-cli
    elif command -v dnf >/dev/null; then
        command="sudo dnf remove"; check="rpm -q"; set -- ffmpeg ffmpeg-free mpv-libs rubberband
    elif command -v pacman >/dev/null; then
        command="sudo pacman -R"; check="pacman -Q"; set -- ffmpeg mpv rubberband
    elif command -v zypper >/dev/null; then
        command="sudo zypper remove"; check="rpm -q"; set -- ffmpeg libmpv2 rubberband-cli
    elif command -v brew >/dev/null; then
        command="brew uninstall"; check="brew list --versions"; set -- ffmpeg mpv rubberband ollama
    else
        set --
    fi
    for name in "$@"; do $check "$name" >/dev/null 2>&1 && found="$found $name"; done
    if [ -n "$found" ]; then
        echo "  - packages of the system that the app can use, like many other programs."
        echo "    If nothing else needs them: $command$found"
    fi
    [ ! -d /opt/VideoTranslatorAI ] || echo "  - /opt/VideoTranslatorAI: sudo rm -rf /opt/VideoTranslatorAI"
}

# ---------------------------------------------------------------------------

[ "$(uname -s)" = Darwin ] && MAC=1 || MAC=0
echo "Video Translator AI: uninstall for $(id -un) ($HOME)"
[ $DRY_RUN = 0 ] || echo "Dry run: nothing will be removed."
find_python

EXTERNALLY_MANAGED=0
KEYS=""
OUTPUT=""
if [ -n "$PYTHON" ]; then
    [ -n "$(cd / && "$PYTHON" -c 'import os, sys, sysconfig
if sys.prefix == sys.base_prefix and os.path.exists(os.path.join(sysconfig.get_path("stdlib"), "EXTERNALLY-MANAGED")): print(1)' 2>/dev/null)" ] && EXTERNALLY_MANAGED=1
    KEYS=$(py keys 2>/dev/null)
    case $? in
        3) note "The keyring package is not in $PYTHON: saved keys, if any, stay in the system keyring (service VideoTranslatorAI)" ;;
        4) note "The system keyring does not answer: keys saved there, if any, stay (service VideoTranslatorAI)" ;;
    esac
    OUTPUT=$(py output "$HOME/.videotranslatorai_config.json" "$HOME/.config/videotranslatorai/config.json" \
        "${XDG_CONFIG_HOME:-$HOME/.config}/videotranslatorai/config.json" \
        "$HOME/Library/Application Support/VideoTranslatorAI/config.json" 2>/dev/null)
else
    note "No Python found: packages and saved keys are skipped (see --python)"
fi
# The output folder: the one in the settings and the default ones.
while IFS= read -r line; do
    if [ -n "$line" ] && [ -d "$line" ]; then PROTECTED+=("$(cd -P -- "$line" && pwd -P)"); fi
done <<LIST
$OUTPUT
$(command -v xdg-user-dir >/dev/null && xdg-user-dir VIDEOS 2>/dev/null)
$HOME/Videos/VideoTranslatorAI
$HOME/Movies/VideoTranslatorAI
LIST

scan
list_packages

FOUND=0
if [ -n "$KEYS" ]; then
    FOUND=1; echo; echo "$(title_of keys):"
    printf '%s\n' "$KEYS" | sed 's/^/            /'
fi
for group in settings models runtimes ollama; do
    show_group "$group"
    [ $COUNT -eq 0 ] || FOUND=1
done
show_packages
[ -z "$OWN" ] || FOUND=1

if [ $FOUND = 0 ]; then
    echo; echo "Nothing of the app was found."
elif [ $DRY_RUN = 0 ]; then
    echo; echo "Close the app before going on."
    remove_keys                 # first: it needs the keyring package
    files_group settings
    files_group models
    files_group runtimes
    if files_group ollama && [ $ASSUME_YES = 0 ]; then
        if [ -n "${OLLAMA_MODELS:-}" ]; then
            from_variable add_ollama_models OLLAMA_MODELS
        else
            add_ollama_models "$HOME" .ollama/models
        fi
        show_group ollama-models
        files_group ollama-models
    fi
    remove_packages
fi

echo
echo "Left in place on purpose:"
echo "  - your videos, your subtitles and the output folder"
echo "  - this folder with the program: $HERE (delete it when you no longer need it)"
echo "  - the Python packages $SHARED_PACKAGES and what pip added for the removed ones"
echo "  - the download cache of pip, shared by all programs: python3 -m pip cache purge"
[ $ASSUME_YES = 0 ] || echo "  - the models of Ollama, shared with other programs: ${OLLAMA_MODELS:-$HOME/.ollama/models}"
show_system_packages
[ $FAILED = 0 ] || echo "Some items could not be removed, see above."
exit $FAILED
