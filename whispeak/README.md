# Whispeak

Dead-simple text-to-speech from clipboard selection.

> **Cost Warning**: Text-to-speech (whispeak) is significantly more expensive than speech-to-text (whispaste).  
> - TTS: $15.00 per 1M characters  
> - STT: $0.006 per minute of audio

## What

Whispeak reads text from your clipboard (or selected text on Linux) and speaks it aloud using OpenAI's TTS API.

- **Single command**: `whispeak` - reads clipboard and speaks
- **Linux selection support**: Reads selected text (primary selection) first on Linux
- **Interruptible**: Run again to stop
- **Global hotkey**: Optional background listener
- **6 voices**: alloy, echo, fable, onyx, nova, shimmer
- **Variable speed**: 0.25x to 4.0x

## Quick Start

```bash
# Install
pip install whispeak

# Setup (configure API key, voice, hotkey)
whispeak --setup

# Use
whispeak  # Copy/select text first
```

## Clipboard Behavior

### Linux
- **Primary selection** (selected text): Tried first automatically
- **System clipboard** (Ctrl+C): Used as fallback

### macOS/Windows
- **System clipboard** only (standard copy/paste)

## Usage

```bash
# Basic
whispeak

# With voice
whispeak --voice nova

# With speed
whispeak --speed 1.5

# Background listener
whispeak --listen &
```

## Configuration

`~/.config/whispeak/.env`:

```bash
OPENAI_API_KEY="sk-..."
WHISPEAK_VOICE="alloy"
WHISPEAK_SPEED="1.0"
WHISPEAK_HOTKEY="C-M-r"  # Ctrl+Alt+R
```

## Voices

- **alloy**: Neutral
- **echo**: Male
- **fable**: British
- **onyx**: Deep
- **nova**: Female
- **shimmer**: Soft

## Requirements

- Python 3.12+
- OpenAI API key
- Linux: `libportaudio2`, `wl-clipboard` or `xclip`

## License

MIT
