"""
Audio Engine: Text-to-Speech and Playback logic.
"""
import os
import io
import wave
import threading
from typing import Optional, List
from .config import CONFIG
from .system import System

class AudioEngine:
    # TTS model limits - smaller chunks for faster generation
    TTS_MAX_CHARS = 500  # Smaller chunks = faster individual generation
    
    def __init__(self, sample_rate=24000):
        self.sample_rate = sample_rate
        self.should_stop = False
        self.playback_thread = None
    
    @staticmethod
    def chunk_text(text: str, max_chars: int = 4096, progressive: bool = False) -> List[str]:
        """
        Split text into chunks that fit within character limit.
        Tries to split on natural boundaries (newlines, periods, spaces).
        
        Args:
            text: Text to chunk
            max_chars: Maximum characters per chunk
            progressive: If True, use smaller chunks at start (250, 1000, then 2000)
        """
        if not progressive:
            if len(text) <= max_chars:
                return [text]
        
        # Progressive chunking: start small for faster first response
        if progressive:
            chunks = []
            remaining = text
            chunk_sizes = [250, 1000]  # First two chunks are smaller
            
            for size in chunk_sizes:
                if len(remaining) <= size:
                    chunks.append(remaining)
                    return chunks
                
                # Find natural break point
                chunk = remaining[:size]
                break_point = max(
                    chunk.rfind('. '),
                    chunk.rfind('! '),
                    chunk.rfind('? '),
                    chunk.rfind('\n')
                )
                if break_point > size * 0.5:  # At least halfway through
                    chunk = remaining[:break_point + 1]
                
                chunks.append(chunk)
                remaining = remaining[len(chunk):]
            
            # Rest of text uses normal chunking with 2000 char limit
            if remaining:
                rest_chunks = AudioEngine.chunk_text(remaining, max_chars=2000, progressive=False)
                chunks.extend(rest_chunks)
            
            return chunks
        
        chunks = []
        current_chunk = ""
        
        # Split on paragraphs first (double newlines)
        paragraphs = text.split('\n\n')
        
        for para in paragraphs:
            # If paragraph itself is too long, split on sentences
            if len(para) > max_chars:
                sentences = para.replace('. ', '.\n').replace('! ', '!\n').replace('? ', '?\n').split('\n')
                for sentence in sentences:
                    # If sentence is still too long, split on words
                    if len(sentence) > max_chars:
                        words = sentence.split(' ')
                        for word in words:
                            if len(current_chunk) + len(word) + 1 <= max_chars:
                                current_chunk += (word + ' ')
                            else:
                                if current_chunk:
                                    chunks.append(current_chunk.strip())
                                current_chunk = word + ' '
                    else:
                        if len(current_chunk) + len(sentence) + 1 <= max_chars:
                            current_chunk += sentence + ' '
                        else:
                            if current_chunk:
                                chunks.append(current_chunk.strip())
                            current_chunk = sentence + ' '
            else:
                # Add paragraph to current chunk if it fits
                if len(current_chunk) + len(para) + 2 <= max_chars:
                    if current_chunk:
                        current_chunk += '\n\n' + para
                    else:
                        current_chunk = para
                else:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    current_chunk = para
        
        # Add remaining chunk
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    @staticmethod
    def _concatenate_wav_audio(audio_parts: List[bytes]) -> bytes:
        """
        Concatenate multiple WAV audio files into a single WAV file.
        """
        if len(audio_parts) == 1:
            return audio_parts[0]
        
        # Parse first WAV to get parameters
        with wave.open(io.BytesIO(audio_parts[0]), 'rb') as first_wav:
            params = first_wav.getparams()
            all_frames = [first_wav.readframes(first_wav.getnframes())]
        
        # Append frames from remaining WAV files
        for audio_data in audio_parts[1:]:
            with wave.open(io.BytesIO(audio_data), 'rb') as wav:
                all_frames.append(wav.readframes(wav.getnframes()))
        
        # Create combined WAV
        output = io.BytesIO()
        with wave.open(output, 'wb') as out_wav:
            out_wav.setparams(params)
            out_wav.writeframes(b''.join(all_frames))
        
        return output.getvalue()
        
    def text_to_speech_chunked(self, text: str, voice: str = 'marin', speed: float = 1.0, chunk_callback=None):
        """
        Convert text to speech using OpenAI TTS API, yielding chunks as they're generated.
        Automatically chunks text if it exceeds the model's character limit.
        
        Args:
            text: Text to convert to speech
            voice: Voice to use (alloy, ash, ballad, cedar, coral, echo, fable, marin, nova, onyx, sage, shimmer, verse)
            speed: Speed of speech (0.25 to 4.0)
            chunk_callback: Optional callback function called with each audio chunk
            
        Yields:
            Audio data as bytes in WAV format for each chunk
        """
        CONFIG.load_env()
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            System.notify("Error: OPENAI_API_KEY not found")
            return None

        # Lazy Import: OpenAI client is heavy
        try:
            from openai import OpenAI, APIError, APIConnectionError, RateLimitError, APITimeoutError
        except ImportError:
            System.notify("Error: openai library not installed")
            return None
        
        if not text or not text.strip():
            System.notify("Error: Empty text to speak")
            return None
        
        # Clamp speed to valid range
        speed = max(0.25, min(4.0, speed))
        
        System.log(f"Converting text to speech: {len(text)} chars, voice={voice}, speed={speed}")
        
        # Check if text needs chunking - use progressive chunking for faster start
        chunks = self.chunk_text(text, self.TTS_MAX_CHARS, progressive=True)
        if len(chunks) > 1:
            System.log(f"Text split into {len(chunks)} chunks")
            System.notify(f"Generating speech ({len(chunks)} parts)...")
        
        try:
            client = OpenAI(api_key=api_key, timeout=30.0)
            
            System.notify("Speaking...")
            
            for i, chunk in enumerate(chunks):
                if len(chunks) > 1:
                    System.log(f"Processing chunk {i+1}/{len(chunks)}: {len(chunk)} chars")
                
                # Use streaming for faster playback
                with client.audio.speech.with_streaming_response.create(
                    model="gpt-4o-mini-tts",
                    voice=voice,
                    input=chunk,
                    speed=speed,
                    response_format="wav"
                ) as response:
                    audio_bytes = response.read()
                    System.log(f"Generated audio chunk: {len(audio_bytes)} bytes")
                    
                    if chunk_callback:
                        chunk_callback(audio_bytes)
                    
                    yield audio_bytes
            
        except APIConnectionError as e:
            System.notify("Connection Error: Unable to reach OpenAI API")
            System.log(f"Connection error: {e}")
            return None
            
        except APITimeoutError as e:
            System.notify("Timeout: Request took too long")
            System.log(f"Timeout error: {e}")
            return None
            
        except RateLimitError as e:
            System.notify("Rate Limit: Too many requests")
            System.log(f"Rate limit error: {e}")
            return None
            
        except APIError as e:
            System.notify(f"API Error: {str(e)}")
            System.log(f"API error: {e}")
            return None
            
        except Exception as e:
            System.notify(f"Unexpected Error: {str(e)}")
            System.log(f"Unexpected error: {e}")
            return None
    
    def play_audio(self, audio_data: bytes, check_stop_fn=None) -> bool:
        """
        Play audio data through speakers.
        Can be interrupted if check_stop_fn returns True.
        
        Args:
            audio_data: WAV file as bytes
            check_stop_fn: Optional function that returns True to stop playback
            
        Returns:
            True if playback completed, False if interrupted
        """
        if not audio_data:
            System.notify("Error: No audio data to play")
            return False
        
        try:
            import sounddevice as sd
            import numpy as np
        except ImportError:
            System.notify("Error: sounddevice library not installed")
            return False
        
        try:
            # Parse WAV data
            with wave.open(io.BytesIO(audio_data), 'rb') as wf:
                sample_rate = wf.getframerate()
                channels = wf.getnchannels()
                sample_width = wf.getsampwidth()
                audio_frames = wf.readframes(wf.getnframes())
            
            # Convert to numpy array
            if sample_width == 1:
                audio_array = np.frombuffer(audio_frames, dtype=np.uint8)
                audio_array = (audio_array.astype(np.float32) - 128) / 128.0
            elif sample_width == 2:
                audio_array = np.frombuffer(audio_frames, dtype=np.int16)
                audio_array = audio_array.astype(np.float32) / 32768.0
            else:
                System.notify(f"Error: Unsupported sample width: {sample_width}")
                return False
            
            # Reshape for channels
            if channels == 2:
                audio_array = audio_array.reshape(-1, 2)
            elif channels == 1:
                audio_array = audio_array.reshape(-1, 1)
            
            System.log(f"Playing audio: {sample_rate}Hz, {channels}ch, {len(audio_array)} samples")
            System.notify("Speaking...")
            
            # Play audio
            completed = [True]
            
            def playback_worker():
                try:
                    sd.play(audio_array, sample_rate, blocking=False)
                    
                    while sd.get_stream().active:
                        if check_stop_fn and check_stop_fn():
                            sd.stop()
                            completed[0] = False
                            break
                        sd.sleep(50)
                    
                    sd.wait()
                except Exception as e:
                    System.log(f"Playback error: {e}")
                    completed[0] = False
            
            playback_thread = threading.Thread(target=playback_worker, daemon=True)
            playback_thread.start()
            playback_thread.join()
            
            if completed[0]:
                System.log("Playback completed")
            else:
                System.log("Playback interrupted")
            
            return completed[0]
            
        except Exception as e:
            System.notify(f"Playback Error: {str(e)}")
            System.log(f"Playback error: {e}")
            return False
