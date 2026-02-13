"""
Clipboard Data Manager: Reads text from the system clipboard.
"""
import platform
import subprocess
from .system import System

class Clipboard:
    @staticmethod
    def read_clipboard() -> str:
        """
        Read text from the system clipboard (Ctrl+C/Ctrl+V buffer).
        """
        # 1. Try Wayland (native)
        try:
            result = subprocess.run(['wl-paste'], capture_output=True, text=True, timeout=2)
            if result.returncode == 0:
                return result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        # 2. Try X11 (native) - read from clipboard selection
        try:
            result = subprocess.run(['xclip', '-selection', 'clipboard', '-o'], 
                                  capture_output=True, text=True, timeout=2)
            if result.returncode == 0:
                return result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
            
        try:
            result = subprocess.run(['xsel', '--clipboard', '--output'], 
                                  capture_output=True, text=True, timeout=2)
            if result.returncode == 0:
                return result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        # 3. Try MacOS
        try:
            result = subprocess.run(['pbpaste'], capture_output=True, text=True, timeout=2)
            if result.returncode == 0:
                return result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        # 4. Try Windows
        try:
            result = subprocess.run(['powershell', '-command', 'Get-Clipboard'], 
                                  capture_output=True, text=True, timeout=2)
            if result.returncode == 0:
                return result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        # 5. Fallback to Library (if installed/available)
        try:
            import pyperclip
            return pyperclip.paste()
        except ImportError:
            pass
            
        return ""

    @staticmethod
    def read_primary() -> str:
        """
        Read text from the X11 primary selection (mouse selection buffer).
        Only works on Linux with X11 or Wayland.
        Returns empty string on macOS/Windows.
        """
        # 1. Try Wayland
        try:
            result = subprocess.run(['wl-paste', '--primary'], capture_output=True, text=True, timeout=2)
            if result.returncode == 0:
                return result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        # 2. Try X11 - read from primary selection
        try:
            result = subprocess.run(['xclip', '-selection', 'primary', '-o'], 
                                  capture_output=True, text=True, timeout=2)
            if result.returncode == 0:
                return result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
            
        try:
            result = subprocess.run(['xsel', '--primary', '--output'], 
                                  capture_output=True, text=True, timeout=2)
            if result.returncode == 0:
                return result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
            
        return ""

    @staticmethod
    def read() -> str:
        """
        Read from best available clipboard source.
        On Linux: Try system clipboard first (Ctrl+C), fall back to primary selection.
        On macOS/Windows: Read from system clipboard.
        """
        # Try system clipboard first
        text = Clipboard.read_clipboard()
        if text:
            System.log("Read from system clipboard")
            return text
        
        if platform.system() == 'Linux':
            # Fall back to primary selection (selected text)
            text = Clipboard.read_primary()
            if text:
                System.log("Read from primary selection")
        
        return text
