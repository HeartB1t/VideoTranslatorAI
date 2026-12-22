"""Media helpers shared by the GUI, CLI and future pipeline modules."""

from __future__ import annotations

import os
import inspect
from collections.abc import Callable
from pathlib import Path
from typing import Any

from videotranslator.job_cancel import raise_if_cancelled, run_tracked


SubprocessRun = Callable[..., Any]
LogCallback = Callable[[str], None]


def media_path_arg(path: str | os.PathLike[str]) -> str:
    """Absolute form of a media path, so a leading-dash filename never looks
    like an option to ffmpeg/ffprobe/rubberband and a relative path is
    unambiguous. Apply it to user-reachable input/output paths at the entry
    boundary; the pure argv builders keep taking paths verbatim."""
    return os.path.abspath(os.fspath(path))


def run_ffmpeg(
    cmd: list[str],
    step: str = "ffmpeg",
    *,
    run: SubprocessRun = run_tracked,
):
    """Run ffmpeg and raise a concise RuntimeError on failure.

    The default runner is ``subprocess.run`` that the GUI Stop button can
    interrupt (``job_cancel.run_tracked``).
    """
    proc = run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        err = (proc.stderr or "").strip().splitlines()[-10:]
        raise RuntimeError(f"{step} failed (exit {proc.returncode}):\n" + "\n".join(err))
    return proc


def build_extract_audio_cmd(video_path: str, audio_path: str) -> list[str]:
    """Return the ffmpeg command used for the first pipeline audio extraction."""
    return [
        "ffmpeg",
        "-y",
        "-i",
        video_path,
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "44100",
        "-ac",
        "2",
        audio_path,
    ]


def build_resample_vocals_cmd(vocals_raw_path: str, vocals_16k_path: str) -> list[str]:
    """Return the ffmpeg command that prepares Demucs vocals for Whisper."""
    return [
        "ffmpeg",
        "-y",
        "-i",
        vocals_raw_path,
        "-ar",
        "16000",
        "-ac",
        "1",
        vocals_16k_path,
    ]


def demucs_apply_kwargs(apply_model: Callable[..., Any], device: str) -> dict[str, Any]:
    """Return safe Demucs apply_model kwargs for this installed version."""
    kwargs: dict[str, Any] = {"device": device}
    try:
        sig = inspect.signature(apply_model)
        if "segment" in sig.parameters:
            kwargs["segment"] = 7.0
        if "overlap" in sig.parameters:
            kwargs["overlap"] = 0.25
    except (TypeError, ValueError):
        pass
    return kwargs


def extract_audio(
    video_path: str,
    audio_path: str,
    *,
    log_cb: LogCallback | None = None,
    runner: Callable[[list[str], str], Any] = run_ffmpeg,
) -> None:
    """Extract stereo 44.1 kHz PCM audio from a video file."""
    if log_cb is not None:
        log_cb(f"[1/6] Extracting audio from: {Path(video_path).name}")
    runner(build_extract_audio_cmd(video_path, audio_path), "extract_audio")
    if log_cb is not None:
        log_cb(f"     -> {audio_path}")


# Demucs works on blocks of this length, so memory does not grow with duration.
# The overlap is longer than the model window (7 s) and the crossfade gives least
# weight to the block edges, where the model lacks context.
DEMUCS_BLOCK_SECONDS = 300
DEMUCS_OVERLAP_SECONDS = 10


