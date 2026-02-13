"""
Hotkey: Handles Vim-style keybind parsing and global hotkey registration.
Supports C- (Ctrl), M- (Alt), S- (Shift), D- (Super) modifiers.

Uses pynput on Linux/macOS, keyboard library on Windows.
Note: Key suppression is not supported on Linux/macOS (known limitation,
shared by most apps in this space). Use WM keybindings for suppression.
"""
import platform
from typing import Optional, Tuple, List
from .system import System

# Special key name -> pynput Key mapping (populated lazily)
SPECIAL_KEYS = None

def _get_special_keys():
    """Lazily build the special keys map from pynput."""
    global SPECIAL_KEYS
    if SPECIAL_KEYS is not None:
        return SPECIAL_KEYS
    from pynput import keyboard
    SPECIAL_KEYS = {
        'space': keyboard.Key.space,
        'enter': keyboard.Key.enter,
        'return': keyboard.Key.enter,
        'tab': keyboard.Key.tab,
        'esc': keyboard.Key.esc,
        'escape': keyboard.Key.esc,
        'backspace': keyboard.Key.backspace,
        'delete': keyboard.Key.delete,
        'up': keyboard.Key.up,
        'down': keyboard.Key.down,
        'left': keyboard.Key.left,
        'right': keyboard.Key.right,
    }
    for i in range(1, 13):
        SPECIAL_KEYS[f'f{i}'] = getattr(keyboard.Key, f'f{i}')
    return SPECIAL_KEYS

def _resolve_key(key: str):
    """Resolve a key name string to a pynput key object."""
    from pynput import keyboard
    if len(key) == 1:
        return keyboard.KeyCode.from_char(key)
    special = _get_special_keys()
    if key in special:
        return special[key]
    return keyboard.KeyCode.from_char(key)


class HotkeyParser:
    """Parse Vim-style keybind strings (e.g., 'C-M-f', 'M-space', 'D-]')."""
    
    # Modifier letter -> internal name
    MODIFIERS = {
        'C': 'ctrl',
        'M': 'alt',
        'A': 'alt',
        'S': 'shift',
        'D': 'super',
        'SUPER': 'super',
        'CMD': 'super',
        'WIN': 'super',
    }
    
    @staticmethod
    def parse(keybind: str) -> Optional[Tuple[List[str], str]]:
        """
        Parse a Vim-style keybind string into modifiers and key.
        
        Returns:
            Tuple of (modifiers_list, key) or None if invalid/disabled
            
        Examples:
            'C-M-f'   -> (['ctrl', 'alt'], 'f')
            'D-]'     -> (['super'], ']')
            'M-space' -> (['alt'], 'space')
            'f9'      -> ([], 'f9')
            'key='    -> None (disabled)
        """
        if not keybind or not keybind.strip():
            return None
        
        if HotkeyParser.is_disabled(keybind):
            return None
        
        parts = keybind.strip().split('-')
        modifiers = []
        
        for i, part in enumerate(parts):
            if i == len(parts) - 1:
                key = part.lower()
                break
            
            mod = part.upper()
            if mod in HotkeyParser.MODIFIERS:
                modifiers.append(HotkeyParser.MODIFIERS[mod])
            else:
                return None
        
        if not key:
            return None
        
        return (modifiers, key)
    
    @staticmethod
    def is_disabled(keybind: str) -> bool:
        """Check if keybind is in disabled format ('key=')."""
        return keybind.strip().endswith('=')


class HotkeyListener:
    """
    Cross-platform global hotkey listener using pynput (Linux/macOS)
    and keyboard library (Windows).
    """
    
    # pynput Key objects for each modifier type (both left and right variants)
    MODIFIER_KEYS = None
    
    def __init__(self):
        self.system = platform.system()
        self._listener = None
    
    @classmethod
    def _get_modifier_keys(cls):
        """Lazily build modifier key map from pynput."""
        if cls.MODIFIER_KEYS is not None:
            return cls.MODIFIER_KEYS
        from pynput import keyboard
        cls.MODIFIER_KEYS = {
            'ctrl':  [keyboard.Key.ctrl_l, keyboard.Key.ctrl_r],
            'alt':   [keyboard.Key.alt_l, keyboard.Key.alt_r],
            'shift': [keyboard.Key.shift_l, keyboard.Key.shift_r],
            'super': [keyboard.Key.cmd],  # Super/Windows/Command
        }
        return cls.MODIFIER_KEYS
        
    def register(self, keybind: str, callback) -> bool:
        """Register a global hotkey. Returns True if successful."""
        if HotkeyParser.is_disabled(keybind):
            return False
        
        parsed = HotkeyParser.parse(keybind)
        if not parsed:
            return False
        
        modifiers, key = parsed
        
        if self.system == 'Windows':
            return self._register_windows(modifiers, key, callback)
        else:
            return self._register_pynput(modifiers, key, callback)
    
    def _register_pynput(self, modifiers: List[str], key: str, callback) -> bool:
        """Register hotkey via pynput (Linux and macOS)."""
        try:
            from pynput import keyboard
            
            mod_keys = self._get_modifier_keys()
            key_obj = _resolve_key(key)
            
            # Build set of required modifier types
            required_mods = set(modifiers)
            
            # Track state
            current_keys = set()
            triggered = [False]
            
            def on_press(pressed_key):
                current_keys.add(pressed_key)
                
                if pressed_key != key_obj:
                    return
                
                # Main key just pressed - check if all required modifiers are held
                active_mods = set()
                for mod_name, mod_key_list in mod_keys.items():
                    if any(k in current_keys for k in mod_key_list):
                        active_mods.add(mod_name)
                
                if active_mods == required_mods and not triggered[0]:
                    triggered[0] = True
                    callback()
            
            def on_release(released_key):
                current_keys.discard(released_key)
                if released_key == key_obj:
                    triggered[0] = False
            
            self._listener = keyboard.Listener(on_press=on_press, on_release=on_release)
            self._listener.daemon = True
            self._listener.start()
            
            System.log(f"Hotkey registered: {modifiers} + {key}")
            return True
            
        except ImportError:
            System.log("ERROR: pynput not installed")
            return False
        except Exception as e:
            System.log(f"Failed to register hotkey: {e}")
            return False
    
    def _register_windows(self, modifiers: List[str], key: str, callback) -> bool:
        """Register hotkey on Windows using keyboard library (supports suppression)."""
        try:
            import keyboard
            
            # keyboard library uses 'control' not 'ctrl', 'windows' for super
            name_map = {'ctrl': 'control', 'super': 'windows'}
            kbd_mods = [name_map.get(m, m) for m in modifiers]
            hotkey_str = '+'.join(kbd_mods + [key])
            
            keyboard.add_hotkey(hotkey_str, callback, suppress=True)
            System.log(f"Hotkey registered (Windows): {hotkey_str}")
            return True
            
        except ImportError:
            System.log("ERROR: keyboard library not installed")
            return False
        except Exception as e:
            System.log(f"Failed to register hotkey on Windows: {e}")
            return False
    
    def unregister_all(self):
        """Stop the listener."""
        if self._listener:
            self._listener.stop()
            self._listener = None
    
    def wait(self):
        """Block forever (keeps the listener alive)."""
        if self._listener:
            self._listener.join()
