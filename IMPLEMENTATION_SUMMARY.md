# Audio Lyrics Merger - Implementation Summary

## Overview

A Python script that batch processes audio files (m4a/flac/mp3) with embedded timestamped lyrics and merges corresponding .lrc translation files into the lyrics metadata.

## Files Created

### 1. `merge_lrc_to_audio.py` (Main Script)
**Lines of Code:** 574

**Key Functions:**
- `timestamp_to_ms()` - Convert timestamp components to milliseconds
- `ms_to_timestamp()` - Convert milliseconds to LRC timestamp format
- `parse_lrc_timestamp()` - Parse LRC timestamp string to milliseconds
- `parse_lrc_file()` - Parse LRC file into dictionary structure
- `detect_lyrics_format()` - Determine line-synced vs word-synced format
- `parse_audio_lyrics()` - Extract lyrics from audio metadata
- `find_closest_original_timestamp()` - Core timestamp alignment logic
- `merge_lyrics()` - Merge translation LRC with original lyrics
- `get_lyrics_from_audio()` - Read lyrics from audio file (m4a/flac/mp3)
- `write_lyrics_to_audio()` - Write lyrics back to audio file
- `process_audio_file()` - Process single audio file
- `process_directory()` - Batch process directory
- `main()` - CLI entry point

**Features:**
- Supports m4a, flac, and mp3 formats using mutagen library
- Handles line-synced format: `[00:26.09]lyrics text`
- Handles word-synced format: `[00:00.96]<00:00.96>word1<00:02.35>word2`
- Intelligent timestamp alignment with 250ms tolerance
- Preserves original lyrics format type
- Recursive directory processing
- Automatic .lrc file deletion after successful merge
- Comprehensive error handling and logging

### 2. `test_lrc_merger.py` (Unit Tests)
**Lines of Code:** 257

**Test Coverage:**
- Timestamp parsing (mm:ss.ms format)
- Millisecond to timestamp conversion
- Format detection (line-synced vs word-synced)
- Timestamp alignment logic with 250ms tolerance
- Lyrics merge logic with realistic examples
- Word-synced format preservation

**All Tests:** ✅ PASSING

### 3. `integration_test.py` (Edge Case Tests)
**Lines of Code:** 188

**Test Scenarios:**
- Empty LRC files
- Invalid LRC lines (no timestamps)
- Multiple timestamps in one LRC line
- Timestamp boundary cases (exactly at 250ms tolerance)
- Very small timestamps (near 0)
- Large timestamps (multiple minutes)
- LRC with no matching timestamps

**All Tests:** ✅ PASSING

### 4. `requirements.txt`
Dependencies:
```
mutagen>=1.47.0
```

### 5. `example_usage.md`
Comprehensive documentation including:
- Installation instructions
- Basic usage examples
- How the matching and pairing works
- Lyrics format explanations
- Timestamp alignment logic with examples
- Command-line options reference
- Output and logging details
- Feature list
- Error handling details

### 6. `README.md`
Updated with:
- Project overview
- Quick start guide
- Feature highlights
- Links to detailed documentation

### 7. `.gitignore`
Standard Python gitignore covering:
- Byte-compiled files
- Virtual environments
- IDE configurations
- OS-specific files
- Test files (excluding test_lrc_merger.py and integration_test.py)

## Technical Implementation Details

### Timestamp Alignment Algorithm

```python
def find_closest_original_timestamp(lrc_timestamp_ms, original_timestamps, tolerance_ms=250):
    """
    1. If LRC timestamp is within 250ms of an original timestamp (rounded down): use original
    2. If more than 250ms away: round down to next lower original timestamp
    3. If before all original timestamps: use the earliest one
    """
```

### Merge Logic

1. Parse original lyrics from audio metadata
2. Parse LRC translation file
3. Detect format type (line-synced or word-synced)
4. For each LRC timestamp:
   - Find matching original timestamp using alignment algorithm
   - Append translation line under original line
