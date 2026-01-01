#!/usr/bin/env python3
"""
Batch process audio files and merge .lrc translation files into lyrics metadata.

Supports: m4a, flac, mp3 formats with line-synced or word-synced lyrics.
"""

import argparse
import logging
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from mutagen import File
    from mutagen.mp4 import MP4
    from mutagen.flac import FLAC
    from mutagen.id3 import ID3, TXXX
    from mutagen.id3._frames import USLT
except ImportError:
    print("Error: mutagen library is required. Install with: pip install mutagen")
    sys.exit(1)


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


# Regex patterns
LRC_TIMESTAMP_REGEX = re.compile(r'\[(\d{2}):(\d{2})\.(\d{2,3})\]')
WORD_SYNCED_MARKER = re.compile(r'<(\d{2}):(\d{2})\.(\d{2,3})>')


def timestamp_to_ms(minutes: int, seconds: int, milliseconds: int) -> int:
    """Convert timestamp components to milliseconds."""
    return minutes * 60 * 1000 + seconds * 1000 + milliseconds


def ms_to_timestamp(ms: int) -> str:
    """Convert milliseconds to [mm:ss.ms] format."""
    minutes = ms // (60 * 1000)
    seconds = (ms % (60 * 1000)) // 1000
    milliseconds = (ms % 1000) // 10  # Convert to hundredths of a second
    return f"[{minutes:02d}:{seconds:02d}.{milliseconds:02d}]"


def parse_lrc_timestamp(timestamp_str: str) -> int:
    """
    Parse LRC timestamp string to milliseconds.
    Handles both [mm:ss.ms] and <mm:ss.ms> formats.
    """
    # Remove brackets
    timestamp_str = timestamp_str.strip('[]<>')
    
    try:
        parts = timestamp_str.split(':')
        if len(parts) != 2:
            raise ValueError(f"Invalid timestamp format: {timestamp_str}")
        
        minutes = int(parts[0])
        sec_parts = parts[1].split('.')
        
        if len(sec_parts) != 2:
            raise ValueError(f"Invalid timestamp format: {timestamp_str}")
        
        seconds = int(sec_parts[0])
        ms_str = sec_parts[1].ljust(3, '0')[:3]  # Normalize to 3 digits
        milliseconds = int(ms_str)
        
        return timestamp_to_ms(minutes, seconds, milliseconds)
    except (ValueError, IndexError) as e:
        raise ValueError(f"Failed to parse timestamp '{timestamp_str}': {e}")


def parse_lrc_line(line: str) -> Tuple[int, str]:
    """
    Parse a single LRC line.
    Returns (timestamp_ms, text).
    Only extracts the first timestamp from the line.
    """
    match = LRC_TIMESTAMP_REGEX.search(line)
    if not match:
        raise ValueError(f"No timestamp found in line: {line}")
    
    minutes = int(match.group(1))
    seconds = int(match.group(2))
    ms_str = match.group(3).ljust(3, '0')[:3]
    milliseconds = int(ms_str)
    
    timestamp_ms = timestamp_to_ms(minutes, seconds, milliseconds)
    
    # Get the text after the timestamp
    # Remove all timestamps from the text portion
    text = LRC_TIMESTAMP_REGEX.sub('', line).strip()
    
    return timestamp_ms, text


