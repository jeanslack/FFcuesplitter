"""
First release: January 28 2023

Name: user_service.py
Purpose: Services for the end user.
Platform: all
Writer: jeanslack <jeanlucperni@gmail.com>
license: GPL3
Copyleft: (C) 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
Rev: Dec.05.2026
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

import logging
import os
import shutil
import tempfile
from collections.abc import Sequence

from ffcuesplitter.cuesplitter import FFCueSplitter
from ffcuesplitter.exceptions import FFCueSplitterError
from ffcuesplitter.utils import makeoutputdirs, remove_source_file

logger = logging.getLogger(__name__)


class FileSystemOperations(FFCueSplitter):
    """
    This is a subclass derived from the `FFCueSplitter` class.
    It implements a convenient interface for file system
    operations, such as overwrite checking functionality for
    file destinations, writing files in a temporary context,
    move files from temporary directory to output directory.
    There is also a specific method for dry mode.

    USAGE:
        >>> from ffcuesplitter.user_service import FileSystemOperations
        >>> split = FileSystemOperations(**kwargs)
        >>> if split.kwargs['dry']:
        >>>     split.dry_run_mode()
        >>> else:
        >>>     overw = split.check_for_overwriting()
        >>>     if not overw:
        >>>         split.work_on_temporary_directory()

    For the arguments meaning see `FFCueSplitter` class
    of the `cuesplitter` module on `ffcuesplitter` package.

    Also, visit the wiki page at:
    https://github.com
    """

    def del_orig_files(self) -> bool:
        """
        Remove the CUE file and the original audio file
        from the filesystem. If either one is missing, no
        deletion will be applied.
        Return True if deletion was successful, False otherwise.
        """
        cuef = self.kwargs["filename"]
        audf = self.audiosource
        if not audf:
            logger.warning("File deletion failed, audio source is missing")
            return False

        ret = bool(remove_source_file(cuef, audf))
        if ret:
            logger.info("Deleting CUE file: '%s'", cuef)
            logger.info("Deleting audio source file: '%s'", audf)
        else:
            logger.warning("File deletion failed, source files are missing")
        return ret

    # -------------------------------------------------------------#

    def dry_run_mode(self) -> None:
        """
        Lists recipes in dry run mode.
        """
        self.kwargs["tempdir"] = self.kwargs["outputdir"]
        recipes = self.commandargs(self.audiotracks)
        for args in recipes["recipes"]:
            logger.info("%s\n", args[0])

    # -------------------------------------------------------------#

    def check_for_overwriting(self) -> bool:
        """
        Checking user options for overwriting files.
        """
        outputdir = self.kwargs["outputdir"]
        overwr = self.kwargs["overwrite"]

        if overwr == "always":
            logger.info(
                "Overwrite existing file because "
                "you specified the 'always' option"
            )
            return False

        if overwr == "never":
            logger.info(
                "Do not overwrite any files because "
                "you specified 'never' option"
            )
            return True

        tracks_to_keep = []
        for idx, data in enumerate(self.audiotracks):
            track_num = str(data["TRACK_NUM"]).zfill(2)
            track = (
                f"{track_num} - {data['FILE_TITLE']}"
                f".{self.kwargs['outputformat']}"
            )
            pathfile = os.path.join(outputdir, track)

            if os.path.exists(pathfile):
                if overwr in ("n", "N", "y", "Y", "ask"):
                    while True:
                        logger.warning("File already exists: '%s'", pathfile)
                        overwr = input(
                            "\033[33;1mOverwrite? [Y/n/always/never]\033[0m > "
                        )
                        if overwr in ("Y", "y", "n", "N", "always", "never"):
                            break
                        logger.error("Invalid option '%s'", overwr)

                if overwr == "never":
                    logger.info(
                        "Do not overwrite any files because "
                        "you specified 'never' option"
                    )
                    return True

            if overwr in ("n", "N"):
                continue

            if overwr == "always":
                logger.info(
                    "Overwrite existing file because "
                    "you specified the 'always' option"
                )
                self.audiotracks = tracks_to_keep + self.audiotracks[idx:]
                return False

            tracks_to_keep.append(data)

        self.audiotracks = tracks_to_keep
        return False

    # -------------------------------------------------------------#

    def move_files_to_outputdir(self) -> None:
        """
        All files are processed in a /temp dir. After the split
        operation is complete, all tracks are moved from /temp dir
        to output dir.

        Raises:
            FFCueSplitterError
        Returns:
            None
        """
        outputdir = self.kwargs["outputdir"]
        logger.info("Move files to: '%s'", os.path.abspath(outputdir))

        for track in os.listdir(self.kwargs["tempdir"]):
            try:
                shutil.move(
                    os.path.join(self.kwargs["tempdir"], track),
                    os.path.join(outputdir, track),
                )
            except Exception as error:
                raise FFCueSplitterError(error) from error

    # -------------------------------------------------------------#

    @staticmethod
    def _create_temp_dir(outputdir: str) -> tempfile.TemporaryDirectory[str]:
        """
        Creates a temporary directory inside `outputdir` so that moving
        files uses an instant same-filesystem rename. Falls back to the
        system temporary directory if `outputdir` does not support it.
        """
        try:
            return tempfile.TemporaryDirectory(
                prefix=".ffcuesplitter_",
                dir=outputdir,
            )
        except OSError as err:
            logger.warning(
                "Could not create temp dir in '%s' (%s); "
                "falling back to system temp dir.",
                outputdir,
                err,
            )
            return tempfile.TemporaryDirectory(prefix="ffcuesplitter_")

    def work_on_temporary_directory(self) -> None:
        """
        Automates the work in a temporary context using tempfile.

        Raises:
            FFCueSplitterError
        Returns:
            None
        """
        if not self.audiotracks:
            raise FFCueSplitterError("No audio tracks")

        outputdir = self.kwargs["outputdir"]
        try:
            makeoutputdirs(outputdir)
        except ValueError as err:
            raise FFCueSplitterError(
                f"Unable to create output directory '{outputdir}': {err}"
            ) from err

        with self._create_temp_dir(outputdir) as tmpdir:
            self.kwargs["tempdir"] = tmpdir
            recipes = self.commandargs(self.audiotracks)

            logger.info("Temporary Target: '%s'", self.kwargs["tempdir"])
            logger.info("Extracting audio tracks (type Ctrl+c to stop):")

            total = len(recipes["recipes"])
            for count, args in enumerate(recipes["recipes"], start=1):
                logger.info(
                    'Write Track %d/%d >> "%s" ...',
                    count,
                    total,
                    args[1]["titletrack"],
                )
                self.command_runner(args[0], args[1]["duration"])

            logger.info("...done extracting")
            self.move_files_to_outputdir()
            if self.kwargs["del_orig_files"]:
                self.del_orig_files()


class FileFinder:
    """
    Finds and collect files based on one or more suffixes in
    a given pathnames list. Features methods for recursive and
    non-recursive searching.

    Constructor:

        ff = FileFinder(target=str('pathnames'))
        or
        ff = FileFinder(target=list('pathnames',))

    Available methods:

        - find_files(suffix=str or list of ('.suffix',))
        - find_files_recursively(suffix=str or list of ('.suffix',))

    Always returns a dictionary with three keys:
    `FOUND`, `DISCARDED`, `INEXISTENT` with lists as values.

    If filenames are given instead of dirnames, they will be
    returned with the `DISCARDED` key. If non-existent filenames
    or dirnames are given, they will be returned with the
    `INEXISTENT` key. All files found will be returned with
    the FOUND key.
    """

    def __init__(self, target: str | Sequence[str] = "") -> None:
        """
        target: Expects a str('pathdir') or a sequence of ('pathdirs',)
        """
        self.filtered: list[str] = []
        self.rejected: list[str] = []
        self.nonexistent: list[str] = []
        self.target: Sequence[str] = (
            (target,) if isinstance(target, str) else target
        )

    # -------------------------------------------------------------#

    def find_files_recursively(
        self, suffix: str | Sequence[str] = ""
    ) -> dict[str, list[str]]:
        """
        Find files in recursive mode.
        suffix: Expects a str(.suffix) or a sequence of (.suffixes,)
        Returns: dict
        """
        self.filtered = []
        self.rejected = []
        self.nonexistent = []
        suffixes = (suffix,) if isinstance(suffix, str) else tuple(suffix)

        for target_dir in self.target:
            if not os.path.exists(target_dir):
                self.nonexistent.append(target_dir)
                continue

            if not os.path.isdir(target_dir):
                self.rejected.append(target_dir)
                continue

            for root, _, allfiles in os.walk(target_dir):
                for filename in allfiles:
                    if os.path.splitext(filename)[1] in suffixes:
                        self.filtered.append(os.path.join(root, filename))

        return {
            "FOUND": self.filtered,
            "DISCARDED": self.rejected,
            "INEXISTENT": self.nonexistent,
        }

    # -------------------------------------------------------------#
    def find_files(
        self, suffix: str | Sequence[str] = ""
    ) -> dict[str, list[str]]:
        """
        Find files in non-recursive mode.
        suffix: Expects a str(.suffix) or a sequence of (.suffixes,)
        Returns: dict
        """
        self.filtered = []
        self.rejected = []
        self.nonexistent = []
        suffixes = (suffix,) if isinstance(suffix, str) else tuple(suffix)

        for target_dir in self.target:
            if not os.path.exists(target_dir):
                self.nonexistent.append(target_dir)
                continue

            if not os.path.isdir(target_dir):
                self.rejected.append(target_dir)
                continue

            for filename in os.listdir(target_dir):
                if os.path.splitext(filename)[1] in suffixes:
                    self.filtered.append(os.path.join(target_dir, filename))

        return {
            "FOUND": self.filtered,
            "DISCARDED": self.rejected,
            "INEXISTENT": self.nonexistent,
        }
