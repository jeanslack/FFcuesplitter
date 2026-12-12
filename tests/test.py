"""
Purpose: Contains test cases for the FFCueSplitter object.
Rev: Dec.06.2026
"""

from __future__ import annotations

import os
import sys
import unittest

PATH = os.path.realpath(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(PATH)))

from ffcuesplitter.cuesplitter import FFCueSplitter  # noqa: E402
from ffcuesplitter.exceptions import FFCueSplitterError, InvalidFileError  # noqa: E402

WORKDIR = os.path.dirname(PATH)
FILECUE_ASCII = os.path.join(WORKDIR, "Three Samples_ASCII.cue")
FILECUE_ISO = os.path.join(WORKDIR, "Three Samples_ISO-8859-1.cue")
MALFORMED_STR = os.path.join(WORKDIR, "Malformed_titles_and comment.cue")
OUTFORMAT = "flac"
OVERWRITE = "always"


class ParserCueSheetTestCase(unittest.TestCase):
    """
    Test case to get data from cue sheet file.
    """

    def setUp(self) -> None:
        """
        Method called to prepare the test fixture.
        """
        self.args = {
            "outputdir": os.path.dirname(FILECUE_ISO),
            "outputformat": OUTFORMAT,
            "overwrite": OVERWRITE,
            "testpatch": True,
        }

    def test_invalid_file(self) -> None:
        """
        Test to assert InvalidFileError exception.
        """
        fname = {"filename": "/invalid/file.cue"}

        with self.assertRaises(InvalidFileError):
            FFCueSplitter(**(self.args | fname))

    def test_tracks_with_iso_file_encoding(self) -> None:
        """
        Test cuefile parsing with ISO-8859-1 encoding.
        """
        args = {"filename": FILECUE_ISO, "characters_encoding": "ISO-8859-1"}
        split = FFCueSplitter(**(self.args | args))
        tracks = split.audiotracks

        self.assertEqual(tracks[0]["FILE"], "Three Samples.flac")
        self.assertEqual(tracks[0]["END"], 88200)
        self.assertEqual(tracks[1]["END"], 176400)
        self.assertEqual(tracks[2]["START"], 176400)
        self.assertEqual(
            tracks[2]["TITLE"],
            "500 Hz, ISO-8859-1 (è, é, ì, ò, à, ç, °)",
        )

    def test_tracks_with_ascii_file_encoding(self) -> None:
        """
        Test cuefile parsing with ASCII encoding.
        """
        fname = {"filename": FILECUE_ASCII, "characters_encoding": "utf-8"}
        split = FFCueSplitter(**(self.args | fname))
        tracks = split.audiotracks

        self.assertEqual(tracks[0]["START"], 0)
        self.assertEqual(tracks[1]["START"], 88200)
        self.assertEqual(tracks[2]["DURATION"], 2.0)
        self.assertEqual(tracks[2]["ALBUM"], "Test Samples ASCII")

    def test_decoupled_probe_audio_sources(self) -> None:
        """
        Test auto_probe=False and explicit probe_audio_sources() call.
        """
        args = {
            "filename": FILECUE_ASCII,
            "characters_encoding": "utf-8",
            "auto_probe": False,
        }
        split = FFCueSplitter(**(self.args | args))

        # Prima della chiamata a probe_audio_sources()
        self.assertEqual(len(split.audiotracks), 3)
        self.assertNotIn("DURATION", split.audiotracks[0])
        self.assertEqual(split.probedata, [])

        # Dopo la chiamata a probe_audio_sources()
        tracks = split.probe_audio_sources()
        self.assertEqual(tracks[0]["DURATION"], 2.0)
        self.assertEqual(tracks[2]["DURATION"], 2.0)

    def test_skip_tracks_exceeding_duration(self) -> None:
        """
        Test that tracks starting beyond source duration are skipped.
        """
        args = {
            "filename": FILECUE_ASCII,
            "characters_encoding": "utf-8",
            "auto_probe": False,
        }
        split = FFCueSplitter(**(self.args | args))
        # Simulate track 3 starting at 10.0s (beyond 6.0s testpatch duration)
        split.audiotracks[2]["START"] = 10 * 44100

        tracks = split.probe_audio_sources()
        self.assertEqual(len(tracks), 2)
        self.assertEqual(tracks[0]["DURATION"], 2.0)
        self.assertEqual(tracks[1]["DURATION"], 4.0)

    def test_all_tracks_exceeding_duration(self) -> None:
        """
        Test FFCueSplitterError when all tracks exceed source duration.
        """
        args = {
            "filename": FILECUE_ASCII,
            "characters_encoding": "utf-8",
            "auto_probe": False,
        }
        split = FFCueSplitter(**(self.args | args))
        for idx, track in enumerate(split.audiotracks, start=1):
            track["START"] = (6 + idx) * 44100

        with self.assertRaises(FFCueSplitterError):
            split.probe_audio_sources()


