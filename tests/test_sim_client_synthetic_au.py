"""Tests for synthetic_au in goggles-mods/sim/sim_client.py (issue #516).

synthetic_au builds a synthetic H.264 access unit: AUD + (SPS/PPS on keys) + one slice NAL
with nal_ref_idc set, padded to `size` bytes with 0x55. This test verifies the byte structure
and length invariants.
"""
import sys
from pathlib import Path

# Add the sim directory to the path
sys.path.insert(0, str(Path(__file__).parent.parent / "goggles-mods" / "sim"))

from sim_client import synthetic_au


def test_synthetic_au_keyframe_structure():
    """A keyframe AU contains SPS (0x67), PPS (0x68), and IDR slice (0x65)."""
    au = synthetic_au(key=True, ref=True, size=1000)
    
    # Keyframe should have SPS byte 0x67
    assert b'\x67' in au, "Keyframe AU should contain SPS byte 0x67"
    
    # Keyframe should have PPS byte 0x68
    assert b'\x68' in au, "Keyframe AU should contain PPS byte 0x68"
    
    # Keyframe should have IDR slice byte 0x65
    assert b'\x65' in au, "Keyframe AU should contain IDR slice byte 0x65"


def test_synthetic_au_nonkey_ref_frame():
    """A non-key reference frame has slice byte 0x41."""
    au = synthetic_au(key=False, ref=True, size=1000)
    
    # Non-key reference frame should have slice byte 0x41
    assert b'\x41' in au, "Non-key reference frame should contain slice byte 0x41"
    
    # Should not have SPS/PPS
    assert b'\x67' not in au, "Non-key frame should not contain SPS byte 0x67"
    assert b'\x68' not in au, "Non-key frame should not contain PPS byte 0x68"


def test_synthetic_au_nonref_frame():
    """A non-reference frame has slice byte 0x01."""
    au = synthetic_au(key=False, ref=False, size=1000)
    
    # Non-reference frame should have slice byte 0x01
    assert b'\x01' in au, "Non-reference frame should contain slice byte 0x01"
    
    # Should not have SPS/PPS
    assert b'\x67' not in au, "Non-ref frame should not contain SPS byte 0x67"
    assert b'\x68' not in au, "Non-ref frame should not contain PPS byte 0x68"


def test_synthetic_au_length():
    """The AU length equals the requested size."""
    size = 30000
    au = synthetic_au(key=False, ref=True, size=size)
    assert len(au) == size, f"AU length should be {size}, got {len(au)}"


def test_synthetic_au_start_code_count_keyframe():
    """A keyframe AU has exactly 4 start codes (AUD + SPS + PPS + IDR slice)."""
    au = synthetic_au(key=True, ref=True, size=1000)
    start_code_count = au.count(b'\x00\x00\x01')
    assert start_code_count == 4, f"Keyframe should have 4 start codes, got {start_code_count}"


def test_synthetic_au_start_code_count_nonkey():
    """A non-key AU has exactly 2 start codes (AUD + slice)."""
    au = synthetic_au(key=False, ref=True, size=1000)
    start_code_count = au.count(b'\x00\x00\x01')
    assert start_code_count == 2, f"Non-key frame should have 2 start codes, got {start_code_count}"


def test_synthetic_au_padding():
    """The padding uses 0x55 bytes and doesn't introduce extra start codes."""
    au = synthetic_au(key=False, ref=True, size=1000)
    
    # Count start codes
    start_code_count = au.count(b'\x00\x00\x01')
    
    # Should be exactly 2 (AUD + slice), padding should not add any
    assert start_code_count == 2, f"Padding should not add start codes, got {start_code_count}"
    
    # Check that padding is present (last bytes should be 0x55)
    # The header is AUD (5 bytes) + slice (3 bytes) = 8 bytes, so padding starts at index 8
    if len(au) > 8:
        assert au[-1] == 0x55, "Padding should use 0x55 bytes"