"""
Name: ffprobe.py
Purpose: simple cross-platform wrap for ffprobe
Compatibility: Python3
Platform: all
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft: (C) 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.12.2026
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
   along with FFcuesplitter.  If not, see <http://www.gnu.org/licenses/>.
"""

from __future__ import annotations

import json
import os
import subprocess
from typing import Any

from ffcuesplitter.exceptions import FFProbeError


def ffprobe(filename: str, cmd: str = "ffprobe") -> dict[str, Any]:
    """
    Run ffprobe subprocess on the specified file.

    Raises:
        `FFProbeError` from `OSError` or invalid JSON output.
        `FFProbeError` if `error` from `subprocess.run`.
        `FFProbeError` if the given file is invalid.
    Return:
        A JSON representation of the ffprobe output.
    Usage:
        >>> from ffcuesplitter.ffprobe import ffprobe
        >>> probe = ffprobe(filename, cmd='/usr/bin/ffprobe')
    """
    args = [
        cmd,
        "-hide_banner",
        "-loglevel",
        "error",
        "-select_streams",
        "a:0",
        "-show_entries",
        (
            "format=filename,format_name,duration:stream=codec_long_name,"
            "codec_type,sample_fmt,sample_rate,channel_layout"
        ),
        "-of",
        "json",
        "-i",
        filename,
    ]
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    unchunkable = (
        f'"{filename}"\nffprobe: Invalid or non-splittable source file'
    )

    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=creationflags,
            check=False,
        )
    except OSError as excepterr:
        raise FFProbeError(excepterr) from excepterr

    if proc.returncode != 0 or proc.stderr:
        raise FFProbeError(f"ffprobe: {proc.stderr.strip()}")

    if not proc.stdout:
        raise FFProbeError(unchunkable)

    try:
        data: dict[str, Any] = json.loads(proc.stdout)
    except json.JSONDecodeError as excepterr:
        raise FFProbeError(
            f"ffprobe: Invalid JSON output: {excepterr}"
        ) from excepterr

    dur = data.get("format", {}).get("duration")

    if not data.get("streams"):
        raise FFProbeError(unchunkable)

    try:
        if dur is None or float(dur) <= 0:
            raise FFProbeError(unchunkable)
    except (ValueError, TypeError) as excepterr:
        raise FFProbeError(unchunkable) from excepterr

    return data
