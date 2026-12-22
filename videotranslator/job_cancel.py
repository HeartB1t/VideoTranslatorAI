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
import signal
import subprocess
import threading
from collections.abc import Iterator
from typing import Any, Sequence

STOP_MESSAGE = "Job stopped by the user"

_cancel_event = threading.Event()
_tracked_lock = threading.Lock()
_tracked: dict[Any, bool] = {}           # process -> also end its children


class JobCancelled(BaseException):
    """The user stopped the running job."""

    def __init__(self, message: str = STOP_MESSAGE) -> None:
        super().__init__(message)


def request_cancel() -> None:
    """Ask the running job to stop and terminate its external tools now."""
    _cancel_event.set()
    with _tracked_lock:
        running = list(_tracked.items())
    for proc, tree in running:
        _terminate(proc, tree)


def reset() -> None:
    """Forget a previous request (called when a new job starts or one ends)."""
    _cancel_event.clear()


def is_cancel_requested() -> bool:
    return _cancel_event.is_set()


def raise_if_cancelled() -> None:
    """Raise :class:`JobCancelled` when a stop was requested."""
    if _cancel_event.is_set():
        raise JobCancelled()


def popen_tree(cmd: Sequence[str], **kwargs: Any) -> subprocess.Popen:
    """``Popen`` for a tool that starts tools of its own (Wav2Lip runs ffmpeg).

    From a GUI worker it gets its own process group, so a stop reaches the
    children too. From the main thread (CLI) it stays in the terminal's group:
    Ctrl+C must keep reaching it.
    """
    if os.name == "posix" and threading.current_thread() is not threading.main_thread():
        kwargs.setdefault("start_new_session", True)
    return subprocess.Popen(cmd, **kwargs)


def _terminate(proc: Any, tree: bool) -> None:
    with contextlib.suppress(Exception):
        if tree and proc.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                               capture_output=True, timeout=10,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            elif os.getpgid(proc.pid) == proc.pid:
                os.killpg(proc.pid, signal.SIGTERM)
    with contextlib.suppress(Exception):
        proc.terminate()


def track(proc: Any, *, tree: bool = False) -> None:
    """Register a subprocess of the running job: a stop terminates it, with
    ``tree`` together with the processes it started (see :func:`popen_tree`)."""
    with _tracked_lock:
        _tracked[proc] = tree
    # A stop requested between the start of the process and this line found
    # nothing to terminate: do it here.
    if _cancel_event.is_set():
        _terminate(proc, tree)


def untrack(proc: Any) -> None:
    with _tracked_lock:
        _tracked.pop(proc, None)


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
