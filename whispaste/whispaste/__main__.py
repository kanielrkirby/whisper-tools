"""
Whispaste: Dead-Simple Voice-to-Paste.
CLI Entry Point & Daemon Logic.
"""
import sys
import os
import signal
import json
import argparse
import subprocess
from .config import CONFIG
from .system import System
from .audio import AudioEngine
from .clipboard import Clipboard
from .injector import Injector

TEMPLATES = {
    'cleanup': 'Clean up this transcribed speech. Fix grammar, punctuation, and remove filler words. Keep original meaning. Output only cleaned text.',
    'email': 'Format this as a professional email. Output only the email body.',
    'code': 'Format this as code. Detect the language. Output only the code block.'
}

def worker_loop():
    """
    Optimized worker with instant recording start.
    Pre-warms audio system then records immediately.
    """
    # 1. Setup PID
    CONFIG.pid_file.write_text(str(os.getpid()))
    
    should_stop = False
    def stop_signal_handler(signum, frame):
        nonlocal should_stop
        should_stop = True
        
    signal.signal(signal.SIGTERM, stop_signal_handler)
    signal.signal(signal.SIGINT, stop_signal_handler)
    
    try:
        # 2. Start recording IMMEDIATELY - no pre-warming delay
        System.notify("Listening...")
        engine = AudioEngine()  # Lightweight, no pre-warming
        audio = engine.record_until_stop(lambda: should_stop)
        
        # 4. Transcribe & Action
        if audio is not None:
            # Reload opts (passed from the CLI trigger)
            opts = CONFIG.get_opts()
            
            text = engine.transcribe(
                audio, 
                post_prompt=opts.get('prompt'),
                post_model=opts.get('model')
            )
            
            if text:
                if opts.get('clipboard', False):
                    if Clipboard.write(text):
                        System.notify("Copied to clipboard!")
                    else:
                        System.notify("Failed to copy.")
                else:
                    Injector.insert(text)
        else:
            System.notify("No audio recorded.")
            
    except Exception as e:
        System.notify(f"Critical Error: {e}")
        System.log(str(e))
    finally:
        CONFIG.cleanup()

def start_daemon(args):
    """Spawn the worker process in the background."""
    import os
    
    # Save options for the worker to read
    opts = {
        'clipboard': args.clipboard,
        'prompt': args.prompt,
        'model': args.model
    }
    CONFIG.save_opts(opts)
    
    # Launch the worker package as a detached subprocess
    # Use sys.argv[0] to preserve the wrapped executable path in Nix
    executable = sys.argv[0]  # This will be the whispaste wrapper, not bare python
    System.log(f"Starting daemon: {executable} --daemon")
    
    # Preserve the current environment including PYTHONPATH
    env = os.environ.copy()
    # Add current sys.path to PYTHONPATH to ensure daemon has same Python path
    env['PYTHONPATH'] = ':'.join(sys.path)
    
    subprocess.Popen(
        [executable, '--daemon'],
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        env=env  # Pass environment with full Python path
    )

def stop_daemon(pid):
    """Signal the existing worker process to stop recording and process."""
    System.kill(pid)  # Sends SIGTERM

def manage_daemon_state(args):
    """
    CLI Controller Logic:
    - If running -> Stop it (Process audio).
    - If stopped -> Start it (Begin recording).
    """
    pid_file = CONFIG.pid_file
    
    # Check for existing process
    if pid_file.exists():
        try:
            pid = int(pid_file.read_text().strip())
            if System.is_running(pid):
                stop_daemon(pid)
                return
        except Exception:
            pass
        # PID file exists but process is dead (stale)
        pid_file.unlink(missing_ok=True)

    # If we get here, no valid daemon is running
    start_daemon(args)

