"""
System Facade: Handles low-level OS interactions (Subprocess, Notifications, Process Management).
"""
import subprocess
import platform
import signal
import os
import shutil
import logging
from typing import List, Optional
from .config import CONFIG

# Configure logging
_logger = None

def _get_logger():
    """Get or initialize the whispeak logger."""
    global _logger
    if _logger is not None:
        return _logger
    
    _logger = logging.getLogger('whispeak')
    _logger.setLevel(logging.DEBUG)
    
    # Remove any existing handlers
    _logger.handlers.clear()
    
    # File handler with timestamps and PID
    try:
        handler = logging.FileHandler(CONFIG.log_file)
        formatter = logging.Formatter(
            '%(asctime)s.%(msecs)03d [pid:%(process)d] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        _logger.addHandler(handler)
    except Exception:
        pass
    
    return _logger

class Logger:
    """Logger facade for easy access to logging methods"""
    @staticmethod
    def debug(msg: str):
        try:
            _get_logger().debug(msg)
        except: pass
    
    @staticmethod
    def info(msg: str):
        try:
            _get_logger().info(msg)
        except: pass
    
    @staticmethod
    def warning(msg: str):
        try:
            _get_logger().warning(msg)
        except: pass
    
    @staticmethod
    def error(msg: str):
        try:
            _get_logger().error(msg)
        except: pass
    
    @staticmethod
    def critical(msg: str):
        try:
            _get_logger().critical(msg)
        except: pass

class System:
    logger = Logger()
    
    @staticmethod
    def log(msg: str):
        """Convenience method for info logs"""
        System.logger.info(msg)

    @staticmethod
    def run(cmd: List[str], input_text: Optional[str] = None) -> bool:
        """
        Robust subprocess wrapper with automatic logging.
        """
        cmd_str = ' '.join(cmd[:2]) if len(cmd) > 1 else cmd[0]
        has_input = " <stdin>" if input_text else ""
        
        if not shutil.which(cmd[0]):
            System.logger.debug(f"Command: {cmd_str}{has_input} -> FAIL (not found)")
            return False
            
        try:
            subprocess.run(
                cmd,
                input=input_text.encode() if input_text else None,
                check=True,
                timeout=5,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            System.logger.debug(f"Command: {cmd_str}{has_input} -> OK")
            return True
        except (subprocess.SubprocessError, FileNotFoundError):
            System.logger.debug(f"Command: {cmd_str}{has_input} -> FAIL")
            return False

    @staticmethod
    def notify(msg: str):
        """
        Send a desktop notification.
        """
        system = platform.system()
        if system == 'Linux':
            System.run(['notify-send', '-r', '99999', '-h', 'string:x-dunst-stack-tag:whispeak', 'whispeak', msg])
        elif system == 'Darwin':
            System.run(['osascript', '-e', f'display notification "{msg}" with title "whispeak"'])
        elif system == 'Windows':
            ps_cmd = f"""
            [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
            $template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText01)
            $template.SelectSingleNode("//text[@id='1']").InnerText = "{msg}"
            [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("whispeak").Show($template)
            """
            System.run(['powershell', '-Command', ps_cmd])

    @staticmethod
    def is_running(pid: int) -> bool:
        """
        Check if a process with the given PID is running.
        """
        try:
            if platform.system() == 'Windows':
                output = subprocess.check_output(['tasklist', '/FI', f'PID eq {pid}'])
                return str(pid) in str(output)
            else:
                os.kill(pid, 0)
            return True
        except (OSError, subprocess.SubprocessError):
            return False

    @staticmethod
    def kill(pid: int):
        """
        Terminate a process.
        """
        try:
            if platform.system() == 'Windows':
                subprocess.run(['taskkill', '/PID', str(pid), '/F'])
            else:
                os.kill(pid, signal.SIGTERM)
        except: pass
