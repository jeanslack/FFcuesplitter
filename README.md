# FFcuesplitter

[![Python 3.11–3.15](https://img.shields.io/static/v1?label=python&logo=python&message=3.11%20|%203.12%20|%203.13%20|%203.14%20|%203.15&color=blue)](https://www.python.org/downloads/)
[![CI](https://github.com/jeanslack/FFcuesplitter/actions/workflows/CI.yml/badge.svg)](https://github.com/jeanslack/FFcuesplitter/actions/workflows/CI.yml)
[![PyPI](https://img.shields.io/pypi/v/ffcuesplitter)](https://pypi.org/project/ffcuesplitter/)

FFcuesplitter splits a single-file audio image into individual tracks using
the track information in a CUE sheet. It uses FFmpeg and ffprobe, detects CUE
sheet character encoding automatically, and copies CUE metadata to the output
tracks.

It supports `.flac`, `.wav`, `.ape`, `.wv`, and many other formats that your
FFmpeg installation can read. FFcuesplitter runs on Linux, macOS, FreeBSD,
and Windows, and is available as both a command-line tool and a Python API.

## Quick start

1. Install Python 3.11 or newer and FFmpeg (including `ffprobe`).
2. Install FFcuesplitter:

   ```bash
   python3 -m pip install ffcuesplitter
   ```

3. Split an album:

   ```bash
   ffcuesplitter -i "Album.cue"
   ```

This creates a separate audio file for every track next to the CUE sheet,
using FLAC as the default output format.

## Features

* Splits CUE sheets for a wide range of audio formats supported by FFmpeg.
* Writes `WAV`, `FLAC`, `MP3`, `Ogg`, or `Opus` tracks.
* Supports lossless stream copying instead of re-encoding.
* Processes one or more CUE files or directories in batch.
* Finds CUE sheets recursively with `-r`.
* Organizes output by artist and album when requested.
* Embeds CUE metadata, including track title and number.
* Detects CUE sheet character encoding with
  [`charset-normalizer`](https://pypi.org/project/charset-normalizer/).
* Provides a preview-only dry run.
* Can delete the original files only after a successful split.

## Requirements

* Python 3.11 or newer
* FFmpeg and ffprobe

Verify that FFmpeg is available before running FFcuesplitter:

```bash
ffmpeg -version
ffprobe -version
```

Installation commands for FFmpeg depend on your operating system. For example:

```bash
# Ubuntu or Debian
sudo apt install ffmpeg

# macOS with Homebrew
brew install ffmpeg

# FreeBSD
sudo pkg install ffmpeg
```

On Windows, install FFmpeg and add its `bin` directory to `PATH`, or set the
path explicitly with `--ffmpeg-cmd` and `--ffprobe-cmd`.

## Command-line usage

```text
ffcuesplitter -i FILENAMES DIRNAMES [FILENAMES DIRNAMES ...]
              [-r]
              [-f {wav,flac,mp3,ogg,opus}]
              [-o OUTPUTDIR]
              [-del]
              [-c {author+album,author,album}]
              [-ow {ask,never,always}]
              [-ce CHARACTERS_ENCODING]
              [--ffmpeg-cmd URL]
              [--ffmpeg-loglevel {error,warning,info,verbose,debug}]
              [--ffmpeg-add-params='parameters']
              [-p {tqdm,standard}]
              [--ffprobe-cmd URL]
              [--dry]
              [--prg-loglevel {error,warning,info,debug}]
              [-h]
              [--version]
```

### Examples

Split multiple CUE files using the default FLAC output format:

```bash
ffcuesplitter -i 'inputfile_1.cue' 'inputfile_2.cue' 'inputfile_3.cue'
```

Split tracks into Ogg format and save them to another directory:

```bash
ffcuesplitter -i "/music/inputfile.cue" -f ogg -o "/music/output"
```

Search a directory and its subdirectories for CUE sheets:

```bash
ffcuesplitter -i "/music/collection" -r
```

Preview the FFmpeg commands without creating or changing files:

```bash
ffcuesplitter -i "/music/Album.cue" --dry
```

Organize the generated files by artist and album:

```bash
ffcuesplitter -i "/music/Album.cue" -c author+album
```

Useful options include `-f` to select the output format, `-o` to choose the
destination, `-c` to add collection directories, `-ow` to control overwrite
behavior, and `-del` to remove source files after successful processing.
Run `ffcuesplitter --help` for the complete option list. See the
[Command Line Usage wiki page](https://github.com/jeanslack/FFcuesplitter/wiki/Command-Line-Usage)
for more examples.

---

## Python API

The following example parses a CUE sheet, probes the source audio, and
generates FFmpeg recipes for each track:

```python
from ffcuesplitter.cuesplitter import FFCueSplitter

splitter = FFCueSplitter(
    filename="Album.cue",
    outputdir="output",
    outputformat="flac",
)

tracks = splitter.audiotracks
recipes = splitter.commandargs(tracks)

for command, track in recipes["recipes"]:
    print(track["titletrack"])
    print(command)
```

When `dry=True`, `commandargs()` returns shell-ready command strings. Otherwise,
it returns argument lists and track metadata. Retrieved CUE and probe data
remain available through the object:

```python
probedata = splitter.probedata
disc_metadata = splitter.cue.meta.data
```

The
[Usage from Python wiki page](https://github.com/jeanslack/FFcuesplitter/wiki/Usage-from-Python)
documents the remaining constructor options and advanced workflows.

---

## Installation

### From PyPI

```bash
python3 -m pip install ffcuesplitter
```

### Ubuntu PPA

```bash
sudo add-apt-repository ppa:jeanslack/ffcuesplitter
sudo apt update
sudo apt install ffcuesplitter
```

### Debian / Devuan binary package

Download the latest `ffcuesplitter` `.deb` package from the **[Releases page](https://github.com/jeanslack/FFcuesplitter/releases)**.

---

## License

FFcuesplitter is distributed under the
[GNU General Public License v3 or later](LICENSE).

Copyright (C) 2026 Gianluca Pernigotto.