def listen_loop():
    """
    Simple background listener that waits for hotkey and triggers whispaste.
    Reads WHISPASTE_HOTKEY from .env and runs forever.
    """
    from .hotkey import HotkeyListener, HotkeyParser
    
    # Load environment variables
    CONFIG.load_env()
    
    # Load hotkey configuration from .env
    hotkey_bind = os.environ.get('WHISPASTE_HOTKEY')
    
    if not hotkey_bind:
        print("Error: No hotkey configured. Set WHISPASTE_HOTKEY in .env")
        print("Example: WHISPASTE_HOTKEY='C-M-space'")
        sys.exit(1)
    
    # Check if hotkey is disabled
    if HotkeyParser.is_disabled(hotkey_bind):
        print("Hotkey is disabled (set to '=')")
        sys.exit(1)
    
    System.log(f"Listener started with hotkey: {hotkey_bind}")
    
    # Create args from environment
    class ListenerArgs:
        clipboard = os.environ.get('WHISPASTE_HOTKEY_CLIPBOARD', '').lower() in ('true', '1', 'yes')
        prompt = os.environ.get('WHISPASTE_HOTKEY_PROMPT')
        model = os.environ.get('WHISPASTE_HOTKEY_MODEL')
    
    args = ListenerArgs()
    
    # Setup hotkey listener
    listener = HotkeyListener()
    
    def on_hotkey():
        """Callback when hotkey is pressed - trigger normal flow in a thread."""
        import threading
        System.log("Hotkey pressed")
        thread = threading.Thread(target=manage_daemon_state, args=(args,), daemon=True)
        thread.start()
    
    # Register and wait
    if listener.register(hotkey_bind, on_hotkey):
        System.log(f"Hotkey listener registered: {hotkey_bind}")
        try:
            listener.wait()
        except KeyboardInterrupt:
            listener.unregister_all()
            System.log("Listener stopped")
    else:
        print(f"Failed to register hotkey: {hotkey_bind}")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Whispaste: Voice-to-Paste")
    # --daemon is an internal flag used by the worker process
    parser.add_argument('--daemon', action='store_true', help=argparse.SUPPRESS)
    
    parser.add_argument('-c', '--clipboard', action='store_true', help='Copy to clipboard only, do not type')
    parser.add_argument('-p', '--prompt', help='Post-processing prompt')
    parser.add_argument('-m', '--model', help='Post-processing model (default: gpt-4o-mini)')
    parser.add_argument('-t', '--template', choices=TEMPLATES.keys(), help='Use a preset prompt template')
    
    # Setup and configuration
    parser.add_argument('--setup', action='store_true', help='Run interactive setup wizard')
    parser.add_argument('--setup-cwd', action='store_true', help='Run setup wizard for current directory .env')
    
    # Hotkey listener
    parser.add_argument('--listen', action='store_true', help='Run hotkey listener in background (reads WHISPASTE_HOTKEY from .env)')
    parser.add_argument('--show-hotkey', action='store_true', help='Show current hotkey configuration from .env')

    args = parser.parse_args()
    
    # Run setup wizard
    if args.setup:
        from .setup import run_setup
        run_setup('config')
        return
    
    if args.setup_cwd:
        from .setup import run_setup
        run_setup('cwd')
        return
    
    # Show hotkey config
    if args.show_hotkey:
        CONFIG.load_env()
        hotkey = os.environ.get('WHISPASTE_HOTKEY')
        clipboard = os.environ.get('WHISPASTE_HOTKEY_CLIPBOARD')
        prompt = os.environ.get('WHISPASTE_HOTKEY_PROMPT')
        model = os.environ.get('WHISPASTE_HOTKEY_MODEL')
        
        if hotkey:
            from .hotkey import HotkeyParser
            if HotkeyParser.is_disabled(hotkey):
                print(f"Hotkey: disabled (set to '=')")
            else:
                print(f"Hotkey: {hotkey}")
            if clipboard:
                print(f"Clipboard mode: {clipboard}")
            if prompt:
                print(f"Prompt: {prompt}")
            if model:
                print(f"Model: {model}")
        else:
            print("Hotkey: not configured")
            print("Set WHISPASTE_HOTKEY in .env file")
        return
    
    # Run listener
    if args.listen:
        # Check if API key is configured
        CONFIG.load_env()
        if not os.environ.get('OPENAI_API_KEY'):
            print("No OpenAI API key found. Run 'whispaste --setup' to configure.")
            sys.exit(1)
        listen_loop()
        return
    
    # Resolve Template
    if args.template:
        args.prompt = TEMPLATES[args.template]

    if args.daemon:
        # We are the background worker
        worker_loop()
    else:
        # Check if API key is configured, if not run setup
        CONFIG.load_env()
        if not os.environ.get('OPENAI_API_KEY'):
            print("No OpenAI API key found.")
            from .setup import run_setup
            if not run_setup('config'):
                sys.exit(1)
            # Reload env after setup
            CONFIG.load_env()
            if not os.environ.get('OPENAI_API_KEY'):
                print("\nAPI key is required to use whispaste.")
                print("Run 'whispaste --setup' to configure.")
                sys.exit(1)
        
        # We are the user CLI
        manage_daemon_state(args)

if __name__ == "__main__":
    main()
