"""Full paths of files and folders pasted in the GUI URL field.

Users copy paths from the file manager ("Copy as path" in Windows Explorer
wraps each one in double quotes) and paste several lines at once, mixed with
URLs. :func:`parse_pasted_inputs` sorts the lines: existing files go to the
input list, a folder adds the videos it contains (same extensions as the
"+ Add" dialog), a path that does not exist is reported and stays in the field
to be corrected, like every line that is not a path (URLs above all).

Pure functions: the filesystem calls are injectable for the tests.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import unquote

# The "+ Add" dialog filter (Video: *.mp4 *.mkv *.webm *.avi *.mov).
VIDEO_EXTENSIONS = (".mp4", ".mkv", ".webm", ".avi", ".mov")

_DRIVE_PATH = re.compile(r"^[A-Za-z]:[\\/]")
_URI_DRIVE = re.compile(r"^/[A-Za-z]:[\\/]")
_QUOTES = ('"', "'")
# Direction marks and BOM: the Security tab of the Windows file properties puts
# U+202A before the path it shows.
_EDGES = re.compile(r"^[\s\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]+"
                    r"|[\s\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]+$")


@dataclass(frozen=True)
class PastedInputs:
    files: tuple[str, ...]        # files to add, in paste order (folders expanded)
    missing: tuple[str, ...]      # path lines that do not exist (or cannot be read)
    empty_dirs: tuple[str, ...]   # folders without any video file
    remaining: tuple[str, ...]    # non-path lines (URLs...), unchanged
    field_lines: tuple[str, ...]  # what stays in the field: all but the added files

    @property
    def has_paths(self) -> bool:
        return bool(self.files or self.missing or self.empty_dirs)


def _strip_quotes(text: str) -> str:
    text = _EDGES.sub("", text)
    if len(text) >= 2 and text[0] == text[-1] and text[0] in _QUOTES:
        text = _EDGES.sub("", text[1:-1])
    return text


def looks_like_path(line: str) -> bool:
    """True for an absolute, home-relative, dot-relative or UNC path, or a
    ``file:/`` URI; False for URLs and any other text."""
    text = _strip_quotes(line)
    lowered = text.lower()
    if lowered.startswith(("http://", "https://")):
        return False
    return (lowered.startswith("file:/")
            or text.startswith(("/", "~", "\\\\", "./", "../", ".\\", "..\\"))
            or bool(_DRIVE_PATH.match(text)))


def clean_path_line(line: str, *,
                    expanduser: Callable[[str], str] = os.path.expanduser) -> str:
    """The path a pasted line names: quotes removed, ``file://`` decoded, ``~``
    expanded. Separators are left as typed."""
    text = _strip_quotes(line)
    if text.lower().startswith("file:/"):
        # Split by hand: urlsplit raises on "file://[x" and cuts at "#" and "?".
        path = unquote(text[len("file:"):])
        if path.startswith("//"):
            if _DRIVE_PATH.match(path[2:]):
                return path[2:]                       # file://C:/x -> C:/x
            server, slash, rest = path[2:].partition("/")
            if server and server.lower() != "localhost":
                return path                           # file://server/share -> UNC
            path = slash + rest
        if _URI_DRIVE.match(path):
            path = path[1:]                           # file:///C:/x -> C:/x
        return path
    if text.startswith("~"):
        text = expanduser(text)
    return text


def paths_named_in(text: str) -> set[str]:
    """The paths the lines of ``text`` name, without looking at the disk."""
    return {os.path.normpath(clean_path_line(line))
            for line in text.splitlines() if looks_like_path(line)}


def _videos_in(folder: str, listdir, isfile, join) -> list[str]:
    names = [name for name in listdir(folder)
             if name.lower().endswith(VIDEO_EXTENSIONS) and isfile(join(folder, name))]
    return [join(folder, name) for name in sorted(names, key=str.casefold)]


def parse_pasted_inputs(
    text: str,
    *,
    isfile: Callable[[str], bool] = os.path.isfile,
    isdir: Callable[[str], bool] = os.path.isdir,
    listdir: Callable[[str], list[str]] = os.listdir,
    expanduser: Callable[[str], str] = os.path.expanduser,
    normpath: Callable[[str], str] = os.path.normpath,
    join: Callable[..., str] = os.path.join,
) -> PastedInputs:
    """Sort the pasted lines into files to add, missing paths, empty folders
    and lines left untouched (see the module docstring)."""
    files: list[str] = []
    missing: list[str] = []
    empty_dirs: list[str] = []
    remaining: list[str] = []
    field_lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if not looks_like_path(line):
            remaining.append(line)
            field_lines.append(line)
            continue
        path = normpath(clean_path_line(line, expanduser=expanduser))
        if isfile(path):
            files.append(path)
            continue
        if isdir(path):
            try:
                videos = _videos_in(path, listdir, isfile, join)
            except OSError:
                missing.append(path)
            else:
                if videos:
                    files.extend(videos)
                    continue
                empty_dirs.append(path)
        else:
            missing.append(path)
        field_lines.append(line)
    return PastedInputs(tuple(files), tuple(missing), tuple(empty_dirs), tuple(remaining),
                        tuple(field_lines))
