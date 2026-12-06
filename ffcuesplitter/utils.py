"""
Name: utils.py
Purpose: utils used by FFcuesplitter
Platform: all
Writer: jeanslack <jeanlucperni@gmail.com>
license: GPL3
Copyleft: (C) 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
Rev: Dec.06.2026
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

import datetime
import os
import re
import shlex
import sys


def opt_arg(flag: str, val: str | None) -> list[str]:
    """
    Restituisce [flag, val] solo se val non è vuoto,
    altrimenti [] (senza toccare val).
    Utile quando un flag è None, Boolean o vuoto("")

    Gestisce anche flag booleani opzionali (es.
    aggiungere "-vn" solo se una variabile booleana `no_video` è True),
    puoi usare direttamente *("-vn" if no_video else ())
    """
    return [flag, val] if val else []


def split_args(arg_str: str) -> list[str]:
    """
    Splits string on arguments for Popen.
    Return a list of args.

    USAGE example:
            cmdlist = [
            "/usr/bin/ffmpeg",
            *split_args("-y -stats -hide_banner -loglevel info"),
            "-i",
            input_file,
            *split_args(otherargs),
            output_file,
        ]
    """
    if not arg_str:
        return []
    is_posix = sys.platform != "win32"
    parts = shlex.split(arg_str, posix=is_posix)
    if not is_posix:
        return [p.strip('"') for p in parts]
    return parts


def fmtstr(string: str = "") -> str:
    """
    Returns the new formatted string.
    """
    # return string.strip('"')
    return string.strip("'\"")


def sanitize(string: str = "") -> str:
    """
    Makes the passed string consistent and compatible with most
    popular operating system file systems.

    - Replaces slash (/) character with hyphen (-).
    - Removes several meta-characters that may be incompatible
      with filesystems.
    - Normalizes all spaces and tabs along the string.

    Returns the new sanitized string.
    """
    if not isinstance(string, str):
        raise TypeError("Expects Type string only")

    pattern = r"[.'^`~\"#%&*:<>?/\\{|}]"
    cleaned = re.sub(pattern, "", string.replace("/", "-"))
    return " ".join(cleaned.split())


def frames_to_seconds(frames: int | float) -> str:
    """
    Converts frames (10407600) to seconds (236.0) and then
    converts them to a time format string (0:03:56) using datetime.
    """
    secs = frames / 44100
    return str(datetime.timedelta(seconds=secs))


def makeoutputdirs(outputdir: str | os.PathLike[str]) -> None:
    """
    Makes the specified subdirectories in the outputdir.
    """
    try:
        os.makedirs(outputdir, mode=0o777, exist_ok=True)
    except Exception as error:
        raise ValueError(error) from error


def remove_source_file(
    cuef: str | os.PathLike[str],
    audf: str | os.PathLike[str],
) -> bool:
    """
    Remove the CUE file and the original audio file
    from the filesystem. If either one is missing, no
    deletion will be applied.
    Return True if deletion was successful, False otherwise.
    """
    if os.path.isfile(cuef) and os.path.isfile(audf):
        os.remove(cuef)
        os.remove(audf)
        return True
    return False
