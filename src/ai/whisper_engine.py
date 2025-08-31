"""
OpenAI Whisper speech recognition engine.
Provides local speech-to-text functionality using the Whisper model.
"""

import asyncio
import tempfile
import wave
import numpy as np
from typing import Optional, Dict, Any, List
from pathlib import Path

from ..utils.logger import get_logger
from ..utils.config_manager import get_config
from ..core.event_bus import get_event_bus, EventTypes


class WhisperEngine:
    """OpenAI Whisper speech recognition engine."""
    
    def __init__(self):
        self.config = get_config()
        self.logger = get_logger("whisper_engine")
        self.event_bus = get_event_bus()
        
        # Whisper configuration
        self.whisper_config = self.config.get_section('speech').get('whisper', {})
        self.model_name = self.whisper_config.get('model', 'base')
        self.device = self.whisper_config.get('device', 'cpu')
        
        # Whisper model instance
        self.model = None
        self.is_initialized = False
        
        # Audio processing
        self.audio_buffer = []
        self.sample_rate = self.config.get('audio.sample_rate', 16000)
        self.chunk_size = self.config.get('audio.chunk_size', 1024)
        
        # Initialize Whisper
        self._init_whisper()
    
    def _init_whisper(self):
        """Initialize the Whisper model."""
        try:
            import whisper
            
            self.logger.info(f"Loading Whisper model: {self.model_name}")
            self.model = whisper.load_model(self.model_name, device=self.device)
            self.is_initialized = True
            
            self.logger.info(f"Whisper model '{self.model_name}' loaded successfully on {self.device}")
            
        except ImportError:
            self.logger.error("Whisper not installed. Install with: pip install openai-whisper")
            self.is_initialized = False
        except Exception as e:
            self.logger.error(f"Failed to initialize Whisper: {e}")
            self.is_initialized = False
    
    def add_audio_data(self, audio_data: bytes):
        """Add audio data to the buffer for processing."""
        if not self.is_initialized:
            return
        
        # Convert audio data to numpy array
        audio_array = np.frombuffer(audio_data, dtype=np.int16)
        self.audio_buffer.extend(audio_array)
        
        # Check if we have enough audio data for processing
        if len(self.audio_buffer) >= self.sample_rate * 2:  # 2 seconds of audio
            self._process_audio_buffer()
    
    def _process_audio_buffer(self):
        """Process the accumulated audio buffer."""
        if not self.audio_buffer or not self.is_initialized:
            return
        
        try:
            # Convert buffer to numpy array
            audio_array = np.array(self.audio_buffer, dtype=np.int16)
            
            # Normalize audio to float32 (-1 to 1)
            audio_float = audio_array.astype(np.float32) / 32768.0
            
            # Save to temporary WAV file
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_path = temp_file.name
            
            # Write WAV file
            with wave.open(temp_path, 'wb') as wf:
                wf.setnchannels(1)  # Mono
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(self.sample_rate)
                wf.writeframes(audio_array.tobytes())
            
            # Transcribe with Whisper
            result = self.model.transcribe(temp_path)
            transcribed_text = result['text'].strip()
            
            if transcribed_text:
                self.logger.info(f"Transcribed: {transcribed_text}")
                self.event_bus.publish_sync(
                    EventTypes.SPEECH_RESULT,
                    {
                        'text': transcribed_text,
                        'confidence': result.get('confidence', 0.0),
                        'language': result.get('language', 'en'),
                        'engine': 'whisper'
                    },
                    'whisper_engine'
                )
            else:
                self.logger.debug("No speech detected in audio")
            
            # Clean up temporary file
            Path(temp_path).unlink(missing_ok=True)
            
            # Clear buffer
            self.audio_buffer.clear()
            
        except Exception as e:
            self.logger.error(f"Error processing audio with Whisper: {e}")
            self.event_bus.publish_sync(
                EventTypes.SPEECH_ERROR,
                str(e),
                'whisper_engine'
            )
    
    async def transcribe_audio_file(self, audio_file_path: str) -> Optional[Dict[str, Any]]:
        """Transcribe an audio file asynchronously."""
        if not self.is_initialized:
            self.logger.error("Whisper not initialized")
            return None
        
        try:
            self.logger.info(f"Transcribing audio file: {audio_file_path}")
            
            # Transcribe with Whisper
            result = self.model.transcribe(audio_file_path)
            
            transcription = {
                'text': result['text'].strip(),
                'confidence': result.get('confidence', 0.0),
                'language': result.get('language', 'en'),
                'segments': result.get('segments', []),
                'engine': 'whisper'
            }
            
            self.logger.info(f"Transcription completed: {transcription['text'][:100]}...")
            
            # Publish result event
            self.event_bus.publish_sync(
                EventTypes.SPEECH_RESULT,
                transcription,
                'whisper_engine'
            )
            
            return transcription
            
        except Exception as e:
            self.logger.error(f"Error transcribing audio file: {e}")
            self.event_bus.publish_sync(
                EventTypes.SPEECH_ERROR,
                str(e),
                'whisper_engine'
            )
            return None
    
    def transcribe_audio_data(self, audio_data: bytes) -> Optional[Dict[str, Any]]:
        """Transcribe raw audio data."""
        if not self.is_initialized:
            self.logger.error("Whisper not initialized")
            return None
        
        try:
            # Convert audio data to numpy array
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            
            # Normalize audio to float32 (-1 to 1)
            audio_float = audio_array.astype(np.float32) / 32768.0
            
            # Save to temporary WAV file
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_path = temp_file.name
            
            # Write WAV file
            with wave.open(temp_path, 'wb') as wf:
                wf.setnchannels(1)  # Mono
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(self.sample_rate)
                wf.writeframes(audio_data)
            
            # Transcribe with Whisper
            result = self.model.transcribe(temp_path)
            
            transcription = {
                'text': result['text'].strip(),
                'confidence': result.get('confidence', 0.0),
                'language': result.get('language', 'en'),
                'segments': result.get('segments', []),
                'engine': 'whisper'
            }
            
            # Clean up temporary file
            Path(temp_path).unlink(missing_ok=True)
            
            if transcription['text']:
                self.logger.info(f"Transcribed: {transcription['text']}")
                self.event_bus.publish_sync(
                    EventTypes.SPEECH_RESULT,
                    transcription,
                    'whisper_engine'
                )
            
            return transcription
            
        except Exception as e:
            self.logger.error(f"Error transcribing audio data: {e}")
            self.event_bus.publish_sync(
                EventTypes.SPEECH_ERROR,
                str(e),
                'whisper_engine'
            )
            return None
    
    def get_supported_languages(self) -> List[str]:
        """Get list of supported languages."""
        if not self.is_initialized:
            return []
        
        try:
            # Whisper supports many languages, return common ones
            return [
                'en', 'es', 'fr', 'de', 'it', 'pt', 'ru', 'ja', 'ko', 'zh',
                'ar', 'hi', 'th', 'vi', 'nl', 'sv', 'da', 'no', 'fi', 'pl',
                'tr', 'he', 'id', 'ms', 'fa', 'ur', 'bn', 'te', 'ta', 'ml'
            ]
        except Exception as e:
            self.logger.error(f"Error getting supported languages: {e}")
            return ['en']
    
    def set_language(self, language: str):
        """Set the language for transcription."""
        if not self.is_initialized:
            return
        
        supported_languages = self.get_supported_languages()
        if language in supported_languages:
            self.language = language
            self.logger.info(f"Language set to: {language}")
        else:
            self.logger.warning(f"Unsupported language: {language}. Using default: en")
            self.language = 'en'
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded Whisper model."""
        if not self.is_initialized:
            return {}
        
        return {
            'name': self.model_name,
            'device': self.device,
            'parameters': getattr(self.model, 'model', {}),
            'supported_languages': self.get_supported_languages()
        }
    
    def is_ready(self) -> bool:
        """Check if the Whisper engine is ready for use."""
        return self.is_initialized and self.model is not None
    
    def cleanup(self):
        """Clean up Whisper resources."""
        if self.model:
            # Whisper models are loaded in memory, just clear references
            self.model = None
        
        self.is_initialized = False
        self.audio_buffer.clear()
        
        self.logger.info("Whisper engine cleaned up")
    
    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup()
