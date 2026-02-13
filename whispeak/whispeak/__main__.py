"""
Whispeak: Dead-Simple Text-to-Speech from Clipboard.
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

def worker_loop():
    """
    Worker that reads clipboard text and speaks it.
    Can be interrupted by SIGTERM/SIGINT.
    """
    CONFIG.pid_file.write_text(str(os.getpid()))
    
    should_stop = False
    def stop_signal_handler(signum, frame):
        nonlocal should_stop
        should_stop = True
        
    signal.signal(signal.SIGTERM, stop_signal_handler)
    signal.signal(signal.SIGINT, stop_signal_handler)
    
    try:
        System.notify("Reading clipboard...")
        text = Clipboard.read()
        
        if not text or not text.strip():
            System.notify("No text in clipboard")
            System.log("No text found in clipboard")
            return
        
        System.log(f"Read {len(text)} characters from clipboard")
        
        opts = CONFIG.get_opts()
        voice = opts.get('voice', 'marin')
        speed = opts.get('speed', 1.0)
        
        engine = AudioEngine()
        
        # Stream and play chunks in parallel (generate next while playing current)
        try:
            import queue
            import threading
            
            audio_queue = queue.Queue(maxsize=2)  # Buffer 2 chunks ahead
            generation_done = threading.Event()
            generation_error = [None]
            
            def generate_chunks():
                try:
                    for audio_chunk in engine.text_to_speech_chunked(text, voice=voice, speed=speed):
                        if should_stop:
                            break
                        audio_queue.put(audio_chunk)
                except Exception as e:
                    generation_error[0] = e
                finally:
                    generation_done.set()
            
            # Start generation in background
            gen_thread = threading.Thread(target=generate_chunks, daemon=True)
            gen_thread.start()
            
            # Play chunks as they arrive
            while not (generation_done.is_set() and audio_queue.empty()):
                if should_stop:
                    break
                try:
                    audio_chunk = audio_queue.get(timeout=0.5)
                    engine.play_audio(audio_chunk, lambda: should_stop)
                except queue.Empty:
                    if generation_error[0]:
                        raise generation_error[0]
                    continue
            
            if generation_error[0]:
                raise generation_error[0]
            
            if not should_stop:
                System.notify("Done!")
        except Exception as e:
            System.notify(f"Error: {str(e)}")
            System.log(f"Playback error: {e}")
            
    except Exception as e:
        System.notify(f"Critical Error: {e}")
        System.log(str(e))
    finally:
        CONFIG.cleanup()

def start_daemon(args):
    """Spawn the worker process in the background."""
    opts = {
        'voice': args.voice,
        'speed': args.speed
    }
    CONFIG.save_opts(opts)
    
    executable = sys.argv[0]
    System.log(f"Starting daemon: {executable} --daemon")
    
    env = os.environ.copy()
    env['PYTHONPATH'] = ':'.join(sys.path)
    
    subprocess.Popen(
        [executable, '--daemon'],
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        env=env
    )

def stop_daemon(pid):
    """Signal the existing worker process to stop speaking."""
    System.kill(pid)

def manage_daemon_state(args):
    """
    CLI Controller Logic:
    - If running -> Stop it (Stop speaking).
    - If stopped -> Start it (Begin speaking).
    """
    pid_file = CONFIG.pid_file
    
    if pid_file.exists():
        try:
            pid = int(pid_file.read_text().strip())
            if System.is_running(pid):
                stop_daemon(pid)
                return
        except Exception:
            pass
        pid_file.unlink(missing_ok=True)

    start_daemon(args)

def listen_loop():
    """
    Background listener that waits for hotkey and triggers whispeak.
    """
    from .hotkey import HotkeyListener, HotkeyParser
    
    CONFIG.load_env()
    
    hotkey_bind = os.environ.get('WHISPEAK_HOTKEY')
    
    if not hotkey_bind:
        print("Error: No hotkey configured. Set WHISPEAK_HOTKEY in .env")
        print("Example: WHISPEAK_HOTKEY='C-M-r'")
        sys.exit(1)
    
    if HotkeyParser.is_disabled(hotkey_bind):
        print("Hotkey is disabled (set to '=')")
        sys.exit(1)
    
    System.log(f"Listener started with hotkey: {hotkey_bind}")
    
    class ListenerArgs:
        voice = os.environ.get('WHISPEAK_VOICE', 'marin')
        try:
            speed = float(os.environ.get('WHISPEAK_SPEED', '1.0'))
        except ValueError:
            speed = 1.0
    
    args = ListenerArgs()
    
    listener = HotkeyListener()
    
    def on_hotkey():
        import threading
        System.log("Hotkey pressed")
        thread = threading.Thread(target=manage_daemon_state, args=(args,), daemon=True)
        thread.start()
    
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
    # Load .env first to get defaults
    CONFIG.load_env()
    
    # Get defaults from .env
    env_voice = os.environ.get('WHISPEAK_VOICE', 'marin')
    env_speed = os.environ.get('WHISPEAK_SPEED', '1.0')
    try:
        env_speed_float = float(env_speed)
    except ValueError:
        env_speed_float = 1.0
    
    parser = argparse.ArgumentParser(description="Whispeak: Text-to-Speech from Clipboard")
    parser.add_argument('--daemon', action='store_true', help=argparse.SUPPRESS)
    
    parser.add_argument('-v', '--voice', 
                       choices=['alloy', 'ash', 'ballad', 'cedar', 'coral', 'echo', 'fable', 'marin', 'nova', 'onyx', 'sage', 'shimmer', 'verse'],
                       default=env_voice,
                       help=f'TTS voice (default: {env_voice})')
    parser.add_argument('-s', '--speed', type=float, default=env_speed_float,
                       help=f'Speech speed (0.25 to 4.0, default: {env_speed_float})')
    
    parser.add_argument('--setup', action='store_true', help='Run interactive setup wizard')
    parser.add_argument('--setup-cwd', action='store_true', help='Run setup wizard for current directory .env')
    
    parser.add_argument('--listen', action='store_true', help='Run hotkey listener in background')
    parser.add_argument('--show-hotkey', action='store_true', help='Show current hotkey configuration')

    args = parser.parse_args()
    
    if args.setup:
        from .setup import run_setup
        run_setup('config')
        return
    
    if args.setup_cwd:
        from .setup import run_setup
        run_setup('cwd')
        return
    
    if args.show_hotkey:
        hotkey = os.environ.get('WHISPEAK_HOTKEY')
        voice = os.environ.get('WHISPEAK_VOICE')
        speed = os.environ.get('WHISPEAK_SPEED')
        
        if hotkey:
            from .hotkey import HotkeyParser
            if HotkeyParser.is_disabled(hotkey):
                print("Hotkey: disabled")
            else:
                print(f"Hotkey: {hotkey}")
            if voice:
                print(f"Voice: {voice}")
            if speed:
                print(f"Speed: {speed}")
        else:
            print("Hotkey: not configured")
        return
    
    if args.listen:
        if not os.environ.get('OPENAI_API_KEY'):
            print("No OpenAI API key found. Run 'whispeak --setup' to configure.")
            sys.exit(1)
        listen_loop()
        return

    if args.daemon:
        worker_loop()
    else:
        if not os.environ.get('OPENAI_API_KEY'):
            print("No OpenAI API key found.")
            from .setup import run_setup
            if not run_setup('config'):
                sys.exit(1)
            CONFIG.load_env()
            if not os.environ.get('OPENAI_API_KEY'):
                print("\nAPI key is required to use whispeak.")
                sys.exit(1)
        
        manage_daemon_state(args)

if __name__ == "__main__":
    main()
