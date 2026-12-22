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

import atexit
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


class JobOutputs:
    """Output files of one job, and what they replaced.

    A stop must not cost the user the result of an earlier run: a file already
    there is set aside when the job is about to write over it, and comes back
    if the job is stopped.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._written: dict[str, str | None] = {}    # path -> file set aside

    def add(self, path: str) -> None:
        """Call right before the job writes ``path``."""
        with self._lock:
            if path in self._written:
                return
            aside: str | None = None
            if os.path.exists(path):
                aside = f"{path}.previous"
                try:
                    os.replace(path, aside)
                except OSError:
                    # Open in a player on Windows: never delete what is not ours.
                    return
            self._written[path] = aside

    def discard(self) -> None:
        """The job was stopped: remove its files, put the earlier ones back."""
        for path, aside in self._take():
            with contextlib.suppress(OSError):
                os.remove(path)
            self._restore(path, aside)

    def keep(self) -> None:
        """The job ended (even with an error): its files replace the earlier ones."""
        for path, aside in self._take():
            if aside is None:
                continue
            if os.path.exists(path):
                with contextlib.suppress(OSError):
                    os.remove(aside)
            else:
                self._restore(path, aside)           # never written after all

    def _take(self) -> list[tuple[str, str | None]]:
        with self._lock:
            items = list(self._written.items())
            self._written.clear()
            return items

    @staticmethod
    def _restore(path: str, aside: str | None) -> None:
        if aside is not None:
            with contextlib.suppress(OSError):
                os.replace(aside, path)


@contextlib.contextmanager
def discard_on_cancel() -> Iterator[JobOutputs]:
    """Yield the :class:`JobOutputs` of a job; on a stop they are undone.

    A file the job finished writing before the stop would otherwise look like
    a result. Any error raised while a stop is pending (for example a tool
    that exits because it was terminated) is reported as :class:`JobCancelled`.
    """
    outputs = JobOutputs()

    def at_exit() -> None:
        # The app was closed on a running job: its thread may never get here.
        if _cancel_event.is_set():
            outputs.discard()

    atexit.register(at_exit)
    try:
        yield outputs
    except BaseException as exc:
        if not _cancel_event.is_set():
            outputs.keep()
            raise
        outputs.discard()
        if isinstance(exc, JobCancelled):
            raise
        raise JobCancelled() from exc
    else:
        outputs.keep()
    finally:
        atexit.unregister(at_exit)
