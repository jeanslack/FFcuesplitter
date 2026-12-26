# FFcuesplitter – FFmpeg-based audio splitter for CDDA images associated with `.cue` files

[![Image](https://img.shields.io/static/v1?label=python&logo=python&message=3.11%20|%203.12%20|%203.13%20|%203.14%20|%203.15&color=blue)](https://www.python.org/downloads/)
[![Python application](https://github.com/jeanslack/FFcuesplitter/actions/workflows/CI.yml/badge.svg)](https://github.com/jeanslack/FFcuesplitter/actions/workflows/CI.yml)

**FFcuesplitter** is a cross-platform CUE sheet splitter built entirely on FFmpeg. It splits large single-file audio images into individual tracks and automatically embeds metadata tags from the associated **`.cue`** sheet. It supports automatic character encoding detection (via `charset-normalizer`) and handles a wide range of input formats—including proprietary formats like APE—without requiring extra audio libraries. It accepts both files and directories as input, supports recursive folder scanning, and can be used either as a Python [API](#using-python) or from the [command line](#using-command-line).

## Features

* Supports a wide variety of input audio formats via FFmpeg (FLAC, WAV, APE, WV, etc.).
* Converts output tracks to `WAV`, `FLAC`, `Ogg`, `Opus`, or `MP3`.
* Supports lossless stream copying (`-c copy`) without re-encoding.
* Processes multiple files and directories in batch mode, with optional recursive search (`-r`).
* Automatically organizes output into collection subdirectories (`Artist/Album/TrackNumber - Title`).
* Automatically embeds metadata tags from the CUE sheet.
* Automatically detects CUE sheet character encoding via [`charset-normalizer`](https://pypi.org/project/charset-normalizer/).
* Optionally deletes original source files after successful splitting.
* Works on Linux, macOS, FreeBSD, and Windows.
* Available both as a Python library and a command-line interface (CLI).

## Requirements

* Python >= 3.11
* [`charset-normalizer`](https://pypi.org/project/charset-normalizer/)
* [`tqdm`](https://pypi.org/project/tqdm/)
* [`FFmpeg`](https://ffmpeg.org/) *(including `ffprobe`)*

## Using Command Line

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

Split multiple `.cue` files in batch mode using the default `.flac` output format:

```bash
ffcuesplitter -i 'inputfile_1.cue' 'inputfile_2.cue' 'inputfile_3.cue'
```

Split tracks into `.ogg` format and save them to a custom directory:

```bash
ffcuesplitter -i '/User/music/collection/inputfile.cue' -f ogg -o 'my_awesome_tracklist'
```

For further information and detailed examples, visit the **[Command Line Usage wiki page](https://github.com/jeanslack/FFcuesplitter/wiki/Command-Line-Usage)**.

---

## Using Python

```python
>>> from ffcuesplitter.cuesplitter import FFCueSplitter
>>> getdata = FFCueSplitter(**kwargs)
>>> tracks = getdata.audiotracks  # Retrieve all parsed track data
>>> getdata.commandargs(tracks)   # Generate FFmpeg command/argument recipes
```

### Retrieving additional data

```python
>>> getdata.probedata      # ffprobe stream data of the source audio files
>>> getdata.cue.meta.data  # Audio CD metadata
```

For further information and detailed examples, visit the **[Usage from Python wiki page](https://github.com/jeanslack/FFcuesplitter/wiki/Usage-from-Python)**.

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

## License and Copyright

Copyleft: (C) 2026 Gianluca Pernigotto   
Author and Developer: Gianluca Pernigotto   
Mail: <jeanlucperni@gmail.com>   
License: GPL3 (see LICENSE file in the source directory)   
