"""
First release: January 16 2022

Name: cuesplitter.py
Porpose: FFmpeg based audio splitter for CDDA images associated with .cue files
Platform: all
Writer: jeanslack <jeanlucperni@gmail.com>
license: GPL3
Copyleft: (C) 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
Rev: Dec.12.2026
Code checker: ruff
####################################################################

This file is part of FFcuesplitter.

    FFcuesplitter is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    FFcuesplitter is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with FFcuesplitter.  If not, see <http://www.gnu.org/licenses/>.
"""

from __future__ import annotations

import logging
import os
from dataclasses import asdict, dataclass
from typing import Any

from charset_normalizer import detect

from ffcuesplitter.cue_parser import CueData, CueParser
from ffcuesplitter.exceptions import FFCueSplitterError, InvalidFileError
from ffcuesplitter.ffmpeg import FFMpeg
from ffcuesplitter.ffprobe import ffprobe
from ffcuesplitter.utils import fmtstr, sanitize

logger = logging.getLogger(__name__)


@dataclass
class DataArgs:
    filename: str
    outputdir: str = "."
    collection: str = ""
    outputformat: str = "flac"
    overwrite: str = "ask"
    characters_encoding: str = "auto"
    del_orig_files: bool = False
    ffmpeg_cmd: str = "ffmpeg"
    ffmpeg_default_args: str = "-y -hide_banner"
    ffmpeg_loglevel: str = "info"
    ffprobe_cmd: str = "ffprobe"
    ffmpeg_add_params: str = ""
    progress_meter: str = "standard"
    dry: bool = False
    prg_loglevel: str = "info"
    auto_probe: bool = True
    testpatch: bool = False  # must be `True` only using test cases

    def asdict(self) -> dict[str, Any]:
        return asdict(self)


