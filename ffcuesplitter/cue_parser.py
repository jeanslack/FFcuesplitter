"""
First release: January 28 2023

Name: cue_parser.py
Purpose: Cue Sheet file parser
Platform: all
Writer: Igor Starikov idlesign (edited by Gianluca Pernigotto)
license: BSD-3-Clause license
Copyleft: (C) 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
Rev: Dec.20.2026
Code checker: ruff
####################################################################

License: BSD-3-clause
Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:
.
1. Redistributions of source code must retain the above copyright notice,
this list of conditions and the following disclaimer.
.
2. Redistributions in binary form must reproduce the above copyright
notice, this list of conditions and the following disclaimer in the
documentation and/or other materials provided with the distribution.
.
3. Neither the name of the deflacue nor the names of its
contributors may be used to endorse or promote products derived from
this software without specific prior written permission.
.
THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON
ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
"""

from __future__ import annotations

import logging
import os
from copy import deepcopy
from typing import Any, ClassVar

from ffcuesplitter.exceptions import ParserError

logger = logging.getLogger(__name__)


def pos_to_frames(pos: str) -> int:
    """Converts position (mm:ss:ff) into frames."""
    minutes, seconds, frames = map(int, pos.split(":"))
    total_seconds = (minutes * 60) + seconds
    rate = 44100
    return (total_seconds * rate) + (frames * (rate // 75))


class Context:
    """Basic context."""

    _default: ClassVar[dict[str, Any]] = {}

    def __init__(self, *, data: dict[str, Any]) -> None:
        self.data: dict[str, Any] = {**self._default, **deepcopy(data)}

    def add(self, key: str, val: str) -> None:
        self.data[key] = val


class MetaContext(Context):
    """Global .cue meta context."""

    _default: ClassVar[dict[str, Any]] = {
        "ALBUM": "Unknown",
        "PERFORMER": "Unknown",
        "DATE": None,
    }

    def add(self, key: str, val: str) -> None:
        if key == "TITLE":
            key = "ALBUM"
        super().add(key, val)


class FileContext(Context):
    """File information."""

    def __init__(self, *, path: str, ftype: str, data: dict[str, Any]) -> None:
        self.path: str = os.path.normpath(path)
        """File path."""

        self.type: str = ftype
        """File type."""

        self.tracks: list[TrackContext] = []
        """Tracks in file."""

        super().__init__(data=data)

    def __str__(self) -> str:
        return self.path


class TrackContext(Context):
    """Track information."""

    _default: ClassVar[dict[str, Any]] = {
        "TITLE": "Unknown",
    }

    def __init__(self, *, file: FileContext, num: int, dtype: str) -> None:
        self.file: FileContext = file
        """
        File containing track.
        Update: Instead of searching for the current track within
        `self.file.tracks` every single time (O(n²)), let's store
        `self.end: int = 0` as a direct attribute on `TrackContext`
        and update it automatically—based on the previous track—whenever
        `CueData.add_track_index` sets the `start` value for the next
        track.
        """

        self.num: int = num
        """Track number."""

        self.type: str = dtype
        """Track data type."""

        self.start: int = 0
        """Start position (frames)."""

        self.end: int = 0
        """End position (frames)."""

        super().__init__(data=file.data)

    def __str__(self) -> str:
        return f"{self.num} {self.title} @ {self.file}"

    @property
    def title(self) -> str:
        return str(self.data.get("TITLE", ""))

    # @property
    # def end(self) -> int:
    #     tracks = self.file.tracks
    #     try:
    #         idx = tracks.index(self)
    #         return tracks[idx + 1].start
    #     except (ValueError, IndexError):
    #         return 0


class CueData:
    """Represents data from .cue file."""

    def __init__(self) -> None:
        self.meta: MetaContext = MetaContext(data={})
        """Basic information."""

        self.files: list[FileContext] = []
        """Files in image."""

        self.tracks: list[TrackContext] = []
        """Tracks in image."""

        self._current_file: FileContext | None = None
        self._current_track: TrackContext | None = None
        self._current_context: Context = self.meta

    def add_context(self, key: str, val: str) -> None:
        self._current_context.add(key, val)

    def add_file(self, *, path: str, ftype: str) -> None:
        file_context = FileContext(
            path=path, ftype=ftype, data=self._current_context.data
        )
        self._current_context = file_context
        self._current_file = file_context
        self.files.append(file_context)

    def add_track(self, *, num: int, dtype: str) -> None:
        if self._current_file is None:
            raise ParserError("Invalid .cue file: TRACK found before FILE.")

        track_context = TrackContext(
            file=self._current_file,
            num=num,
            dtype=dtype,
        )
        track_context.add("TRACK_NUM", f"{num}")
        self._current_file.tracks.append(track_context)
        self._current_context = track_context
        self._current_track = track_context
        self.tracks.append(track_context)

    # def add_track_index(self, *, pos: str) -> None:
    #     if self._current_track is None:
    #         raise ParserError("Invalid .cue file: INDEX found before TRACK.")
    #
    #     self._current_track.start = pos_to_frames(pos)

    def add_track_index(self, *, pos: str) -> None:
        """
        Update: If a `.cue` file contains multiple tracks for the
                same audio file, `track.end` is now calculated in
                constant time—O(1)—during parsing, and it remains 0
                for the final track, just as it did before.
        """
        if self._current_track is None:
            raise ParserError("Invalid .cue file: INDEX found before TRACK.")

        frames = pos_to_frames(pos)
        self._current_track.start = frames

        # Automatically set the `end` value for the preceding
        # track associated with the same file.
        file_tracks = self._current_track.file.tracks
        if len(file_tracks) >= 2 and file_tracks[-1] is self._current_track:
            file_tracks[-2].end = frames


class CueParser:
    """Simple Cue Sheet file parser."""

    def __init__(self, lines: list[str]) -> None:
        self.lines: list[str] = lines

    def run(self) -> CueData:
        cue = CueData()

        for line in self.lines:
            cmd, args = self._parse_command(line)

            if cmd == "REM":
                cue.add_context(*self._parse_command(args))

            elif cmd == "FILE":
                fpath, ftype = args.rsplit(" ", 1)
                cue.add_file(path=self._unquote(fpath), ftype=ftype)

            elif cmd == "TRACK":
                num, _, dtype = args.partition(" ")
                cue.add_track(num=int(num), dtype=dtype)

            elif cmd == "INDEX":
                num, _, pos = args.partition(" ")
                if num == "01":
                    cue.add_context(f"{cmd} {num}", pos)
                    cue.add_track_index(pos=pos)

            else:
                cue.add_context(cmd, args)

        return cue

    def _parse_command(self, cmd: str) -> tuple[str, str]:
        command, _, args = cmd.partition(" ")
        args = self._unquote(args)
        logger.debug("Parsed command `%s`. Args: %s", command, args)
        return command, args

    @classmethod
    def _unquote(cls, val: str) -> str:
        return val.strip(' "')

    @classmethod
    def from_file(
        cls,
        fpath: str | os.PathLike[str],
        *,
        encoding: str | None = None,
    ) -> CueParser:
        filepath = os.fspath(fpath)
        encodings_to_try = [encoding, None] if encoding is not None else [None]

        for enc in encodings_to_try:
            try:
                with open(filepath, encoding=enc) as f:
                    return cls([line.strip() for line in f if line.strip()])
            except UnicodeDecodeError:
                continue

        raise ParserError(
            "Unable to read data from .cue file. Please provide a "
            "correct encoding."
        )
