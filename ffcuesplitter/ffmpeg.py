"""
Name: ffmpeg.py
Purpose: builds arguments for FFmpeg processing.
Compatibility: Python3
Platform: all platforms
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft: (C) 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.06.2026
Code checker: ruff
########################################################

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
   along with FFcuesplitter.  If not, see <http://gnu.org>.
"""

from __future__ import annotations

import logging
import os
import shlex
import subprocess
from collections.abc import Sequence
from typing import Any, ClassVar

from tqdm import tqdm

from ffcuesplitter.exceptions import FFCueSplitterError, FFMpegError
from ffcuesplitter.utils import makeoutputdirs, opt_arg, sanitize, split_args

logger = logging.getLogger(__name__)


class FFMpeg:
    """
    FFMpeg is the base class interface for FFCueSplitter.
    It represents FFmpeg command and arguments with their
    sub-processing. Note: Opus sample rate is always 48kHz for
    fullband audio.
    """

    DATACODECS: ClassVar[dict[str, str]] = {
        "wav": "pcm_s16le -ar 44100",
        "flac": "flac -ar 44100",
        "ogg": "libvorbis -ar 44100",
        "opus": "libopus",
        "mp3": "libmp3lame -ar 44100",
    }

    def __init__(self, **kwargs: Any) -> None:
        """
        Constructor
        """
        self.kwargs: dict[str, Any] = kwargs
        self.outsuffix: str | None = None

    def codec_setup(self, sourcef: str) -> tuple[list[str], str]:
        """
        Returns codec arguments list based on given format.

        Raises:
            FFCueSplitterError from KeyError
            if an unsupported format is given.
        Returns:
            tuple(codec_args, outsuffix)
        """
        add_params = self.kwargs["ffmpeg_add_params"]
        if any(x in add_params for x in ("-c copy", "-c:a copy")):
            self.outsuffix = os.path.splitext(sourcef)[1].lstrip(".")
            return [], self.outsuffix

        try:
            self.outsuffix = str(self.kwargs["outputformat"])
            codec_str = FFMpeg.DATACODECS[self.outsuffix]
        except KeyError as error:
            msgerr = f"Unsupported format '{self.outsuffix}'"
            raise FFCueSplitterError(msgerr) from error

        return ["-c:a", *split_args(codec_str)], self.outsuffix

    def _build_cmdlist(
        self, track: dict[str, Any], total_tracks: int
    ) -> tuple[list[str], str]:
        """
        Builds the FFmpeg command arguments as a list of strings
        and returns both the command list and the output filename.
        """
        codec_args, suffix = self.codec_setup(track["FILE"])
        is_copy = not codec_args

        meters = {
            "tqdm": "-progress pipe:1 -nostats -nostdin",
            "standard": "",
        }
        meter_args = split_args(meters[self.kwargs["progress_meter"]])
        fpath = os.path.join(self.kwargs["dirname"], track["FILE"])
        start_sec = str(round(track["START"] / 44100, 6))

        # Se non siamo in stream-copy, usiamo fast-seek (-ss prima di -i) + -t
        pre_input_args: list[str] = []
        post_input_args: list[str] = []

        if is_copy:
            end_sec = (
                str(round(track["END"] / 44100, 6)) if "END" in track else None
            )
            post_input_args = [
                "-ss",
                start_sec,
                *opt_arg("-to", end_sec),
            ]
        else:
            duration_sec = (
                str(round((track["END"] - track["START"]) / 44100, 6))
                if "END" in track
                else None
            )
            pre_input_args = ["-ss", start_sec]
            post_input_args = opt_arg("-t", duration_sec)

        metadata = {
            "ARTIST": track.get("PERFORMER", ""),
            "ALBUM": track.get("ALBUM", ""),
            "TITLE": track.get("TITLE", ""),
            "TRACK": f"{track['TRACK_NUM']}/{total_tracks}",
            "DISCNUMBER": track.get("DISCNUMBER", ""),
            "GENRE": track.get("GENRE", ""),
            "DATE": track.get("DATE", ""),
            "COMMENT": track.get("COMMENT", ""),
            "DISCID": track.get("DISCID", ""),
        }
        meta_args: list[str] = []
        for key, val in metadata.items():
            meta_args.extend(["-metadata", f"{key}={val}"])

        num = str(track["TRACK_NUM"]).zfill(2)
        trk = track["FILE_TITLE"]
        filetitle = sanitize(trk) or "Untitled"
        name = f"{num} - {filetitle}.{suffix}"
        outpath = os.path.join(self.kwargs["tempdir"], name)

        cmdlist = [
            self.kwargs["ffmpeg_cmd"],
            *opt_arg("-loglevel", self.kwargs["ffmpeg_loglevel"]),
            *meter_args,
            *pre_input_args,
            "-i",
            fpath,
            *post_input_args,
            *meta_args,
            *codec_args,
            *split_args(self.kwargs["ffmpeg_add_params"]),
            "-y",
            outpath,
        ]
        return cmdlist, name

    # def _build_cmdlist(
    #     self, track: dict[str, Any], total_tracks: int
    # ) -> tuple[list[str], str]:
    #     """
    #     Builds the FFmpeg command arguments as a list of strings
    #     and returns both the command list and the output filename.
    #     """
    #     codec_args, suffix = self.codec_setup(track["FILE"])
    #     meters = {
    #         "tqdm": "-progress pipe:1 -nostats -nostdin",
    #         "standard": "",
    #     }
    #     meter_args = split_args(meters[self.kwargs["progress_meter"]])
    #     fpath = os.path.join(self.kwargs["dirname"], track["FILE"])
    #     start_sec = str(round(track["START"] / 44100, 6))
    #     end_sec = (
    #         str(round(track["END"] / 44100, 6)) if "END" in track else None
    #     )
    #
    #     metadata = {
    #         "ARTIST": track.get("PERFORMER", ""),
    #         "ALBUM": track.get("ALBUM", ""),
    #         "TITLE": track.get("TITLE", ""),
    #         "TRACK": f"{track['TRACK_NUM']}/{total_tracks}",
    #         "DISCNUMBER": track.get("DISCNUMBER", ""),
    #         "GENRE": track.get("GENRE", ""),
    #         "DATE": track.get("DATE", ""),
    #         "COMMENT": track.get("COMMENT", ""),
    #         "DISCID": track.get("DISCID", ""),
    #     }
    #     meta_args: list[str] = []
    #     for key, val in metadata.items():
    #         meta_args.extend(["-metadata", f"{key}={val}"])
    #
    #     num = str(track["TRACK_NUM"]).zfill(2)
    #     trk = track["FILE_TITLE"]
    #     filetitle = sanitize(trk) or "Untitled"
    #     name = f"{num} - {filetitle}.{suffix}"
    #     outpath = os.path.join(self.kwargs["tempdir"], name)
    #
    #     cmdlist = [
    #         self.kwargs["ffmpeg_cmd"],
    #         *opt_arg("-loglevel", self.kwargs["ffmpeg_loglevel"]),
    #         *meter_args,
    #         "-i",
    #         fpath,
    #         "-ss",
    #         start_sec,
    #         *opt_arg("-to", end_sec),
    #         *meta_args,
    #         *codec_args,
    #         *split_args(self.kwargs["ffmpeg_add_params"]),
    #         "-y",
    #         outpath,
    #     ]
    #     return cmdlist, name

    @staticmethod
    def _format_cmd_recipe(cmdlist: list[str]) -> str:
        """
        Converts a command list into a shell-escaped string recipe.
        """
        if os.name == "nt":
            return subprocess.list2cmdline(cmdlist)
        return shlex.join(cmdlist)

    def commandargs(
        self, audiotracks: Sequence[dict[str, Any]]
    ) -> dict[str, list[tuple[str, dict[str, Any]]]]:
        """
        Builds the FFmpeg command argument string and assigns
        the corresponding duration and name to each audio track.

        It expects a sequence type object.

        Returns:
            dict(recipes)
        """
        data: list[tuple[str, dict[str, Any]]] = []
        total_tracks = len(audiotracks)

        for track in audiotracks:
            cmdlist, name = self._build_cmdlist(track, total_tracks)
            cmd_str = self._format_cmd_recipe(cmdlist)
            args = (
                cmd_str,
                {"duration": track["DURATION"], "titletrack": name},
            )
            data.append(args)

        return {"recipes": data}

    def command_runner(
        self, arg: str | list[str], secs: float
    ) -> list[str] | None:
        """
        Redirect to required runner. Note: tqdm command args
        is slightly different from standard command args because
        tqdm adds `-progress pipe:1 -nostats -nostdin` to arguments,
        see `meters` on `_build_cmdlist`.
        This method must return if the `dry` keyword arg is true.
        """
        cmdargs = split_args(arg) if isinstance(arg, str) else arg

        if self.kwargs["progress_meter"] == "tqdm":
            if self.kwargs["dry"]:
                return cmdargs
            self.run_ffmpeg_command_with_progress(cmdargs, secs)

        elif self.kwargs["progress_meter"] == "standard":
            if self.kwargs["dry"]:
                return cmdargs
            self.run_ffmpeg_command(cmdargs)
        return None

    def run_ffmpeg_command_with_progress(
        self, cmd: list[str], seconds: float
    ) -> None:
        """
        Run FFmpeg sub-processing showing a tqdm progress meter
        for each loop. Also writes a log file to the output
        destination directory.

        Raises:
            FFMpegError
        Returns:
            None
        """
        makeoutputdirs(self.kwargs["outputdir"])
        progbar = tqdm(total=100, unit="s", dynamic_ncols=True)
        progbar.clear()
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        sep = (
            f"\nFFcuesplitter Command: {self._format_cmd_recipe(cmd)}\n"
            f"=======================================================\n\n"
        )

        try:
            with open(self.kwargs["logtofile"], "a", encoding="utf-8") as log:
                log.write(sep)
                with subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=log,
                    bufsize=1,
                    encoding="utf-8",
                    errors="replace",
                    universal_newlines=True,
                    creationflags=creationflags,
                ) as proc:
                    if proc.stdout is not None:
                        for output in proc.stdout:
                            if "out_time_ms" in output:
                                val = output.split("=", 1)[1].strip()
                                if val.isdigit() and seconds > 0:
                                    s_proc = int(val) / 1_000_000
                                    percent = s_proc / seconds * 100
                                    progbar.update(round(percent) - progbar.n)

                    retcode = proc.wait()
                    if retcode != 0:
                        logger.error(
                            "Popen proc.wait() Exit status %s", retcode
                        )
                        raise FFMpegError(
                            f"ffmpeg FAILED with exit code {retcode}"
                        )
        except OSError as err:
            raise FFMpegError(f"{err}") from err
        except KeyboardInterrupt as err:
            msg = "[KeyboardInterrupt] FFmpeg process failed."
            raise FFMpegError(msg) from err
        finally:
            progbar.close()

    def run_ffmpeg_command(self, cmd: list[str]) -> None:
        """
        Run FFmpeg sub-processing with stderr output to console.
        The output depending on the ffmpeg loglevel option.

        Raises:
            FFMpegError
        Returns:
            None
        """
        makeoutputdirs(self.kwargs["outputdir"])
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        sep = (
            f"\nFFcuesplitter Command: {self._format_cmd_recipe(cmd)}\n"
            f"=======================================================\n\n"
        )
        with open(self.kwargs["logtofile"], "a", encoding="utf-8") as log:
            log.write(sep)
        try:
            subprocess.run(
                cmd,
                check=True,
                shell=False,
                encoding="utf-8",
                errors="replace",
                creationflags=creationflags,
            )
        except FileNotFoundError as err:
            raise FFMpegError(f"{err}") from err
        except subprocess.CalledProcessError as err:
            raise FFMpegError(f"ffmpeg FAILED: {err}") from err
        except KeyboardInterrupt as err:
            msg = "[KeyboardInterrupt] FFmpeg process failed."
            raise FFMpegError(msg) from err
