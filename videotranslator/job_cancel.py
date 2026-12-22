"""Stop request for the file jobs started from the GUI (download, translation).

The GUI runs one file job at a time, so the request is process-wide: the Stop
button calls :func:`request_cancel`, the worker thread notices it at the next
:func:`raise_if_cancelled` (between pipeline phases, in the yt-dlp progress
hook, per Whisper segment) and the external tools of the job (ffmpeg through
:func:`run_tracked`, Wav2Lip through :func:`track`) are terminated at once.

:class:`JobCancelled` derives from ``BaseException`` on purpose: the pipeline
degrades gracefully on ``except Exception`` (Demucs, XTTS, lip sync), and a
stop must go through those handlers instead of turning into a fallback.

The CLI never requests a stop, so for it every check is a no-op.
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import threading
from collections.abc import Iterator
from typing import Any, Sequence

STOP_MESSAGE = "Job stopped by the user"

_cancel_event = threading.Event()
_tracked_lock = threading.Lock()
_tracked: set[Any] = set()


class JobCancelled(BaseException):
    """The user stopped the running job."""

    def __init__(self, message: str = STOP_MESSAGE) -> None:
        super().__init__(message)


def request_cancel() -> None:
    """Ask the running job to stop and terminate its external tools now."""
    _cancel_event.set()
    for proc in _tracked_snapshot():
        with contextlib.suppress(Exception):
            proc.terminate()


def reset() -> None:
    """Forget a previous request (called when a new job starts or one ends)."""
    _cancel_event.clear()


def is_cancel_requested() -> bool:
    return _cancel_event.is_set()


def raise_if_cancelled() -> None:
    """Raise :class:`JobCancelled` when a stop was requested."""
    if _cancel_event.is_set():
        raise JobCancelled()


def track(proc: Any) -> None:
    """Register a subprocess of the running job: a stop terminates it."""
    with _tracked_lock:
        _tracked.add(proc)
    # A stop requested between the start of the process and this line found
    # nothing to terminate: do it here.
    if _cancel_event.is_set():
        with contextlib.suppress(Exception):
            proc.terminate()


def untrack(proc: Any) -> None:
    with _tracked_lock:
        _tracked.discard(proc)


def _tracked_snapshot() -> list[Any]:
    with _tracked_lock:
        return list(_tracked)


def run_tracked(cmd: Sequence[str], *, capture_output: bool = False,
                **popen_kwargs: Any) -> subprocess.CompletedProcess:
    """``subprocess.run`` that a stop can interrupt.

    Same arguments and result as ``subprocess.run`` for the calls the
    pipeline makes (``capture_output``, ``text``, ``encoding``, ``errors``).
    Raises :class:`JobCancelled` instead of returning when the job was stopped
    while the process ran (its exit code would only say "killed").
    """
    raise_if_cancelled()
    if capture_output:
        popen_kwargs.setdefault("stdout", subprocess.PIPE)
        popen_kwargs.setdefault("stderr", subprocess.PIPE)
    with subprocess.Popen(list(cmd), **popen_kwargs) as proc:
        track(proc)
        try:
            stdout, stderr = proc.communicate()
        except BaseException:
            proc.kill()
            raise
        finally:
            untrack(proc)
    raise_if_cancelled()
    return subprocess.CompletedProcess(list(cmd), proc.returncode, stdout, stderr)


@contextlib.contextmanager
def discard_on_cancel() -> Iterator[list[str]]:
    """Yield a list for the output files a job writes; on a stop delete them.

    A file the job finished writing before the stop would otherwise look like
    a result. Any error raised while a stop is pending (for example a tool
    that exits because it was terminated) is reported as :class:`JobCancelled`.
    """
    created: list[str] = []
    try:
        yield created
    except BaseException as exc:
        if not _cancel_event.is_set():
            raise
        for path in created:
            with contextlib.suppress(OSError):
                os.remove(path)
        if isinstance(exc, JobCancelled):
            raise
        raise JobCancelled() from exc
