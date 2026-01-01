#!/usr/bin/env python3
"""
Test script for the LRC merger functionality.
Creates test files and demonstrates the merge logic.
"""

import os
import sys
from pathlib import Path

# Add the project directory to the path
sys.path.insert(0, str(Path(__file__).parent))

from merge_lrc_to_audio import (
    parse_lrc_timestamp,
    parse_lrc_file,
    detect_lyrics_format,
    parse_audio_lyrics,
    find_closest_original_timestamp,
    merge_lyrics,
    ms_to_timestamp,
)


def test_timestamp_parsing():
    """Test timestamp parsing functions."""
    print("="*60)
    print("Testing timestamp parsing...")
    print("="*60)
    
    test_cases = [
        ("[00:26.09]", 26090),
        ("[01:30.50]", 90500),
        ("[00:00.96]", 960),
        ("[00:02.35]", 2350),
    ]
    
    for timestamp_str, expected_ms in test_cases:
        result_ms = parse_lrc_timestamp(timestamp_str)
        status = "✓" if result_ms == expected_ms else "✗"
        print(f"{status} {timestamp_str} -> {result_ms}ms (expected: {expected_ms}ms)")
    
    # Test ms to timestamp conversion
    print("\nTesting ms to timestamp conversion...")
    test_cases_ms = [(26090, "[00:26.09]"), (90500, "[01:30.50]"), (960, "[00:00.96]")]
    for ms, expected in test_cases_ms:
        result = ms_to_timestamp(ms)
        status = "✓" if result == expected else "✗"
        print(f"{status} {ms}ms -> {result} (expected: {expected})")
    
    print()


def test_format_detection():
    """Test lyrics format detection."""
    print("="*60)
    print("Testing format detection...")
    print("="*60)
    
    line_synced = [
        "[00:26.09]君はケンカした夜に公園で泣いてるんだってね",
        "[00:30.15]僕も見捨てないよ",
    ]
    
    word_synced = [
        "[00:00.96]<00:00.96>word1<00:02.35>word2<00:03.73>word3",
        "[00:05.20]<00:05.20>another<00:06.10>line",
    ]
    
    result = detect_lyrics_format(line_synced)
    status = "✓" if result == "line" else "✗"
    print(f"{status} Line-synced format detected: {result}")
    
    result = detect_lyrics_format(word_synced)
    status = "✓" if result == "word" else "✗"
    print(f"{status} Word-synced format detected: {result}")
    
    print()


def test_timestamp_alignment():
    """Test timestamp alignment logic."""
    print("="*60)
    print("Testing timestamp alignment...")
    print("="*60)
    
    original_timestamps = [26090, 30150, 45000, 60000]
    
    test_cases = [
        # (lrc_timestamp, expected_matched_timestamp, description)
        (26090, 26090, "Exact match"),
        (26200, 26090, "Within 250ms (rounding down)"),
        (26350, 26090, "Within 250ms (at boundary)"),
        (26500, 26090, "Within 250ms (at boundary)"),
        (26501, 26090, "Just over 250ms - round down to next lower"),
        (27000, 26090, "Round down to next lower"),
        (29800, 26090, "Round down to next lower"),
        (30150, 30150, "Exact match to second timestamp"),
        (30400, 30150, "Within 250ms of second timestamp"),
        (50000, 45000, "Round down to next lower"),
        (20000, 26090, "Before first timestamp - use first"),
    ]
    
    for lrc_ts, expected, desc in test_cases:
        result = find_closest_original_timestamp(lrc_ts, original_timestamps)
        status = "✓" if result == expected else "✗"
        print(f"{status} {desc}: LRC={lrc_ts}ms -> {result}ms (expected: {expected}ms)")
    
    print()


def test_merge_logic():
    """Test the lyrics merge logic."""
    print("="*60)
    print("Testing lyrics merge logic...")
    print("="*60)
    
    # Original lyrics (Japanese)
    original_lyrics = """[00:26.09]君はケンカした夜に公園で泣いてるんだってね
[00:30.15]僕も見捨てないよ
[00:35.20]一緒に帰ろう"""
    
    # LRC translation (Chinese)
    lrc_content = """[00:27.20]吵完架的夜裡 你在公園哭個不停
[00:30.10]我也不會拋棄你
[00:36.00]一起回家吧"""
    
    # Create temporary LRC file for testing
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.lrc', delete=False, encoding='utf-8') as f:
        f.write(lrc_content)
        lrc_path = Path(f.name)
    
    try:
        # Parse LRC file
        lrc_map = parse_lrc_file(lrc_path)
        print(f"Parsed LRC map: {lrc_map}")
        
        # Merge lyrics
        merged = merge_lyrics(original_lyrics, lrc_map)
        
        print("\nOriginal lyrics:")
        print(original_lyrics)
        
        print("\nLRC translation:")
        print(lrc_content)
        
        print("\nMerged result:")
        print(merged)
        
        # Verify expected structure
        expected_lines = [
            "[00:26.09]君はケンカした夜に公園で泣いてるんだってね",
            "[00:26.09]吵完架的夜裡 你在公園哭個不停",
            "[00:30.15]僕も見捨てないよ",
            "[00:30.15]我也不會拋棄你",
            "[00:35.20]一緒に帰ろう",
            "[00:35.20]一起回家吧",
        ]
        
        merged_lines = merged.strip().split('\n')
        success = merged_lines == expected_lines
        status = "✓" if success else "✗"
        print(f"\n{status} Merge result {'matches' if success else 'does not match'} expected output")
        
        if not success:
            print("\nExpected lines:")
            for line in expected_lines:
                print(f"  {line}")
            print("\nActual lines:")
            for line in merged_lines:
                print(f"  {line}")
        
    finally:
        # Clean up
        lrc_path.unlink()
    
    print()


def test_word_synced_format():
    """Test word-synced lyrics handling."""
    print("="*60)
    print("Testing word-synced format...")
    print("="*60)
    
    # Word-synced original lyrics
    original_lyrics = """[00:00.96]<00:00.96>Hello<00:01.50>world
[00:02.20]<00:02.20>This<00:02.80>is<00:03.20>word<00:03.70>synced"""
    
    # LRC translation (line-synced)
    lrc_content = """[00:01.00]你好世界
[00:02.50]这是词级同步"""
    
    # Create temporary LRC file
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.lrc', delete=False, encoding='utf-8') as f:
        f.write(lrc_content)
        lrc_path = Path(f.name)
    
    try:
        lrc_map = parse_lrc_file(lrc_path)
        print(f"Parsed LRC map: {lrc_map}")
        
        merged = merge_lyrics(original_lyrics, lrc_map)
        
        print("\nOriginal (word-synced):")
        print(original_lyrics)
        
        print("\nLRC translation:")
        print(lrc_content)
        
        print("\nMerged result:")
        print(merged)
        
        # Verify format is preserved
        format_detected = detect_lyrics_format(merged.split('\n'))
        status = "✓" if format_detected == "word" else "✗"
        print(f"\n{status} Format detected after merge: {format_detected} (expected: word)")
        
    finally:
        lrc_path.unlink()
    
    print()


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("LRC MERGER TEST SUITE")
    print("="*60 + "\n")
    
    test_timestamp_parsing()
    test_format_detection()
    test_timestamp_alignment()
    test_merge_logic()
    test_word_synced_format()
    
    print("="*60)
    print("All tests completed!")
    print("="*60)


if __name__ == '__main__':
    main()
