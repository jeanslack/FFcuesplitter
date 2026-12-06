"""
Name: str_utils.py (module)
Purpose: module for cosmetic output console in ANSI sequences
Writer: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft: (C) 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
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
    along with FFcuesplitter.  If not, see <http://gnu.org>.
"""

from __future__ import annotations


def msgdebug(
    head: str = "",
    info: str | None = None,
    warn: str | None = None,
    err: str | None = None,
    tail: str = "",
) -> None:
    """
    Print debug messages:
    ``head`` can be used for additional custom string to use
             at the beginning of the string.
    ``tail`` can be used for additional custom string to use
             at the end of the string.
    ``info`` print in blue color, ``warn`` print in yellow color
    ``err`` print in red color.
    """
    if info:
        print(f"{head}\033[32;1mINFO:\033[0m {info}{tail}")
    elif warn:
        print(f"{head}\033[33;1mWARNING:\033[0m {warn}{tail}")
    elif err:
        print(f"{head}\033[31;1mERROR:\033[0m {err}{tail}")


def msgcolor(
    head: str = "",
    orange: str | None = None,
    green: str | None = None,
    azure: str | None = None,
    tail: str = "",
) -> None:
    """
    Print information messages by explicitly
    choosing the name of the color to be displayed:
    ``head`` can be used for additional custom string to use
             at the beginning of the string.
    ``tail`` can be used for additional custom string to use
             at the end of the string.
    """
    if orange:
        print(f"{head}\033[33;1m{orange}\033[0m{tail}")
    elif green:
        print(f"{head}\033[32;1m{green}\033[0m{tail}")
    elif azure:
        print(f"{head}\033[34;1m{azure}\033[0m{tail}")


def msgend(
    done: str | bool | None = None, abort: str | bool | None = None
) -> None:
    """
    Print status messages at the end of the tasks.
    """
    if done:
        print("\033[32;1mFinished!\033[0m\n")
    elif abort:
        print("\033[31;1mAbort!\033[0m\n")


def msg(message: str) -> None:
    """
    Print any string messages.
    """
    print(message)
