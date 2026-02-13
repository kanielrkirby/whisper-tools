"""
Unit tests for the hotkey parser.
"""
from whispaste.hotkey import HotkeyParser

def test_single_key():
    """Test parsing single keys without modifiers."""
    result = HotkeyParser.parse('f9')
    assert result is not None
    modifiers, key = result
    assert modifiers == []
    assert key == 'f9'

def test_ctrl_modifier():
    """Test parsing Ctrl modifier."""
    result = HotkeyParser.parse('C-f')
    assert result is not None
    modifiers, key = result
    assert modifiers == ['ctrl']
    assert key == 'f'

def test_alt_modifier():
    """Test parsing Alt/Meta modifier."""
    result = HotkeyParser.parse('M-space')
    assert result is not None
    modifiers, key = result
    assert modifiers == ['alt']
    assert key == 'space'

def test_multiple_modifiers():
    """Test parsing multiple modifiers."""
    result = HotkeyParser.parse('C-M-f')
    assert result is not None
    modifiers, key = result
    assert 'ctrl' in modifiers
    assert 'alt' in modifiers
    assert key == 'f'

def test_shift_modifier():
    """Test parsing Shift modifier."""
    result = HotkeyParser.parse('C-S-v')
    assert result is not None
    modifiers, key = result
    assert 'ctrl' in modifiers
    assert 'shift' in modifiers
    assert key == 'v'

def test_all_modifiers():
    """Test parsing all modifiers together."""
    result = HotkeyParser.parse('C-M-S-x')
    assert result is not None
    modifiers, key = result
    assert 'ctrl' in modifiers
    assert 'alt' in modifiers
    assert 'shift' in modifiers
    assert key == 'x'

def test_disabled_keybind():
    """Test parsing disabled keybind (ends with =)."""
    result = HotkeyParser.parse('key=')
    assert result is None
    
    result = HotkeyParser.parse('C-M-f=')
    assert result is None
    
    assert HotkeyParser.is_disabled('key=')
    assert HotkeyParser.is_disabled('C-M-f=')

def test_empty_string():
    """Test parsing empty string."""
    result = HotkeyParser.parse('')
    assert result is None
    
    result = HotkeyParser.parse('   ')
    assert result is None

def test_invalid_modifier():
    """Test parsing invalid modifier."""
    result = HotkeyParser.parse('X-f')
    assert result is None

def test_case_insensitivity():
    """Test that parsing is case-insensitive for keys."""
    result1 = HotkeyParser.parse('C-F')
    result2 = HotkeyParser.parse('C-f')
    assert result1 == result2

if __name__ == '__main__':
    print("Running hotkey parser tests...")
    
    tests = [
        test_single_key,
        test_ctrl_modifier,
        test_alt_modifier,
        test_multiple_modifiers,
        test_shift_modifier,
        test_all_modifiers,
        test_disabled_keybind,
        test_empty_string,
        test_invalid_modifier,
        test_case_insensitivity,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            print(f"✓ {test.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"✗ {test.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"✗ {test.__name__}: Unexpected error: {e}")
            failed += 1
    
    print(f"\nResults: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("All tests passed!")
    else:
        exit(1)
