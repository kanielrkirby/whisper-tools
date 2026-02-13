"""
Injector: Handles Input Simulation (Typing, Key Presses).
"""
import platform
import time
from .system import System
from .clipboard import Clipboard
from .utils import logged, WhispasteWarning, WhispasteError

class Injector:
    @staticmethod
    @logged("Paste Signal")
    def send_paste_signal():
        """
        Simulate paste from PRIMARY selection (X11) or clipboard (other systems).
        Raises WhispasteWarning if all paste methods fail.
        """
        # 1. X11 - Middle-click paste from PRIMARY (most compatible)
        if System.run(['xdotool', 'click', '2']): return
        
        # 2. X11 - Ctrl+V from clipboard (for apps that don't support PRIMARY)
        if System.run(['xdotool', 'key', 'ctrl+v']): return
        
        # 3. Wayland - Ctrl+V from clipboard (most compatible)
        if System.run(['wtype', '-M', 'ctrl', '-k', 'v', '-m', 'ctrl']): return
        
        # 4. Wayland - Shift+Insert from primary (fallback)
        if System.run(['wtype', '-M', 'shift', '-k', 'Insert', '-m', 'shift']): return
        
        # 5. MacOS - Cmd+V pastes from clipboard
        if System.run(['osascript', '-e', 'tell application "System Events" to keystroke "v" using command down']): return
        
        # 6. All methods failed
        raise WhispasteWarning("All paste methods failed")

    @staticmethod
    @logged("Text Typing")
    def type_string(text: str):
        """
        Simulate typing the string character by character.
        Raises WhispasteWarning if all typing methods fail.
        """
        # 1. Wayland
        if System.run(['wtype', '--', text]): return
        
        # 2. Linux Daemon (ydotool)
        if System.run(['ydotool', 'type', '--', text]): return
        
        # 3. X11
        if System.run(['xdotool', 'type', '--clearmodifiers', '--', text]): return
        
        # 4. MacOS
        if System.run(['osascript', '-e', f'tell app "System Events" to keystroke "{text}"']): return
        
        raise WhispasteWarning("All typing methods failed")

    @staticmethod
    @logged("Text Insertion")
    def insert(text: str):
        """
        Smart Insertion: Backup -> Copy to both clipboards -> Paste -> Restore -> Fallback to Type.
        Uses both PRIMARY and system clipboard for maximum compatibility.
        """
        # Step 1: Backup original clipboard and primary selection
        original_clipboard = Clipboard.read_clipboard()
        original_primary = Clipboard.read_primary()
        
        try:
            # Step 2: Put transcribed text in BOTH PRIMARY and system clipboard
            # This ensures compatibility with apps that don't support PRIMARY selection
            Clipboard.write_primary(text)
            Clipboard.write_clipboard(text)

            # Step 2.5: Small delay to ensure clipboard operations complete
            time.sleep(0.1)

            # Step 3: Try to trigger a paste action (tries PRIMARY middle-click first, then Ctrl+V)
            try:
                Injector.send_paste_signal()
                System.log("Paste successful")
                System.notify("Done!")
            except WhispasteWarning:
                # Step 4: Fallback to typing (slower but reliable if paste fails)
                System.log("Paste failed, falling back to typing")
                Injector.type_string(text)
                System.notify("Typed!")
                
        finally:
            # Step 5: Always restore both clipboards
            Clipboard.write_primary(original_primary or "")
            Clipboard.write_clipboard(original_clipboard or "")
