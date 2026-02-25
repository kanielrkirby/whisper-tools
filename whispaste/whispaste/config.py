"""
Configuration management for Whispaste.
"""
import os
import json
import platform
from pathlib import Path
from typing import Dict, Any

class Config:
    APP_NAME = "whispaste"
    
    @staticmethod
    def get_dir() -> Path:
        system = platform.system()
        if system == 'Windows':
            base = os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local')
        elif system == 'Darwin':
            base = Path.home() / 'Library' / 'Application Support'
        else:
            base = os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')
        path = Path(base) / Config.APP_NAME
        path.mkdir(parents=True, exist_ok=True)
        
        # Ensure config directory has secure permissions (700)
        try:
            path.chmod(0o700)
        except Exception:
            pass
        
        return path

    @property
    def pid_file(self) -> Path: return self.get_dir() / 'recorder.pid'
    
    @property
    def log_file(self) -> Path: return self.get_dir() / 'debug.log'
    
    @property
    def env_file(self) -> Path: return self.get_dir() / '.env'
    
    @property
    def opts_file(self) -> Path: return self.get_dir() / 'opts.json'

    def load_env(self):
        """Lazy load environment variables."""
        # We don't import dotenv at module level to keep startup fast
        from dotenv import load_dotenv
        
        # Generate template .env if it doesn't exist
        if not self.env_file.exists():
            self._generate_env_template()
        
        # Check and fix permissions on config .env file
        if self.env_file.exists():
            self._ensure_secure_permissions(self.env_file)
        
        load_dotenv(self.env_file)
        
        # Check CWD .env file permissions too
        cwd_env = Path.cwd() / '.env'
        if cwd_env.exists():
            self._ensure_secure_permissions(cwd_env)
        
        load_dotenv() # Check CWD as well
    
    def _generate_env_template(self):
        """Generate a template .env file if it doesn't exist."""
        template = """# IMPORTANT: This file contains sensitive credentials
# Permissions should be 600 (owner read/write only)
# Run: chmod 600 .env

# OpenAI API Key (required for transcription)
# Get your key from: https://platform.openai.com/api-keys
OPENAI_API_KEY=""

# Paste keybinding (default: shift+Insert on Linux/Windows, cmd+v on Mac)
# Shift+Insert works in most terminals and GUI apps across platforms
# Change this if needed: "ctrl+shift+v", "ctrl+v", etc.
# WHISPASTE_PASTE_KEY="shift+Insert"

# Hotkey Configuration (Vim-style: C=Ctrl, M=Alt, S=Shift)
# Examples: C-M-space (Ctrl+Alt+Space), M-f9 (Alt+F9), C-S-v (Ctrl+Shift+V)
# Set to "=" to disable
# WHISPASTE_HOTKEY="C-M-space"

# Optional: Hotkey mode settings
# WHISPASTE_HOTKEY_CLIPBOARD="true"
# WHISPASTE_HOTKEY_PROMPT="Clean up this transcribed speech..."
# WHISPASTE_HOTKEY_MODEL="gpt-4o-mini"

# Run 'whispaste --setup' for interactive configuration
"""
        
        try:
            self.env_file.write_text(template)
            self.env_file.chmod(0o600)
            import sys
            print(f"Created template config: {self.env_file}", file=sys.stderr)
            print(f"Run 'whispaste --setup' to configure interactively", file=sys.stderr)
        except Exception:
            pass
    
    def _ensure_secure_permissions(self, file_path: Path):
        """Ensure file has secure permissions (600 - owner read/write only)."""
        import stat
        
        try:
            current_stat = file_path.stat()
            current_mode = current_stat.st_mode
            
            # Check if file is readable by group or others
            if current_mode & (stat.S_IRGRP | stat.S_IWGRP | stat.S_IROTH | stat.S_IWOTH):
                # Fix permissions to 600 (rw-------)
                file_path.chmod(0o600)
                import sys
                print(f"Warning: Fixed insecure permissions on {file_path}", file=sys.stderr)
        except Exception:
            # If we can't check/fix permissions, just continue
            pass

    def save_opts(self, opts: Dict[str, Any]):
        self.opts_file.write_text(json.dumps(opts))

    def get_opts(self) -> Dict[str, Any]:
        if not self.opts_file.exists():
            return {}
        try:
            return json.loads(self.opts_file.read_text())
        except:
            return {}

    def cleanup(self):
        """Clean up temporary files."""
        try:
            if self.pid_file.exists(): self.pid_file.unlink()
            if self.opts_file.exists(): self.opts_file.unlink()
        except: pass

# Singleton instance
CONFIG = Config()
