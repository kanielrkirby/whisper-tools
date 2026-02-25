"""
Clipboard Manager: Simple system clipboard read/write.
Only uses the main system clipboard (Ctrl+C/Ctrl+V).
"""
import subprocess
import shutil
from .utils import WhispasteError, logged

class Clipboard:
    @staticmethod
    @logged("Read Clipboard")
    def read() -> str:
        """
        Read text from the system clipboard.
        Returns empty string if clipboard is empty.
        Raises WhispasteError if no clipboard tool is available.
        """
        # 1. Try Wayland
        if shutil.which('wl-paste'):
            try:
                result = subprocess.run(['wl-paste'], capture_output=True, text=True, timeout=2, check=True)
                return result.stdout
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
        
        # 2. Try X11 with xclip
        if shutil.which('xclip'):
            try:
                result = subprocess.run(['xclip', '-selection', 'clipboard', '-o'], 
                                      capture_output=True, text=True, timeout=2, check=True)
                return result.stdout
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
            
        # 3. Try X11 with xsel
        if shutil.which('xsel'):
            try:
                result = subprocess.run(['xsel', '--clipboard', '--output'], 
                                      capture_output=True, text=True, timeout=2, check=True)
                return result.stdout
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
        
        # 4. Try macOS
        if shutil.which('pbpaste'):
            try:
                result = subprocess.run(['pbpaste'], capture_output=True, text=True, timeout=2, check=True)
                return result.stdout
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
        
        # 5. Try Windows
        if shutil.which('powershell'):
            try:
                result = subprocess.run(['powershell', '-command', 'Get-Clipboard'], 
                                      capture_output=True, text=True, timeout=2, check=True)
                return result.stdout
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
        
        raise WhispasteError("No clipboard tool available")

    @staticmethod
    @logged("Write Clipboard")
    def write(text: str):
        """
        Write text to the system clipboard.
        Raises WhispasteError if write fails.
        """
        # 1. Try Wayland
        if shutil.which('wl-copy'):
            try:
                subprocess.run(['wl-copy'], input=text.encode(), timeout=2, check=True)
                return
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
        
        # 2. Try X11 with xclip
        if shutil.which('xclip'):
            try:
                subprocess.run(['xclip', '-selection', 'clipboard'], input=text.encode(), timeout=2, check=True)
                return
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
        
        # 3. Try X11 with xsel
        if shutil.which('xsel'):
            try:
                subprocess.run(['xsel', '--clipboard', '--input'], input=text.encode(), timeout=2, check=True)
                return
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
        
        # 4. Try macOS
        if shutil.which('pbcopy'):
            try:
                subprocess.run(['pbcopy'], input=text.encode(), timeout=2, check=True)
                return
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
        
        # 5. Try Windows
        if shutil.which('clip'):
            try:
                subprocess.run(['clip'], input=text.encode(), timeout=2, check=True)
                return
            except (subprocess.SubprocessError, subprocess.TimeoutExpired):
                pass
            
        raise WhispasteError("Failed to write to clipboard")