def _demucs_separate(
    src: Any,
    mixdown: Callable[[Any], Any],
    write: Callable[[Any], None],
) -> None:
    """Run htdemucs on an open ``SoundFile`` and stream the result to ``write``.

    ``mixdown`` turns the stems of a block (drums, bass, other, vocals; shape
    ``4 x 2 x frames``) into the ``channels x frames`` array to keep. Audio that
    fits in one block goes through the model in a single pass. The GUI Stop
    button is checked before each block.
    """
    if not src.frames:
        raise RuntimeError("the audio track is empty")
    import numpy as np
    import torch
    from demucs import pretrained
    from demucs.apply import apply_model

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = pretrained.get_model("htdemucs")
    model.to(device)

    block = DEMUCS_BLOCK_SECONDS * src.samplerate
    overlap = DEMUCS_OVERLAP_SECONDS * src.samplerate
    hop = block - overlap
    fade_in = np.linspace(0.0, 1.0, overlap, dtype="float32")
    start = 0
    tail = None
    try:
        while True:
            raise_if_cancelled()
            src.seek(start)
            mix = src.read(block, dtype="float32", always_2d=True).T
            if mix.shape[0] == 1:
                mix = np.repeat(mix, 2, axis=0)
            # Keep the mix on the CPU: apply_model stores its full output on
            # mix.device and moves only the chunk being computed to ``device``.
            with torch.no_grad():
                stems = apply_model(
                    model,
                    torch.from_numpy(np.ascontiguousarray(mix))[None],
                    **demucs_apply_kwargs(apply_model, device),
                )[0].numpy()
            out = mixdown(stems)
            del stems
            if tail is not None:
                out[:, :overlap] = tail * (1 - fade_in) + out[:, :overlap] * fade_in
            if start + block >= src.frames:
                write(out)
                break
            write(out[:, :hop])
            tail = out[:, hop:].copy()
            start += hop
    finally:
        del model
        if device == "cuda":
            torch.cuda.empty_cache()


def separate_audio(
    audio_path: str,
    tmp_dir: str,
    *,
    log_cb: LogCallback | None = None,
    ffmpeg_runner: Callable[[list[str], str], Any] = run_ffmpeg,
) -> tuple[str, str]:
    """Separate voice/music with Demucs and return ``(vocals_16k, background)``."""
    if log_cb is not None:
        log_cb("[2/6] Separating voice/music with Demucs...")

    import numpy as np
    import soundfile as sf

    vocals_raw = os.path.join(tmp_dir, "vocals_raw.wav")
    vocals_16k = os.path.join(tmp_dir, "vocals_16k.wav")
    bg_path = os.path.join(tmp_dir, "background.wav")

    def mixdown(stems: Any) -> Any:
        return np.stack([stems[3].mean(0), stems[:3].sum(0).mean(0)])

    with sf.SoundFile(audio_path) as src, \
            sf.SoundFile(vocals_raw, "w", src.samplerate, 1, "PCM_16") as vocals, \
            sf.SoundFile(bg_path, "w", src.samplerate, 1, "PCM_16") as background:
        def write(out: Any) -> None:
            vocals.write(out[0])
            background.write(out[1])

        _demucs_separate(src, mixdown, write)

    ffmpeg_runner(
        build_resample_vocals_cmd(vocals_raw, vocals_16k),
        "resample vocals",
    )

    if log_cb is not None:
        log_cb(f"     -> Vocals (16kHz): {vocals_16k}")
        log_cb(f"     -> Background: {bg_path}")
    return vocals_16k, bg_path


def separate_instrumental(
    audio_path: str,
    out_path: str,
    *,
    log_cb: LogCallback | None = None,
) -> str:
    """Remove the voice with Demucs and save the full-quality instrumental.

    Unlike ``separate_audio`` (which feeds the translation pipeline and
    downmixes to mono at 16 kHz for Whisper), this keeps the background at its
    original sample rate and channel layout and writes it to ``out_path`` as a
    WAV. Returns ``out_path``.

    ``audio_path`` must be a decoded stereo WAV at the model rate (44.1 kHz):
    ``extract_music`` decodes it with ffmpeg first, since soundfile cannot open
    video or web containers and htdemucs takes 2 channels.
    """
    if log_cb is not None:
        log_cb("[music] Separating the instrumental with Demucs...")

    import soundfile as sf

    with sf.SoundFile(audio_path) as src, \
            sf.SoundFile(out_path, "w", src.samplerate, 2, "PCM_16") as dst:
        # drums + bass + other, kept at full channel layout (no mono downmix).
        _demucs_separate(src, lambda stems: stems[:3].sum(0),
                         lambda out: dst.write(out.T))

    if log_cb is not None:
        log_cb(f"     -> Instrumental: {out_path}")
    return out_path
