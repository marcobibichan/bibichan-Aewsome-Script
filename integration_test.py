#!/usr/bin/env python3
"""
Integration test for the merge_lrc_to_audio script.
Tests the merge functions with more comprehensive scenarios.
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from merge_lrc_to_audio import (
    parse_lrc_file,
    merge_lyrics,
    parse_lrc_timestamp,
    find_closest_original_timestamp,
)


def test_edge_cases():
    """Test edge cases in lyrics merging."""
    print("="*60)
    print("EDGE CASE TESTS")
    print("="*60 + "\n")
    
    all_passed = True
    
    # Test 1: Empty LRC file
    print("Test 1: Empty LRC file")
    original = "[00:10.00]Original line"
    with tempfile.NamedTemporaryFile(mode='w', suffix='.lrc', delete=False) as f:
        f.write("")
        lrc_path = Path(f.name)
    
    try:
        lrc_map = parse_lrc_file(lrc_path)
        if not lrc_map:
            print("✓ Empty LRC handled correctly")
        else:
            print("✗ Empty LRC should return empty map")
            all_passed = False
    finally:
        lrc_path.unlink()
    print()
    
    # Test 2: LRC with only comments/invalid lines
    print("Test 2: LRC with invalid lines")
    with tempfile.NamedTemporaryFile(mode='w', suffix='.lrc', delete=False, encoding='utf-8') as f:
        f.write("This is just text\n")
        f.write("Another line without timestamp\n")
        lrc_path = Path(f.name)
    
    try:
        lrc_map = parse_lrc_file(lrc_path)
        if not lrc_map:
            print("✓ Invalid LRC lines handled correctly")
        else:
            print("✗ Invalid LRC should return empty map")
            all_passed = False
    finally:
        lrc_path.unlink()
    print()
    
    # Test 3: Multiple timestamps in one LRC line
    print("Test 3: Multiple timestamps in one line")
    with tempfile.NamedTemporaryFile(mode='w', suffix='.lrc', delete=False, encoding='utf-8') as f:
        f.write("[00:10.00][00:11.00]This has two timestamps\n")
        lrc_path = Path(f.name)
    
    try:
        lrc_map = parse_lrc_file(lrc_path)
        if lrc_map:
            print(f"✓ Multi-timestamp line parsed: {list(lrc_map.keys())}ms")
        else:
            print("✗ Multi-timestamp line should be parsed")
            all_passed = False
    finally:
        lrc_path.unlink()
    print()
    
    # Test 4: Timestamp boundaries (exactly at tolerance limit)
    print("Test 4: Timestamp boundary cases")
    original_ts = [10000, 20000, 30000]
    
    # Test cases around tolerance boundary (250ms)
    test_cases = [
        (10000, 10000, "Exact match"),
        (10250, 10000, "At upper boundary (250ms)"),
        (10251, 10000, "Just over boundary"),
        (9975, 10000, "Below match"),
        (9725, 10000, "At lower boundary (-250ms)"),
        (9724, 10000, "Just below lower boundary"),
        (15000, 10000, "Middle of range - round down"),
    ]
    
    for lrc_ts, expected_ts, desc in test_cases:
        result = find_closest_original_timestamp(lrc_ts, original_ts)
        status = "✓" if result == expected_ts else "✗"
        print(f"{status} {desc}: LRC={lrc_ts}ms -> {result}ms (expected: {expected_ts}ms)")
        if result != expected_ts:
            all_passed = False
    print()
    
    # Test 5: Very small timestamps (near 0)
    print("Test 5: Timestamps near zero")
    test_cases = [
        ("[00:00.05]", 50),
        ("[00:00.00]", 0),
        ("[00:00.99]", 990),
    ]
    
    for ts_str, expected_ms in test_cases:
        try:
            result = parse_lrc_timestamp(ts_str)
            status = "✓" if result == expected_ms else "✗"
            print(f"{status} {ts_str} -> {result}ms (expected: {expected_ms}ms)")
            if result != expected_ms:
                all_passed = False
        except Exception as e:
            print(f"✗ {ts_str} caused error: {e}")
            all_passed = False
    print()
    
    # Test 6: Large timestamps (multiple minutes)
    print("Test 6: Large timestamps")
    test_cases = [
        ("[05:30.00]", 330000),
        ("[10:00.00]", 600000),
        ("[59:59.99]", 3599990),
    ]
    
    for ts_str, expected_ms in test_cases:
        try:
            result = parse_lrc_timestamp(ts_str)
            status = "✓" if result == expected_ms else "✗"
            print(f"{status} {ts_str} -> {result}ms (expected: {expected_ms}ms)")
            if result != expected_ms:
                all_passed = False
        except Exception as e:
            print(f"✗ {ts_str} caused error: {e}")
            all_passed = False
    print()
    
    # Test 7: Merging when LRC has no matching timestamps
    print("Test 7: LRC with no matching timestamps")
    original = "[00:10.00]Line 1\n[00:20.00]Line 2"
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.lrc', delete=False, encoding='utf-8') as f:
        f.write("[00:05.00]Before all\n[00:30.00]After all\n")
        lrc_path = Path(f.name)
    
    try:
        lrc_map = parse_lrc_file(lrc_path)
        merged = merge_lyrics(original, lrc_map)
        print("✓ LRC with no matches processed without error")
        print(f"  Merged lines: {len(merged.split(chr(10)))}")
    except Exception as e:
        print(f"✗ Error processing LRC with no matches: {e}")
        all_passed = False
    finally:
        lrc_path.unlink()
    print()
    
    return all_passed


def main():
    """Run all integration tests."""
    print("\n" + "="*60)
    print("LRC MERGER INTEGRATION TESTS")
    print("="*60 + "\n")
    
    success = test_edge_cases()
    
    print("="*60)
    if success:
        print("✓ All integration tests PASSED")
    else:
        print("✗ Some integration tests FAILED")
    print("="*60)
    
    return success


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