class FFmpegArgumentsTestCase(unittest.TestCase):
    """
    Test case to get data from FFmpeg arguments building.
    """

    def setUp(self) -> None:
        """
        Method called to prepare the test fixture.
        """
        self.args = {
            "outputdir": os.path.dirname(FILECUE_ISO),
            "outputformat": OUTFORMAT,
            "overwrite": OVERWRITE,
            "dry": True,
            "testpatch": True,
            "characters_encoding": "utf-8",
        }

    def test_ffmpeg_arguments(self) -> None:
        """
        Test argument strings and titletrack names.
        """
        fname = {"filename": FILECUE_ASCII}
        split = FFCueSplitter(**(self.args | fname))
        split.kwargs["tempdir"] = os.path.abspath(".")
        tracks = split.audiotracks
        data = split.commandargs(tracks)

        if self.args.get("dry", False):
            self.assertIsInstance(data["recipes"][0][0], str)
            self.assertEqual(data["recipes"][0][0].split()[0], "ffmpeg")
        else:
            self.assertIsInstance(data["recipes"][0][0], list)
            self.assertEqual(data["recipes"][0][0][0], "ffmpeg")

        self.assertEqual(
            data["recipes"][0][1]["titletrack"],
            "01 - 300 Hz, ASCII.flac",
        )
        self.assertEqual(
            data["recipes"][1][1]["titletrack"],
            "02 - 400 Hz, ASCII.flac",
        )
        self.assertEqual(
            data["recipes"][2][1]["titletrack"],
            "03 - 500 Hz, ASCII (è, é, ì, ò, à, ç, °).flac",
        )

    def test_track_durations(self) -> None:
        """
        Test durations of the tracks in seconds.
        """
        fname = {"filename": FILECUE_ASCII}
        split = FFCueSplitter(**(self.args | fname))
        split.kwargs["tempdir"] = os.path.abspath(".")
        tracks = split.audiotracks
        data = split.commandargs(tracks)
        self.assertEqual(data["recipes"][0][1]["duration"], 2.0)
        self.assertEqual(data["recipes"][1][1]["duration"], 2.0)
        self.assertEqual(data["recipes"][2][1]["duration"], 2.0)


class MalformedStringsTestCase(unittest.TestCase):
    """
    Test case to prove the parser's effectiveness with
    malformed CUE file strings.
    """

    def setUp(self) -> None:
        """
        Method called to prepare the test fixture.
        """
        self.args = {
            "outputdir": os.path.dirname(MALFORMED_STR),
            "outputformat": OUTFORMAT,
            "overwrite": OVERWRITE,
            "dry": True,
            "testpatch": True,
            "characters_encoding": "utf-8",
        }

    def test_metadata_title_tracks(self) -> None:
        """
        Tests the parser's effectiveness on malformed titles to
        be added to the `-metadata` arguments passed to FFmpeg.
        """
        fname = {"filename": MALFORMED_STR}
        split = FFCueSplitter(**(self.args | fname))
        split.kwargs["tempdir"] = os.path.abspath(".")
        tracks = split.audiotracks
        self.assertEqual(
            tracks[0].get("TITLE", ""),
            "This is a 'Malformed title",
        )
        self.assertEqual(
            tracks[1].get("TITLE", ""),
            'Another two seconds of "malformed TITLE',
        )
        self.assertEqual(
            tracks[2].get("TITLE", ""),
            'Again? Yes", \'unfortunately\', "another malformed" title.',
        )

    def test_metadata_comment(self) -> None:
        """
        Tests the parser's effectiveness on malformed comment to
        be added to the `-metadata` argument passed to FFmpeg.
        """
        fname = {"filename": MALFORMED_STR}
        split = FFCueSplitter(**(self.args | fname))
        split.kwargs["tempdir"] = os.path.abspath(".")
        tracks = split.audiotracks
        self.assertEqual(
            tracks[0].get("COMMENT", ""),
            "Test with \"malformed COMMENT\" and 'some' malformed 'TITLE",
        )


def main() -> None:
    """
    Run tests.
    """
    unittest.main()


if __name__ == "__main__":
    main()