5. Write merged lyrics back to audio file
6. Delete .lrc file on success

### Format Handling

**Line-synced:**
- Original: `[00:26.09]君はケンカした夜に公園で泣いてるんだってね`
- LRC: `[00:27.20]吵完架的夜裡 你在公園哭個不停`
- Merged: 
  ```
  [00:26.09]君はケンカした夜に公園で泣いてるんだってね
  [00:26.09]吵完架的夜裡 你在公園哭個不停
  ```

**Word-synced:**
- Original: `[00:00.96]<00:00.96>Hello<00:01.50>world`
- LRC: `[00:01.00]你好世界`
- Merged:
  ```
  [00:00.96]<00:00.96>Hello<00:01.50>world
  [00:00.96]你好世界
  ```

**Note:** Translation lines use line-synced format even when merging into word-synced lyrics, as word-level markers cannot be reliably preserved in translations.

### Error Handling

- **Missing .lrc file**: Skip with warning
- **Malformed LRC timestamps**: Log warning and skip line
- **No lyrics in audio**: Skip with warning
- **Tag write failures**: Log error and continue
- **Encoding issues**: Handle gracefully with UTF-8 fallback

## Usage

```bash
# Install dependencies
pip install -r requirements.txt

# Process directory
python merge_lrc_to_audio.py /path/to/music

# Process multiple directories
python merge_lrc_to_audio.py /path/to/dir1 /path/to/dir2

# Non-recursive (top-level only)
python merge_lrc_to_audio.py /path/to/music --no-recursive

# Debug mode
python merge_lrc_to_audio.py /path/to/music --debug
```

## Test Results

### Unit Tests (test_lrc_merger.py)
```
✓ Timestamp parsing: 4/4 tests passed
✓ ms to timestamp conversion: 3/3 tests passed
✓ Format detection: 2/2 tests passed
✓ Timestamp alignment: 11/11 tests passed
✓ Lyrics merge logic: 1/1 test passed
✓ Word-synced format: 1/1 test passed
```

### Integration Tests (integration_test.py)
```
✓ Empty LRC file handling
✓ Invalid LRC lines handling
✓ Multi-timestamp line parsing
✓ Timestamp boundary cases: 7/7 tests passed
✓ Timestamps near zero: 3/3 tests passed
✓ Large timestamps: 3/3 tests passed
✓ LRC with no matching timestamps
```

### Code Quality
- ✅ Syntax valid (py_compile passes)
- ✅ Type hints for all functions
- ✅ Docstrings for all functions
- ✅ Follows Python conventions (PEP 8)
- ✅ Proper error handling
- ✅ Comprehensive logging

## Requirements Satisfied

✅ Matching & Pairing
- Search audio files recursively in specified input directories
- Match each audio file with an .lrc file of the exact same name
- Delete the .lrc file after successful processing

✅ Timestamp Alignment Logic
- Handle line-synced format: `[00:26.09]lyrics text`
- Handle word-synced format: `[00:00.96]<00:00.96>word1<00:02.35>word2`
- Preserve original format type
- 250ms tolerance for timestamp matching
- Round down to next lower timestamp if beyond tolerance
- Append merged translation under corresponding original line

✅ Input & Output
- Accept custom input directories as command-line arguments
- Write merged lyrics back to audio file's original metadata tag
- Handle m4a, flac, mp3 formats
- Use mutagen for metadata manipulation
- Provide logging for successes, skips, and errors

✅ Error Handling
- Skip files if .lrc file not found
- Handle malformed LRC timestamps gracefully
- Provide clear error messages for tag write failures

## Summary

The implementation successfully creates a robust, well-tested Python script for batch processing audio files and merging LRC translations into lyrics metadata. All requirements have been met, including support for multiple audio formats, intelligent timestamp alignment, format preservation, comprehensive error handling, and thorough testing.