class FFCueSplitter(FFMpeg):
    """
    This is a subclass derived from the `FFMpeg` base
    class, it implements an interface to fetch the
    required data to accurately split audio tracks
    from a CD image using FFmpeg.

    Usage:
        >>> from ffcuesplitter.cuesplitter import FFCueSplitter
        >>> getdata = FFCueSplitter(**kwargs)
        >>> tracks = getdata.audiotracks
        >>> getdata.commandargs(tracks)

        Get additional data:

        >>> getdata.cue.meta.data  # CD info
        >>> getdata.probedata  # the ffprobe data of sources audio files

    For more options, visit the wiki page at:
    https://github.com/jeanslack/FFcuesplitter/wiki/Usage-from-Python

    For a full meaning of the key arguments to pass to the instance, read
    the __init__ docstring of this class or type `help(FFCueSplitter)`.

    """

    def __init__(self, **kwargs: Any) -> None:
        """
        ------------------
        Arguments meaning:
        ------------------

        filename:
                absolute or relative CUE sheet file ('filename.cue').
        outputdir:
                absolute or relative pathname to output files.
        del_orig_files:
                With `True`, removes original files after successfull
                conversion. Default is `False`.
        collection:
                auto-create additional sub-dirs,
                one of ("author+album", "author", "album").
        outputformat:
                output format, one of
                ("wav", "flac", "mp3", "ogg", "opus").
        overwrite:
                overwriting options, one of ("ask", "never", "always").
        characters_encoding:
                Default is `auto`.
        ffmpeg_cmd:
                an absolute path command of ffmpeg.
        ffmpeg_default_args:
                Additional parameters to be placed immediately after the
                ffmpeg executable, which will influence the output behavior
                (e.g., -y -hide_banner, -stats, etc.) Default is
                 "-y -hide_banner".
        ffmpeg_loglevel:
                one of ("error", "warning", "info", "verbose", "debug").
        ffprobe_cmd:
                an absolute path command of ffprobe.
        ffmpeg_add_params:
                additionals parameters of FFmpeg (e.g. -b:a 320k).
        progress_meter:
                one of ('tqdm', 'standard'), default is 'standard'.
        dry:
                with `True`, perform the dry run with no changes
                done to filesystem. Default is `False`.
                Note that the `dry` option affects the type of objects
                returned by the `commandargs()` method: Using `dry=False`
                (default), the `commandargs()` method returns FFmpeg
                command arguments as a list object, whereas it returns
                them as a str object when `dry=True`.
        prg_loglevel:
                Set the logging level of tracking events to console,
                one of ("error", "warning", "info", "debug"),
                default is `info`.
        auto_probe:
                With `True` (default), an automatic probing process
                (*auto probing*) is performed to populate the `audiotracks`
                and `probedata` attributes.
                Use `auto_probe=False` if you want more control over the
                flow of tasks, such as using a separate worker thread.
        testpatch:
                Used for test cases only (do not use for normal tasks).
        """
        super().__init__()

        argsdata = DataArgs(**kwargs)
        self.kwargs: dict[str, Any] = argsdata.asdict()

        loglevel = self.kwargs["prg_loglevel"]
        nlev = getattr(logging, loglevel.upper(), None)
        if not isinstance(nlev, int):
            raise TypeError(f"Invalid log level: {loglevel}")
        logging.basicConfig(format="%(levelname)s: %(message)s", level=nlev)

        self.kwargs["filename"] = os.path.abspath(self.kwargs["filename"])
        self.kwargs["dirname"] = os.path.dirname(self.kwargs["filename"])
        outputdir = self.kwargs["outputdir"]
        if outputdir == ".":
            self.kwargs["outputdir"] = self.kwargs["dirname"]
        else:
            self.kwargs["outputdir"] = os.path.abspath(outputdir)

        self._update_logpath()
        self.kwargs["tempdir"] = "."
        self.audiotracks: list[dict[str, Any]] = []
        self.probedata: list[dict[str, Any]] = []
        self.chars_enc: dict[str, Any] = {}  # characters encoding data
        self.cue: CueData | None = None  # data deflacue
        self.audiosource: str | None = None  # abs path to the src file name
        self._sourcesplits: dict[str, list[dict[str, Any]]] = {}

        self.open_cuefile()  # requires to open cue file first
        if self.kwargs["auto_probe"]:
            self.probe_audio_sources()

    # -------------------------------------------------------------#

    def _update_logpath(self) -> None:
        """
        Updates logtofile keyword pathname on same outputdir
        """
        basename = os.path.basename(self.kwargs["filename"])
        fname = os.path.splitext(basename)[0]
        logn = f"{fname}.ffcuesplitter.log"
        self.kwargs["logtofile"] = os.path.join(self.kwargs["outputdir"], logn)

    # -------------------------------------------------------------#

    def clear_logfile(self) -> None:
        """
        Clear the log file before writing it back
        """
        logtofile = self.kwargs["logtofile"]
        if os.path.isfile(logtofile):
            with open(logtofile, "w", encoding="utf-8"):
                logger.debug("Log file clearing: '%s'", logtofile)

    # -------------------------------------------------------------#

    def get_track_durations(
        self, audiotracks: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """
        Gets audio track durations for chunks calcs.
        This method is called by `deflacue_object_handler` method.

        Returns:
            A filtered `audiotracks` object updated with a DURATION
            key and a definition of time in seconds as a value
            (of type float) for each valid track.
        """
        if self.kwargs["testpatch"]:
            probe: dict[str, Any] = {"format": {"duration": 6.000000}}
        else:
            filename = os.path.join(
                self.kwargs["dirname"], audiotracks[0]["FILE"]
            )
            probe = ffprobe(filename, cmd=self.kwargs["ffprobe_cmd"])
            self.probedata.append(probe)

        rate = 44100
        total_duration = float(probe["format"]["duration"])
        durations: list[float] = []

        for idx in range(len(audiotracks)):
            start_sec = audiotracks[idx]["START"] / rate

            if idx < len(audiotracks) - 1:
                end_sec = min(
                    total_duration, audiotracks[idx + 1]["START"] / rate
                )
            else:
                end_sec = total_duration

            trk_duration = max(0.0, end_sec - start_sec)
            durations.append(trk_duration)

        valid_tracks: list[dict[str, Any]] = []
        for track_data, remain in zip(audiotracks, durations, strict=True):
            if remain > 0.0:
                track_data["DURATION"] = remain
                valid_tracks.append(track_data)
            else:
                track_num = track_data.get("TRACK_NUM", "N/A")
                title = track_data.get("TITLE", "Unknown")
                logger.warning(
                    "Skipping track %s ('%s'): start time exceeds "
                    "audio file duration.",
                    track_num,
                    title,
                )

        return valid_tracks

    # -------------------------------------------------------------#

    def deflacue_object_handler(self) -> list[dict[str, Any]]:
        """
        Handles `CueParser` data from deflacue and builds
        `self.audiotracks` without running `ffprobe` yet.
        Raises:
            FFCueSplitterError: if no source audio file found
        Returns:
            'audiotracks' list object
        """
        if self.cue is None:
            raise FFCueSplitterError("Cue data has not been parsed yet.")

        self.audiotracks = []
        cd_info = self.cue.meta.data
        tracks = self.cue.tracks
        sourcesplits: dict[str, list[dict[str, Any]]] = {
            x.file.path: [] for x in tracks
        }

        if self.kwargs["collection"]:  # Artist&Album names to sanitize
            self.custon_destination_dir(cd_info["PERFORMER"], cd_info["ALBUM"])

        self.clear_logfile()  # erases previous log file data

        for track in tracks:
            trackname = track.file.path
            tracksrc = os.path.join(self.kwargs["dirname"], trackname)

            if not os.path.exists(tracksrc):
                logger.warning('Not found: "%s"', tracksrc)

                if trackname in sourcesplits:
                    sourcesplits.pop(trackname)
                    if not sourcesplits:
                        raise FFCueSplitterError(
                            f"No audio track found: «{trackname}»"
                        )
                continue

            data: dict[str, Any] = {"FILE": trackname, **cd_info, **track.data}
            data["TITLE"] = fmtstr(track.title)  # to metadata
            data["COMMENT"] = fmtstr(cd_info.get("COMMENT", ""))  # to metadata
            data["FILE_TITLE"] = sanitize(track.title)  # to filename
            data["START"] = track.start

            if track.end != 0:
                data["END"] = track.end

            if data["FILE"] in sourcesplits:
                sourcesplits[data["FILE"]].append(data)

        if not sourcesplits:
            raise FFCueSplitterError(
                "No valid audio tracks found in CUE sheet."
            )
        self._sourcesplits = sourcesplits
        for chunk in sourcesplits.values():
            self.audiotracks.extend(chunk)

        first_source = next(iter(sourcesplits))
        self.audiosource = os.path.join(self.kwargs["dirname"], first_source)

        return self.audiotracks

    # -------------------------------------------------------------#

    def probe_audio_sources(self) -> list[dict[str, Any]]:
        """
        Runs `ffprobe` on each source audio file and updates
        `self.audiotracks` with `DURATION` values and `self.probedata`.
        Safe to run inside a background worker thread.

        Raises:
            FFCueSplitterError: If no valid audio tracks remain after
                checking source duration.
        Returns:
            Updated list of valid audio track dictionaries.
        """
        self.probedata = []
        valid_audiotracks: list[dict[str, Any]] = []

        for chunk in self._sourcesplits.values():
            if chunk:
                valid_audiotracks.extend(self.get_track_durations(chunk))

        self.audiotracks = valid_audiotracks

        if not self.audiotracks:
            raise FFCueSplitterError(
                "No valid audio tracks found within source duration."
            )

        return self.audiotracks

    # -------------------------------------------------------------#

    def custon_destination_dir(self, author: str, album: str) -> None:
        """
        Set author/album-name as possible sub-directories
        for audio collections. This method overwrites
        `self.kwargs['outputdir']` and `self.kwargs['logtofile']`
        attributes joining the sanitized audio collection names
        to the files destination directory.

        Raise FFCueSplitterError otherwise
        """
        collection = self.kwargs["collection"]
        sanitized_author = sanitize(author) or "Unknown Author"
        sanitized_album = sanitize(album) or "Unknown Album"

        if collection == "author+album":
            subdirs = os.path.join(sanitized_author, sanitized_album)
        elif collection == "author":
            subdirs = sanitized_author
        elif collection == "album":
            subdirs = sanitized_album
        else:
            raise FFCueSplitterError(f"Invalid argument: '{collection}'")

        self.kwargs["outputdir"] = os.path.join(
            self.kwargs["outputdir"], subdirs
        )
        self._update_logpath()

    # -------------------------------------------------------------#

    def check_cuefile(self) -> None:
        """
        Cue file check
        """
        filepath = self.kwargs["filename"]
        filesuffix = os.path.splitext(filepath)[1]

        if not os.path.isfile(filepath) or filesuffix.lower() != ".cue":
            raise InvalidFileError(f"Invalid CUE sheet file: '{filepath}'")

    # -------------------------------------------------------------#

    def open_cuefile(self) -> None:
        """
        Gets cue file bytes for character set encoding
        then starts file parsing via deflacue.
        """
        filepath = self.kwargs["filename"]
        logger.debug("Processing: '%s'", filepath)
        self.check_cuefile()

        if self.kwargs["characters_encoding"] == "auto":
            with open(filepath, "rb") as file:
                cuebyte = file.read()
                self.chars_enc = dict(detect(cuebyte))
        else:
            self.chars_enc = {
                "encoding": self.kwargs["characters_encoding"],
                "language": None,
                "confidence": None,
            }

        logger.info(
            "characters encoding: '%s'", self.chars_enc.get("encoding")
        )
        parser = CueParser.from_file(
            filepath, encoding=self.chars_enc.get("encoding")
        )
        self.cue = parser.run()
        self.deflacue_object_handler()
