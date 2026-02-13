"""
Audio Engine: Recording and Transcription logic.
Note: Optimized for instant recording start.
"""
import os
import wave
import io
import time
from typing import Optional
from .config import CONFIG
from .system import System

class AudioEngine:
    def __init__(self, sample_rate=16000):
        self.sample_rate = sample_rate
        self.buffer = []
        
    def record_until_stop(self, check_stop_fn):
        """
        Records audio until check_stop_fn returns True.
        Imports and starts recording as fast as possible.
        """
        # Import at call time for fastest possible startup
        import sounddevice as sd
        import numpy as np
        
        def callback(indata, frames, time, status):
            self.buffer.append(indata.copy())
            
        # Start recording immediately - PortAudio init happens here
        with sd.InputStream(samplerate=self.sample_rate, channels=1, callback=callback):
            while not check_stop_fn():
                sd.sleep(50)
                
        if not self.buffer:
            return None
        return np.concatenate(self.buffer)

    def _calculate_timeout(self, audio_duration: float) -> float:
        """
        Calculate timeout based on audio duration.
        Formula: 5s audio -> 5s timeout, 60s audio -> 15s timeout
        """
        if audio_duration <= 5:
            return 5.0
        elif audio_duration <= 60:
            # Linear interpolation: 5s->5s, 60s->15s
            return 5.0 + (audio_duration - 5) * (10.0 / 55.0)
        else:
            # For longer audio: ~15s + small overhead
            return 15.0 + (audio_duration - 60) * 0.15
    
    def transcribe(self, audio_data, post_prompt=None, post_model=None) -> Optional[str]:
        """
        Sends audio data to OpenAI Whisper API with dynamic timeout and retry logic.
        """
        if audio_data is None:
            System.notify("Error: No audio data to transcribe")
            return None
        
        CONFIG.load_env()
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            System.notify("Error: OPENAI_API_KEY not found")
            return None

        # Lazy Import: OpenAI client is heavy
        import numpy as np
        from openai import OpenAI, APIError, APIConnectionError, RateLimitError, APITimeoutError
        
        # Validate audio data
        if len(audio_data) == 0:
            System.notify("Error: Empty audio recording")
            return None
        
        # Calculate audio duration and timeout
        audio_duration = len(audio_data) / self.sample_rate
        timeout = self._calculate_timeout(audio_duration)
        System.log(f"Audio duration: {audio_duration:.1f}s, timeout: {timeout:.1f}s")
        
        # Convert numpy array to WAV in memory
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            # Normalize and convert to 16-bit PCM
            wf.writeframes((audio_data * 32767).astype(np.int16).tobytes())
        wav_buffer.seek(0)
        wav_buffer.name = "audio.wav" 

        client = OpenAI(api_key=api_key, timeout=timeout)
        
        # Retry logic with exponential backoff
        max_retries = 3
        base_delay = 1.0
        
        for attempt in range(max_retries):
            try:
                System.notify("Transcribing..." if attempt == 0 else f"Retrying transcription ({attempt + 1}/{max_retries})...")
                
                # Reset buffer position for retries
                wav_buffer.seek(0)
                
                transcript = client.audio.transcriptions.create(
                    model='gpt-4o-mini-transcribe',
                    file=wav_buffer,
                    response_format='text'
                )
                text = str(transcript).strip()
                
                if not text:
                    System.notify("Warning: Transcription returned empty text")
                    System.log("Empty transcription result")
                    return None
                
                # Optional Post-Processing
                if post_prompt and text:
                    System.notify("Refining text...")
                    # Use a separate timeout for post-processing (30s should be enough)
                    post_client = OpenAI(api_key=api_key, timeout=30.0)
                    completion = post_client.chat.completions.create(
                        model=post_model or 'gpt-4o-mini',
                        messages=[
                            {'role': 'system', 'content': post_prompt},
                            {'role': 'user', 'content': text}
                        ]
                    )
                    text = completion.choices[0].message.content.strip()
                    
                return text
                
            except APIConnectionError as e:
                System.notify("Connection Error: Unable to reach OpenAI API")
                System.log(f"Connection error (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    time.sleep(delay)
                    continue
                return None
                
            except APITimeoutError as e:
                System.notify(f"Timeout: Request took longer than {timeout:.0f}s")
                System.log(f"Timeout error (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    time.sleep(delay)
                    continue
                return None
                
            except RateLimitError as e:
                System.notify("Rate Limit: Too many requests. Please wait.")
                System.log(f"Rate limit error: {e}")
                # Don't retry rate limits immediately
                return None
                
            except APIError as e:
                System.notify(f"API Error: {str(e)}")
                System.log(f"API error (attempt {attempt + 1}/{max_retries}): {e}")
                # Don't retry server errors (500, etc.) as they likely won't succeed
                return None
                
            except Exception as e:
                System.notify(f"Unexpected Error: {str(e)}")
                System.log(f"Unexpected error (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    time.sleep(delay)
                    continue
                return None
        
        return None
