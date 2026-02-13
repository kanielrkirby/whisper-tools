"""
Interactive setup wizard for whispaste configuration.
"""
import os
import sys
from pathlib import Path
from .config import CONFIG

# ANSI color codes
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
BLUE = "\033[34m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
RED = "\033[31m"

def print_header(text):
    """Print a bold header."""
    print(f"\n{BOLD}{BLUE}{text}{RESET}")

def print_info(text):
    """Print info text."""
    print(f"{DIM}{text}{RESET}")

def print_success(text):
    """Print success message."""
    print(f"{GREEN}✓{RESET} {text}")

def print_error(text):
    """Print error message."""
    print(f"{RED}✗{RESET} {text}")

def print_value(label, value):
    """Print a labeled value."""
    print(f"  {CYAN}{label}:{RESET} {value}")

def prompt(question, default=None, password=False):
    """
    Simple input prompt with optional default.
    - Press Enter to keep default
    - Enter "" (empty quotes) to clear value
    """
    if default:
        # Show default value (masked if password)
        display_default = "***" if password and default else default
        prompt_text = f"{BOLD}{question}{RESET} {DIM}[{display_default}]{RESET}: "
    else:
        prompt_text = f"{BOLD}{question}{RESET}: "
    
    if password:
        import getpass
        value = getpass.getpass(prompt_text)
    else:
        value = input(prompt_text)
    
    # Handle empty quotes as explicit clear
    if value.strip() in ('""', "''"):
        return ""
    
    # Empty input keeps default
    return value.strip() if value.strip() else default

def confirm(question, default=True):
    """Yes/no confirmation prompt."""
    default_str = "Y/n" if default else "y/N"
    response = input(f"{BOLD}{question}{RESET} {DIM}[{default_str}]{RESET}: ").strip().lower()
    
    if not response:
        return default
    return response in ('y', 'yes')

def select(question, choices):
    """Simple selection from a list."""
    print(f"\n{BOLD}{question}{RESET}")
    for i, choice in enumerate(choices, 1):
        print(f"  {DIM}{i}.{RESET} {choice}")
    
    while True:
        try:
            selection = input(f"{BOLD}Enter choice{RESET} {DIM}[1-{len(choices)}]{RESET}: ").strip()
            idx = int(selection) - 1
            if 0 <= idx < len(choices):
                return choices[idx]
        except ValueError:
            pass
        print_error(f"Invalid choice. Please enter a number between 1 and {len(choices)}")

def generate_env_template(api_key=None, hotkey=None):
    """Generate .env file content."""
    template = """# IMPORTANT: This file contains sensitive credentials
# Permissions should be 600 (owner read/write only)
# Run: chmod 600 .env

"""
    
    if api_key:
        template += f'OPENAI_API_KEY="{api_key}"\n\n'
    else:
        template += '# OPENAI_API_KEY="sk-proj-..."\n\n'
    
    template += """# Hotkey Configuration (Vim-style: C=Ctrl, M=Alt, S=Shift)
# Examples: C-M-space (Ctrl+Alt+Space), M-f9 (Alt+F9), C-S-v (Ctrl+Shift+V)
# Set to "=" to disable
"""
    
    if hotkey:
        template += f'WHISPASTE_HOTKEY="{hotkey}"\n\n'
    else:
        template += '# WHISPASTE_HOTKEY="C-M-space"\n\n'
    
    template += """# Optional: Hotkey mode settings
# WHISPASTE_HOTKEY_CLIPBOARD="true"
# WHISPASTE_HOTKEY_PROMPT="Clean up this transcribed speech..."
# WHISPASTE_HOTKEY_MODEL="gpt-4o-mini"
"""
    
    return template