def parse_lrc_file(lrc_path: Path) -> Dict[int, List[str]]:
    """
    Parse LRC file into dictionary of timestamp -> list of lines.
    
    For line-synced: timestamp -> [text_line]
    For word-synced: timestamp -> [full_line_with_markers]
    """
    lyrics_map = {}
    
    with open(lrc_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            
            try:
                timestamp_ms, text = parse_lrc_line(line)
                
                # Preserve the full line format (including word-synced markers)
                if timestamp_ms not in lyrics_map:
                    lyrics_map[timestamp_ms] = []
                lyrics_map[timestamp_ms].append(line)
            except ValueError as e:
                logger.warning(f"Skipping malformed line in {lrc_path}: {e}")
                continue
    
    return lyrics_map


def detect_lyrics_format(lyrics_lines: List[str]) -> str:
    """
    Detect if lyrics are line-synced or word-synced.
    Returns 'line' or 'word'.
    """
    for line in lyrics_lines:
        if WORD_SYNCED_MARKER.search(line):
            return 'word'
    return 'line'


def parse_audio_lyrics(lyrics_text: str) -> List[Tuple[int, str]]:
    """
    Parse lyrics from audio metadata into list of (timestamp_ms, line) tuples.
    Preserves word-synced format by keeping the full line text.
    """
    lyrics_data = []
    lines = lyrics_text.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        try:
            timestamp_ms, _ = parse_lrc_line(line)
            # Keep the full original line
            lyrics_data.append((timestamp_ms, line))
        except ValueError:
            # Skip lines without timestamps
            continue
    
    return lyrics_data


def find_closest_original_timestamp(
    lrc_timestamp_ms: int,
    original_timestamps: List[int],
    tolerance_ms: int = 250
) -> int:
    """
    Find the best matching original timestamp for an LRC timestamp.
    
    - If within tolerance (250ms) of an original timestamp (rounded down): use that original
    - If more than tolerance away: round down to the next lower original timestamp
    
    Returns the original timestamp in milliseconds.
    """
    if not original_timestamps:
        return lrc_timestamp_ms
    
    # Sort original timestamps
    sorted_originals = sorted(original_timestamps)
    
    # Find the closest original timestamp
    for orig_ts in sorted_originals:
        # Round LRC timestamp down to match the logic
        lrc_rounded = (lrc_timestamp_ms // 100) * 100
        
        diff = abs(orig_ts - lrc_timestamp_ms)
        
        # If within tolerance (using original LRC timestamp, not rounded)
        if diff <= tolerance_ms:
            return orig_ts
    
    # If not within tolerance, find the next lower original timestamp
    for orig_ts in reversed(sorted_originals):
        if orig_ts <= lrc_timestamp_ms:
            return orig_ts
    
    # If all original timestamps are after the LRC timestamp, use the earliest
    return sorted_originals[0]


def merge_lyrics(
    original_lyrics: str,
    lrc_lyrics_map: Dict[int, List[str]]
) -> str:
    """
    Merge translation LRC into original lyrics.
    
    - Preserves format type (word-synced stays word-synced)
    - Aligns LRC timestamps with original timestamps
    - Appends translation lines under corresponding original lines
    """
    # Parse original lyrics
    original_lines = parse_audio_lyrics(original_lyrics)
    
    if not original_lines:
        logger.warning("No parsable lyrics found in audio file")
        return original_lyrics
    
    # Detect format type
    original_lines_text = [line[1] for line in original_lines]
    format_type = detect_lyrics_format(original_lines_text)
    
    # Get all original timestamps
    original_timestamps = [ts for ts, _ in original_lines]
    
    # Build merged lyrics
    merged_lines = []
    processed_lrc_timestamps = set()
    
    # First pass: add original lines and find matching LRC lines
    for orig_ts, orig_line in original_lines:
        merged_lines.append(orig_line)
        
        # Find LRC lines that should be merged under this original line
        for lrc_ts, lrc_lines in lrc_lyrics_map.items():
            if lrc_ts in processed_lrc_timestamps:
                continue
            
            # Find matching original timestamp
            matched_ts = find_closest_original_timestamp(lrc_ts, original_timestamps)
            
            if matched_ts == orig_ts:
                # Merge the LRC translation
                # Combine multiple LRC lines into one translation line
                translation_parts = []
                for lrc_line in lrc_lines:
                    # Extract text from LRC line (remove timestamps)
                    _, text = parse_lrc_line(lrc_line)
                    translation_parts.append(text)
                
                if translation_parts:
                    translation_text = ' '.join(translation_parts)
                    
                    # Preserve the original timestamp format
                    timestamp_str = ms_to_timestamp(orig_ts)
                    
                    # Append translation line
                    if format_type == 'word':
                        # For word-synced, we can't easily preserve the word-level markers
                        # in the translation, so we use line-synced format for translations
                        merged_lines.append(f"{timestamp_str}{translation_text}")
                    else:
                        merged_lines.append(f"{timestamp_str}{translation_text}")
                
                processed_lrc_timestamps.add(lrc_ts)
    
    # Second pass: add any remaining LRC lines that didn't match
    for lrc_ts, lrc_lines in lrc_lyrics_map.items():
        if lrc_ts in processed_lrc_timestamps:
            continue
        
        # Find the closest original timestamp
        matched_ts = find_closest_original_timestamp(lrc_ts, original_timestamps)
        
        # Add these after the matched original line
        # Find the position after the matched original line
        insert_position = 0
        for i, (orig_ts, _) in enumerate(original_lines):
            if orig_ts == matched_ts:
                insert_position = i + 1
                break
        
        # Insert at the correct position
        if insert_position > 0:
            for lrc_line in lrc_lines:
                merged_lines.insert(insert_position, lrc_line)
                insert_position += 1
    
    return '\n'.join(merged_lines)


def get_lyrics_from_audio(file_path: Path) -> Optional[str]:
    """Extract lyrics from audio file metadata."""
    audio_file = File(file_path)
    
    if audio_file is None:
        return None
    
    # Handle different formats
    if isinstance(audio_file, MP4):
        # M4A format
        lyrics = audio_file.get('\xa9lyr', [None])[0]
        if isinstance(lyrics, bytes):
            lyrics = lyrics.decode('utf-8', errors='ignore')
        return lyrics
    elif isinstance(audio_file, FLAC):
        # FLAC format
        lyrics = audio_file.get('LYRICS', [None])[0]
        return lyrics
    elif audio_file.tags is None:
        return None
    else:
        # MP3 format - try different tag types
        # Try USLT frame first
        for tag in audio_file.tags.values():
            if isinstance(tag, USLT):
                if tag.text:
                    return tag.text
        
        # Try TXXX frame with LYRICS description
        for tag in audio_file.tags.values():
            if isinstance(tag, TXXX) and tag.desc.upper() == 'LYRICS':
                if tag.text:
                    return tag.text[0] if isinstance(tag.text, list) else tag.text
        
        # Try standard lyrics frame
        lyrics = audio_file.get('USLT::eng', None)
        if lyrics:
            return lyrics.text
    
    return None


def write_lyrics_to_audio(file_path: Path, lyrics: str) -> bool:
    """Write lyrics to audio file metadata."""
    audio_file = File(file_path)
    
    if audio_file is None:
        logger.error(f"Could not read audio file: {file_path}")
        return False
    
    try:
        if isinstance(audio_file, MP4):
            # M4A format
            audio_file['\xa9lyr'] = lyrics
        elif isinstance(audio_file, FLAC):
            # FLAC format
            audio_file['LYRICS'] = lyrics
        elif audio_file.tags is None:
            # Initialize tags for MP3
            audio_file.add_tags()
        
        if hasattr(audio_file, 'tags') and audio_file.tags is not None:
            # MP3 format
            # Remove existing lyrics frames
            frames_to_remove = []
            for key, tag in audio_file.tags.items():
                if isinstance(tag, (USLT, TXXX)):
                    if isinstance(tag, USLT) or (isinstance(tag, TXXX) and tag.desc.upper() == 'LYRICS'):
                        frames_to_remove.append(key)
            
            for key in frames_to_remove:
                del audio_file.tags[key]
            
            # Add new USLT frame
            uslt = USLT(encoding=3, lang='eng', desc='', text=lyrics)
            audio_file.tags.add(uslt)
        
        audio_file.save()
        return True
    except Exception as e:
        logger.error(f"Failed to write lyrics to {file_path}: {e}")
        return False


def process_audio_file(audio_path: Path) -> bool:
    """
    Process a single audio file:
    - Find matching .lrc file
    - Read existing lyrics from audio
    - Merge with .lrc translation
    - Write back to audio
    - Delete .lrc file on success
    """
    # Find matching .lrc file
    lrc_path = audio_path.with_suffix('.lrc')
    
    if not lrc_path.exists():
        logger.info(f"Skipping {audio_path.name}: No matching .lrc file found")
        return False
    
    logger.info(f"Processing: {audio_path.name}")
    
    # Read existing lyrics from audio
    original_lyrics = get_lyrics_from_audio(audio_path)
    
    if original_lyrics is None:
        logger.warning(f"Skipping {audio_path.name}: No lyrics found in audio file")
        return False
    
    logger.debug(f"Original lyrics: {len(original_lyrics.split(chr(10)))} lines")
    
    # Parse LRC translation file
    try:
        lrc_lyrics_map = parse_lrc_file(lrc_path)
        logger.debug(f"LRC translation: {len(lrc_lyrics_map)} timestamp entries")
    except Exception as e:
        logger.error(f"Failed to parse LRC file {lrc_path}: {e}")
        return False
    
    if not lrc_lyrics_map:
        logger.warning(f"Skipping {audio_path.name}: Empty or invalid LRC file")
        return False
    
    # Merge lyrics
    try:
        merged_lyrics = merge_lyrics(original_lyrics, lrc_lyrics_map)
    except Exception as e:
        logger.error(f"Failed to merge lyrics for {audio_path.name}: {e}")
        return False
    
    # Write merged lyrics back to audio
    if write_lyrics_to_audio(audio_path, merged_lyrics):
        logger.info(f"Successfully merged lyrics for {audio_path.name}")
        
        # Delete LRC file on success
        try:
            lrc_path.unlink()
            logger.info(f"Deleted LRC file: {lrc_path.name}")
        except Exception as e:
            logger.warning(f"Could not delete LRC file {lrc_path}: {e}")
        
        return True
    else:
        logger.error(f"Failed to write lyrics to {audio_path.name}")
        return False


def process_directory(input_dir: Path, recursive: bool = True) -> Tuple[int, int, int]:
    """
    Process all audio files in a directory.
    Returns (success_count, skip_count, error_count).
    """
    supported_extensions = {'.m4a', '.flac', '.mp3'}
    success_count = 0
    skip_count = 0
    error_count = 0
    
    # Find all audio files
    if recursive:
        audio_files = [
            f for f in input_dir.rglob('*')
            if f.is_file() and f.suffix.lower() in supported_extensions
        ]
    else:
        audio_files = [
            f for f in input_dir.glob('*')
            if f.is_file() and f.suffix.lower() in supported_extensions
        ]
    
    logger.info(f"Found {len(audio_files)} audio file(s) to process")
    
    for audio_path in sorted(audio_files):
        try:
            result = process_audio_file(audio_path)
            if result:
                success_count += 1
            else:
                skip_count += 1
        except Exception as e:
            logger.error(f"Error processing {audio_path.name}: {e}")
            error_count += 1
    
    return success_count, skip_count, error_count


def main():
    parser = argparse.ArgumentParser(
        description='Batch process audio files and merge .lrc translation files into lyrics metadata.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process current directory recursively
  %(prog)s .
  
  # Process specific directory
  %(prog)s /path/to/music
  
  # Process multiple directories
  %(prog)s /path/to/dir1 /path/to/dir2
  
  # Process non-recursively (top-level files only)
  %(prog)s /path/to/music --no-recursive
  
  # Enable debug logging
  %(prog)s /path/to/music --debug
        """
    )
    
    parser.add_argument(
        'input_dirs',
        nargs='+',
        type=Path,
        help='Input directory/directories containing audio files'
    )
    
    parser.add_argument(
        '--no-recursive',
        action='store_true',
        help='Do not search subdirectories recursively'
    )
    
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug logging'
    )
    
    args = parser.parse_args()
    
    # Set logging level
    if args.debug:
        logger.setLevel(logging.DEBUG)
    
    # Validate input directories
    for input_dir in args.input_dirs:
        if not input_dir.exists():
            logger.error(f"Input directory does not exist: {input_dir}")
            sys.exit(1)
        if not input_dir.is_dir():
            logger.error(f"Input path is not a directory: {input_dir}")
            sys.exit(1)
    
    # Process each directory
    total_success = 0
    total_skip = 0
    total_error = 0
    
    for input_dir in args.input_dirs:
        logger.info(f"\n{'='*60}")
        logger.info(f"Processing directory: {input_dir}")
        logger.info(f"{'='*60}")
        
        success, skip, error = process_directory(input_dir, not args.no_recursive)
        
        total_success += success
        total_skip += skip
        total_error += error
    
    # Print summary
    logger.info(f"\n{'='*60}")
    logger.info("SUMMARY")
    logger.info(f"{'='*60}")
    logger.info(f"Successfully processed: {total_success}")
    logger.info(f"Skipped: {total_skip}")
    logger.info(f"Errors: {total_error}")
    logger.info(f"Total files processed: {total_success + total_skip + total_error}")
    
    # Exit with error code if there were errors
    if total_error > 0:
        sys.exit(1)


if __name__ == '__main__':
    main()
