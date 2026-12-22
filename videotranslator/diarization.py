"""Speaker diarization (pyannote) and speaker assignment to Whisper segments."""

from __future__ import annotations

import contextlib
import importlib

DIARIZATION_MODEL = "pyannote/speaker-diarization-3.1"
# The pyannote modules that import hf_hub_download by name and pass use_auth_token.
_HUB_CALLERS = ("pyannote.audio.core.pipeline", "pyannote.audio.core.model")


def _access_error(repo_id: str) -> RuntimeError:
    return RuntimeError(
        f"Hugging Face denied access to {repo_id}: accept the model terms on "
        f"https://huggingface.co/{repo_id} and check that the token is valid (a "
        f"fine-grained one needs read access to public gated repositories)")


def _is_access_refusal(exc: BaseException | None) -> bool:
    """True for a 401/403 from the Hub, also behind its "check your connection" error."""
    while exc is not None:
        if getattr(getattr(exc, "response", None), "status_code", None) in (401, 403):
            return True
        exc = exc.__cause__
    return False


@contextlib.contextmanager
def _pyannote_loading():
    """Let pyannote 3.x load its models with the libraries installed today.

    huggingface_hub 1.x removed ``use_auth_token`` (``token`` works in 0.x too),
    and lightning 2.6 leaves torch.load on weights_only=True, which refuses the
    pyannote classes stored in the checkpoints. Pinning older versions would not
    repair an existing installation, and transformers 5 needs huggingface_hub 1.x.
    """
    import torch
    from huggingface_hub import hf_hub_download
    from huggingface_hub.utils import RepositoryNotFoundError
    from pyannote.audio.core.task import Problem, Resolution, Specifications

    def download(repo_id, *args, use_auth_token=None, **kwargs):
        try:
            return hf_hub_download(repo_id, *args, token=use_auth_token, **kwargs)
        except Exception as exc:
            # RepositoryNotFoundError is also a gated repo or a bad token.
            if isinstance(exc, RepositoryNotFoundError) or _is_access_refusal(exc):
                raise _access_error(repo_id) from exc
            raise

    callers = [importlib.import_module(name) for name in _HUB_CALLERS]
    originals = [module.hf_hub_download for module in callers]
    try:
        for module in callers:
            module.hf_hub_download = download
        with torch.serialization.safe_globals(
                [torch.torch_version.TorchVersion, Problem, Resolution, Specifications]):
            yield
    finally:
        for module, original in zip(callers, originals):
            module.hf_hub_download = original


def diarize_audio(audio_path: str, hf_token: str) -> list[dict]:
    """Run pyannote speaker-diarization-3.1. Returns [{start,end,speaker}, ...]."""
    from pyannote.audio import Pipeline
    print("[3b] Running speaker diarization (pyannote)...", flush=True)
    # None before the try, so the finally block works if from_pretrained raises.
    pipeline = None
    try:
        with _pyannote_loading():
            pipeline = Pipeline.from_pretrained(DIARIZATION_MODEL, use_auth_token=hf_token)
        if pipeline is None:
            raise _access_error(DIARIZATION_MODEL)
        try:
            import torch
            if torch.cuda.is_available():
                pipeline.to(torch.device("cuda"))
        except Exception:
            pass
        diarization = pipeline(audio_path)
        segments: list[dict] = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append({"start": float(turn.start), "end": float(turn.end), "speaker": str(speaker)})
        speakers = sorted({s["speaker"] for s in segments})
        print(f"     → {len(segments)} diarization turns | {len(speakers)} speakers: {', '.join(speakers)}", flush=True)
        return segments
    finally:
        with contextlib.suppress(Exception):
            if pipeline is not None:
                del pipeline
            import torch
            torch.cuda.empty_cache()


def assign_speakers(whisper_segments: list[dict], diar_segments: list[dict]) -> list[dict]:
    """For each Whisper segment, assign the speaker with the largest temporal overlap."""
    if not diar_segments:
        return whisper_segments
    for seg in whisper_segments:
        s_start = seg["start"]
        s_end = seg["end"]
        best_speaker = None
        best_overlap = 0.0
        for d in diar_segments:
            overlap = max(0.0, min(s_end, d["end"]) - max(s_start, d["start"]))
            if overlap > best_overlap:
                best_overlap = overlap
                best_speaker = d["speaker"]
        if best_speaker is not None:
            seg["speaker"] = best_speaker
    return whisper_segments