def setup_wizard(env_path: Path):
    """Run interactive setup wizard."""
    print(f"\n{BOLD}{BLUE}╔═══════════════════════════════════════╗{RESET}")
    print(f"{BOLD}{BLUE}║   Whispaste Configuration Setup      ║{RESET}")
    print(f"{BOLD}{BLUE}╚═══════════════════════════════════════╝{RESET}\n")
    
    print_info("This wizard will help you configure whispaste.")
    print_info("• Press Enter to keep current values")
    print_info('• Enter "" (empty quotes) to clear a value\n')
    
    # Load existing configuration
    existing_config = {}
    if env_path.exists():
        print_info(f"Found existing configuration at: {env_path}")
        print_info("Loading current values...\n")
        
        # Parse existing .env file
        try:
            from dotenv import dotenv_values
            existing_config = dotenv_values(env_path)
        except Exception:
            pass
    
    config = {}
    
    # 1. OpenAI API Key
    print_header("1. OpenAI API Key")
    print_info("Required for transcription via OpenAI Whisper API")
    print_info("Get your API key from: https://platform.openai.com/api-keys")
    
    current_key = existing_config.get('OPENAI_API_KEY', '')
    if current_key:
        print_info(f"Current: {current_key[:20]}...{current_key[-4:]}")
    print()
    
    api_key = prompt("Enter your OpenAI API key", default=current_key, password=False)
    if api_key:
        config['api_key'] = api_key
        print_success("API key configured")
    else:
        print_info("No API key set")
    
    # 2. Hotkey Configuration
    print_header("\n2. Global Hotkey")
    print_info("Configure a global hotkey to trigger voice recording")
    print_info("Format: Vim-style keybinds (C=Ctrl, M=Alt, S=Shift)")
    print_info("Examples: C-M-space, M-f9, C-S-v\n")
    
    current_hotkey = existing_config.get('WHISPASTE_HOTKEY', '')
    
    # Loop until we get a valid hotkey or user skips
    hotkey = None
    while True:
        input_hotkey = prompt("Enter hotkey", default=current_hotkey)
        
        if not input_hotkey:
            # User entered empty - skip hotkey config
            print_info("Skipping hotkey configuration")
            break
        
        # Validate the hotkey format
        from .hotkey import HotkeyParser
        parsed = HotkeyParser.parse(input_hotkey)
        
        if not parsed:
            print_error(f"Invalid keybind format: {input_hotkey}")
            print_info("Use format like: C-M-space, M-f9, C-S-v")
            if not confirm("Try again?", default=True):
                if current_hotkey:
                    config['hotkey'] = current_hotkey
                    print_info(f"Keeping previous hotkey: {current_hotkey}")
                break
            continue
        
        # Test if the hotkey can be registered
        print_info(f"Testing hotkey registration...")
        from .hotkey import HotkeyListener
        test_listener = HotkeyListener()
        
        test_success = False
        def test_callback():
            nonlocal test_success
            test_success = True
        
        if test_listener.register(input_hotkey, test_callback):
            test_listener.unregister_all()
            hotkey = input_hotkey
            config['hotkey'] = hotkey
            print_success(f"Hotkey configured: {hotkey}")
            break
        else:
            print_error(f"Failed to register hotkey: {input_hotkey}")
            print_info("This may require additional permissions or may conflict with system hotkeys")
            if not confirm("Try a different hotkey?", default=True):
                if current_hotkey:
                    config['hotkey'] = current_hotkey
                    print_info(f"Keeping previous hotkey: {current_hotkey}")
                break
    
    # 3. Optional Settings
    print_header("\n3. Optional Settings")
    
    current_clipboard = existing_config.get('WHISPASTE_HOTKEY_CLIPBOARD', '').lower() in ('true', '1', 'yes')
    current_prompt = existing_config.get('WHISPASTE_HOTKEY_PROMPT', '')
    current_model = existing_config.get('WHISPASTE_HOTKEY_MODEL', '')
    
    # Clipboard mode
    clipboard_default = current_clipboard
    if confirm("Copy to clipboard instead of typing?", default=clipboard_default):
        config['clipboard'] = True
    
    # Post-processing prompt
    print()
    custom_prompt = prompt("Post-processing prompt (optional)", default=current_prompt)
    if custom_prompt:
        config['prompt'] = custom_prompt
        print_success("Prompt configured")
    
    # Model selection
    print()
    model = prompt("Model for post-processing (optional)", default=current_model)
    if model:
        config['model'] = model
        print_success("Model configured")
    
    # Generate and write .env file
    print_header("\n4. Writing Configuration")
    
    env_content = generate_env_template(
        api_key=config.get('api_key'),
        hotkey=config.get('hotkey')
    )
    
    # Add optional settings as comments or values
    if config.get('clipboard'):
        env_content += '\nWHISPASTE_HOTKEY_CLIPBOARD="true"\n'
    if config.get('prompt'):
        env_content += f'\nWHISPASTE_HOTKEY_PROMPT="{config["prompt"]}"\n'
    
    try:
        # Ensure parent directory exists
        env_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write file
        env_path.write_text(env_content)
        
        # Set secure permissions
        env_path.chmod(0o600)
        
        print_success(f"Configuration saved to: {env_path}")
        print_success("File permissions set to 600 (owner-only)")
        
    except Exception as e:
        print_error(f"Failed to write configuration: {e}")
        return False
    
    # Summary
    print_header("\nConfiguration Summary")
    print_value("Config file", str(env_path))
    if config.get('api_key'):
        print_value("API key", "*** (hidden)")
    if config.get('hotkey'):
        print_value("Hotkey", config['hotkey'])
    if config.get('clipboard'):
        print_value("Clipboard mode", "enabled")
    
    # Next steps
    print_header("\nNext Steps")
    print(f"  1. Test recording: {CYAN}whispaste{RESET}")
    if config.get('hotkey'):
        print(f"  2. Start listener:  {CYAN}whispaste --listen &{RESET}")
        print(f"     (Add to your window manager init script)")
    print(f"  3. View help:      {CYAN}whispaste --help{RESET}")
    
    print(f"\n{GREEN}Setup complete!{RESET} 🎉\n")
    return True

def run_setup(location='config'):
    """
    Run setup wizard.
    
    Args:
        location: 'config' for ~/.config/whispaste/.env or 'cwd' for current directory
    """
    if location == 'config':
        env_path = CONFIG.env_file
    else:
        env_path = Path.cwd() / '.env'
    
    try:
        return setup_wizard(env_path)
    except KeyboardInterrupt:
        print(f"\n\n{YELLOW}Setup cancelled.{RESET}")
        return False
    except Exception as e:
        print_error(f"Setup failed: {e}")
        return False
