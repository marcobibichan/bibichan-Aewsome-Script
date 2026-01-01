# Audio Lyrics Merger - Usage Guide

## Installation

Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Basic Usage

Process audio files in a directory:

```bash
python merge_lrc_to_audio.py /path/to/music
```

Process multiple directories:

```bash
python merge_lrc_to_audio.py /path/to/dir1 /path/to/dir2
```

Process only top-level files (non-recursive):

```bash
python merge_lrc_to_audio.py /path/to/music --no-recursive
```

Enable debug logging:

```bash
python merge_lrc_to_audio.py /path/to/music --debug
```

## How It Works

### File Matching

The script searches for audio files (`.m4a`, `.flac`, `.mp3`) and pairs them with `.lrc` files of the same name:

- `song.mp3` ↔ `song.lrc`
- `track.flac` ↔ `track.lrc`
- `audio.m4a` ↔ `audio.lrc`

### Lyrics Formats

#### Line-Synced Format
Simple timestamp format with one timestamp per line:
```
[00:26.09]君はケンカした夜に公園で泣いてるんだってね
[00:30.15]僕も見捨てないよ
```

#### Word-Synced Format
Complex format with word-level timestamps:
```
[00:00.96]<00:00.96>word1<00:02.35>word2<00:03.73>word3
[00:05.20]<00:05.20>another<00:06.10>line
```

### Timestamp Alignment

The script aligns LRC translation timestamps with original lyrics timestamps:

1. **Within 250ms**: If an LRC timestamp is within 250ms of an original timestamp (rounded down), it uses the original timestamp
2. **More than 250ms away**: It rounds down to the next lower original timestamp

### Merge Example

**Original Lyrics:**
```
[00:26.09]君はケンカした夜に公園で泣いてるんだってね
[00:30.15]僕も見捨てないよ
```

**LRC Translation:**
```
[00:27.20]吵完架的夜裡 / [00:32.42]你在公園哭個不停
[00:30.10]我也不會拋棄你
```

**Merged Result:**
```
[00:26.09]君はケンカした夜に公園で泣いてるんだってね
[00:26.09]吵完架的夜裡 / 你在公園哭個不停
[00:30.15]僕も見捨てないよ
[00:30.15]我也不會拋棄你
```

## Command-Line Options

- `input_dirs`: One or more directories containing audio files (required)
- `--no-recursive`: Disable recursive search of subdirectories
- `--debug`: Enable debug-level logging for troubleshooting

## Output

The script provides detailed logging:

- **INFO**: Successful operations and file processing
- **WARNING**: Skipped files (missing LRC, no lyrics, etc.)
- **ERROR**: Failed operations with details
- **DEBUG**: Detailed information (when `--debug` is enabled)

### Summary

After processing, the script displays:
- Number of successfully processed files
- Number of skipped files
- Number of errors
- Total files processed

## Features

- ✅ Supports m4a, flac, and mp3 formats
- ✅ Handles both line-synced and word-synced lyrics
- ✅ Preserves original lyrics format
- ✅ Recursive directory search
- ✅ Timestamp alignment with configurable tolerance
- ✅ Automatic cleanup of LRC files after successful processing
- ✅ Comprehensive error handling and logging
- ✅ Dry-run logging (skips files if issues detected)

## Error Handling

The script handles various error conditions gracefully:

- Missing `.lrc` files: Skips with a warning
- Malformed LRC timestamps: Logs warning and continues
- Missing lyrics in audio: Skips with a warning
- Tag write failures: Logs error and continues with next file
- Encoding issues: Handles gracefully with fallback
