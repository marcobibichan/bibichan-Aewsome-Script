# bibichan-Aewsome-Script
A repo for bibichan's useful script

## Audio Lyrics Merger

A Python script that batch processes audio files (m4a/flac/mp3) with embedded timestamped lyrics and merges corresponding .lrc translation files into the lyrics metadata.

### Features

- Supports m4a, flac, and mp3 audio formats
- Handles both line-synced and word-synced lyrics formats
- Intelligent timestamp alignment (within 250ms tolerance)
- Recursive directory processing
- Automatic cleanup of .lrc files after successful merge
- Comprehensive error handling and logging

### Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Process audio files in a directory
python merge_lrc_to_audio.py /path/to/music

# Process multiple directories
python merge_lrc_to_audio.py /path/to/dir1 /path/to/dir2
```

### Documentation

See [example_usage.md](example_usage.md) for detailed usage instructions and examples.
