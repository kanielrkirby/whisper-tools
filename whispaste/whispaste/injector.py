"""
Injector: Paste text via system clipboard.
"""
import subprocess
import shutil
import time
import os
import platform
from .system import System
from .clipboard import Clipboard
from .utils import WhispasteError, logged

class Injector:
    @staticmethod
    def _get_paste_key():
        """
        Get paste keybinding from env or use platform default.
        Format: "ctrl+shift+v", "cmd+v", etc.
        """
        # Check env var first
        custom = os.environ.get('WHISPASTE_PASTE_KEY')
        if custom:
            return custom
        
        # Platform defaults
        system = platform.system()
        if system == 'Darwin':
            return 'cmd+v'  # Cmd+V is standard on macOS
        else:
            return 'ctrl+shift+v'  # Ctrl+Shift+V pastes from clipboard
    
    @staticmethod
    @logged("Paste Signal")
    def paste():
        """
        Simulate paste keystroke.
        Uses WHISPASTE_PASTE_KEY env var or platform default.
        Raises WhispasteError if paste fails.
        """
        paste_key = Injector._get_paste_key()
        
        # X11 - xdotool
        if shutil.which('xdotool'):
            try:
                subprocess.run(['xdotool', 'key', paste_key], timeout=2, check=True)
                return
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
        
        # Wayland - wtype (needs different format)
        if shutil.which('wtype'):
            try:
                # Convert "shift+Insert" to wtype format: -M shift -k Insert -m shift
                parts = paste_key.split('+')
                if len(parts) == 2:
                    modifier, key = parts
                    subprocess.run(['wtype', '-M', modifier, '-k', key, '-m', modifier], 
                                 timeout=2, check=True)
                else:
                    subprocess.run(['wtype', '-k', paste_key], timeout=2, check=True)
                return
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
        
        # macOS - osascript
        if shutil.which('osascript'):
            try:
                # Convert "cmd+v" to AppleScript format
                if 'cmd' in paste_key.lower():
                    key = paste_key.split('+')[-1]
                    subprocess.run(['osascript', '-e', 
                                  f'tell application "System Events" to keystroke "{key}" using command down'], 
                                 timeout=2, check=True)
                else:
                    subprocess.run(['osascript', '-e', 
                                  f'tell application "System Events" to keystroke "{paste_key}"'], 
                                 timeout=2, check=True)
                return
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
        
        raise WhispasteError(f"Failed to simulate paste with key: {paste_key}")

    @staticmethod
    @logged("Text Insertion")
    def insert(text: str):
        """
        Insert text by: backup clipboard -> copy text -> paste -> restore clipboard.
        The @logged decorator handles all error logging.
        """
        # Step 1: Backup original clipboard (may raise if no clipboard tool)
        try:
            original = Clipboard.read()
        except WhispasteError:
            original = ""
        
        try:
            # Step 2: Copy transcribed text to clipboard (may raise)
            Clipboard.write(text)
            
            # Step 3: Small delay to ensure clipboard write completes
            time.sleep(0.05)
            
            # Step 4: Simulate paste (may raise)
            Injector.paste()
            System.notify("Done!")
                
        finally:
            # Step 5: Always restore original clipboard
            if original:
                try:
                    Clipboard.write(original)
                except WhispasteError:
                    pass  # Don't fail the whole operation if restore fails
