"""
Main speech service that coordinates audio capture, speech recognition, and text insertion.
Acts as the central orchestrator for the speech-to-text functionality.
"""

import asyncio
import threading
from typing import Optional, Dict, Any, List
from queue import Queue

from ..utils.logger import get_logger
from ..utils.config_manager import get_config
from ..core.event_bus import get_event_bus, EventTypes
from ..core.audio_service import AudioService
from ..ai.whisper_engine import WhisperEngine
from ..integration.system_integration import SystemIntegration


class SpeechService:
    """Main service that coordinates speech recognition and text insertion."""
    
    def __init__(self):
        self.config = get_config()
        self.logger = get_logger("speech_service")
        self.event_bus = get_event_bus()
        
        # Configuration
        self.speech_config = self.config.get_section('speech')
        self.engine_name = self.speech_config.get('engine', 'whisper')
        self.language = self.speech_config.get('language', 'en-US')
        self.timeout = self.speech_config.get('timeout', 5.0)
        
        # Services
        self.audio_service: Optional[AudioService] = None
        self.speech_engine: Optional[WhisperEngine] = None
        self.system_integration: Optional[SystemIntegration] = None
        
        # State
        self.is_active = False
        self.is_processing = False
        self.current_text = ""
        self.audio_buffer = []
        
        # Threading
        self.processing_thread = None
        self.stop_event = threading.Event()
        
        # Audio processing queue
        self.audio_queue = Queue(maxsize=100)
        
        # Initialize services
        self._init_services()
        
        # Set up event handlers
        self._setup_event_handlers()
        
        self.logger.info("Speech service initialized")
    
    def _init_services(self):
        """Initialize all required services."""
        try:
            # Initialize audio service
            self.audio_service = AudioService()
            self.logger.info("Audio service initialized")
            
            # Initialize speech recognition engine
            if self.engine_name == 'whisper':
                self.speech_engine = WhisperEngine()
                self.logger.info("Whisper engine initialized")
            else:
                self.logger.warning(f"Speech engine '{self.engine_name}' not yet implemented, using Whisper")
                self.speech_engine = WhisperEngine()
            
            # Initialize system integration
            self.system_integration = SystemIntegration()
            self.logger.info("System integration initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize services: {e}")
            raise
    
    def _setup_event_handlers(self):
        """Set up event handlers for the speech service."""
        # Subscribe to hotkey events
        self.event_bus.subscribe(EventTypes.HOTKEY_PRESSED, self._on_hotkey_pressed)
        self.event_bus.subscribe(EventTypes.HOTKEY_RELEASED, self._on_hotkey_released)
        
        # Subscribe to audio events
        self.event_bus.subscribe(EventTypes.AUDIO_DATA, self._on_audio_data)
        
        # Subscribe to speech events
        self.event_bus.subscribe(EventTypes.SPEECH_RESULT, self._on_speech_result)
        self.event_bus.subscribe(EventTypes.SPEECH_ERROR, self._on_speech_error)
    
    def _on_hotkey_pressed(self, event):
        """Handle hotkey press events."""
        if event.data == 'activate':
            self.start_speech_recognition()
        elif event.data == 'deactivate':
            self.stop_speech_recognition()
    
    def _on_hotkey_released(self, event):
        """Handle hotkey release events."""
        if event.data == 'deactivate':
            self.stop_speech_recognition()
    
    def _on_audio_data(self, event):
        """Handle incoming audio data."""
        if not self.is_active or self.is_processing:
            return
        
        try:
            audio_data = event.data
            if audio_data:
                # Add to processing queue
                if not self.audio_queue.full():
                    self.audio_queue.put(audio_data)
                else:
                    # Queue is full, remove oldest data
                    try:
                        self.audio_queue.get_nowait()
                        self.audio_queue.put(audio_data)
                    except:
                        pass
                
                # Start processing if not already running
                if not self.is_processing:
                    self._start_processing_thread()
        
        except Exception as e:
            self.logger.error(f"Error handling audio data: {e}")
    
    def _on_speech_result(self, event):
        """Handle speech recognition results."""
        try:
            result_data = event.data
            if result_data and 'text' in result_data:
                text = result_data['text'].strip()
                if text:
                    self.current_text = text
                    self.logger.info(f"Speech recognized: {text}")
                    
                    # Insert text into focused application
                    if self.system_integration:
                        success = self.system_integration.insert_text(text)
                        if success:
                            self.logger.info("Text inserted successfully")
                        else:
                            self.logger.error("Failed to insert text")
        
        except Exception as e:
            self.logger.error(f"Error handling speech result: {e}")
    
    def _on_speech_error(self, event):
        """Handle speech recognition errors."""
        error_msg = event.data if event.data else 'Unknown error'
        self.logger.error(f"Speech recognition error: {error_msg}")
        
        # Publish error event
        self.event_bus.publish_sync(
            EventTypes.SPEECH_ERROR,
            error_msg,
            'speech_service'
        )
    
    def start_speech_recognition(self):
        """Start speech recognition."""
        if self.is_active:
            self.logger.warning("Speech recognition already active")
            return
        
        try:
            self.is_active = True
            self.stop_event.clear()
            
            # Start audio recording
            if self.audio_service:
                self.audio_service.start_recording()
            
            # Start processing thread
            self._start_processing_thread()
            
            self.logger.info("Speech recognition started")
            
            # Publish event
            self.event_bus.publish_sync(
                EventTypes.SPEECH_STARTED,
                source='speech_service'
            )
            
        except Exception as e:
            self.is_active = False
            self.logger.error(f"Failed to start speech recognition: {e}")
            raise
    
    def stop_speech_recognition(self):
        """Stop speech recognition."""
        if not self.is_active:
            return
        
        try:
            self.is_active = False
            self.stop_event.set()
            
            # Stop audio recording
            if self.audio_service:
                self.audio_service.stop_recording()
            
            # Stop processing thread
            if self.processing_thread and self.processing_thread.is_alive():
                self.processing_thread.join(timeout=2.0)
            
            # Clear buffers
            self.audio_buffer.clear()
            while not self.audio_queue.empty():
                try:
                    self.audio_queue.get_nowait()
                except:
                    break
            
            self.logger.info("Speech recognition stopped")
            
            # Publish event
            self.event_bus.publish_sync(
                EventTypes.SPEECH_STOPPED,
                source='speech_service'
            )
            
        except Exception as e:
            self.logger.error(f"Error stopping speech recognition: {e}")
    
    def _start_processing_thread(self):
        """Start the audio processing thread."""
        if self.processing_thread and self.processing_thread.is_alive():
            return
        
        self.processing_thread = threading.Thread(
            target=self._audio_processing_loop,
            daemon=True
        )
        self.processing_thread.start()
    
    def _audio_processing_loop(self):
        """Main audio processing loop."""
        self.is_processing = True
        
        try:
            while not self.stop_event.is_set() and self.is_active:
                try:
                    # Get audio data from queue
                    audio_data = self.audio_queue.get(timeout=0.1)
                    
                    if audio_data:
                        # Process with speech engine
                        if self.speech_engine and hasattr(self.speech_engine, 'add_audio_data'):
                            self.speech_engine.add_audio_data(audio_data)
                        
                        # Add to buffer for potential file processing
                        self.audio_buffer.append(audio_data)
                        
                        # Limit buffer size
                        if len(self.audio_buffer) > 50:  # Keep last 50 chunks
                            self.audio_buffer.pop(0)
                
                except Exception as e:
                    if not self.stop_event.is_set():
                        self.logger.error(f"Error in audio processing loop: {e}")
                    break
        
        finally:
            self.is_processing = False
    
    def process_audio_file(self, audio_file_path: str) -> Optional[Dict[str, Any]]:
        """Process an audio file for speech recognition."""
        if not self.speech_engine:
            self.logger.error("Speech engine not available")
            return None
        
        try:
            if hasattr(self.speech_engine, 'transcribe_audio_file'):
                return self.speech_engine.transcribe_audio_file(audio_file_path)
            else:
                self.logger.error("Speech engine does not support file transcription")
                return None
        
        except Exception as e:
            self.logger.error(f"Error processing audio file: {e}")
            return None
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of the speech service."""
        return {
            'is_active': self.is_active,
            'is_processing': self.is_processing,
            'engine': self.engine_name,
            'language': self.language,
            'current_text': self.current_text,
            'audio_buffer_size': len(self.audio_buffer),
            'queue_size': self.audio_queue.qsize(),
            'services': {
                'audio': self.audio_service is not None,
                'speech': self.speech_engine is not None,
                'system': self.system_integration is not None
            }
        }
    
    def update_config(self, new_config: Dict[str, Any]):
        """Update configuration settings."""
        try:
            # Update speech configuration
            if 'engine' in new_config:
                self.engine_name = new_config['engine']
                self.logger.info(f"Speech engine changed to: {self.engine_name}")
            
            if 'language' in new_config:
                self.language = new_config['language']
                self.logger.info(f"Language changed to: {self.language}")
            
            if 'timeout' in new_config:
                self.timeout = new_config['timeout']
                self.logger.info(f"Timeout changed to: {self.timeout}")
            
            # Update system integration configuration
            if self.system_integration and 'system' in new_config:
                self.system_integration.update_config(new_config['system'])
            
        except Exception as e:
            self.logger.error(f"Error updating configuration: {e}")
    
    def test_speech_recognition(self, test_audio_file: str = None) -> bool:
        """Test speech recognition functionality."""
        try:
            if test_audio_file:
                # Test with specific audio file
                result = self.process_audio_file(test_audio_file)
                if result and result.get('text'):
                    self.logger.info(f"Test successful: {result['text']}")
                    return True
                else:
                    self.logger.error("Test failed: No text recognized")
                    return False
            else:
                # Test with current audio buffer
                if self.audio_buffer:
                    # Combine audio chunks and save to temporary file
                    import tempfile
                    import wave
                    
                    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                        temp_path = temp_file.name
                    
                    # Save audio buffer to WAV file
                    with wave.open(temp_path, 'wb') as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(16000)
                        wf.writeframes(b''.join(self.audio_buffer))
                    
                    # Process the file
                    result = self.process_audio_file(temp_path)
                    
                    # Clean up
                    import os
                    os.unlink(temp_path)
                    
                    if result and result.get('text'):
                        self.logger.info(f"Test successful: {result['text']}")
                        return True
                    else:
                        self.logger.error("Test failed: No text recognized")
                        return False
                else:
                    self.logger.warning("No audio data available for testing")
                    return False
        
        except Exception as e:
            self.logger.error(f"Error during speech recognition test: {e}")
            return False
    
    def cleanup(self):
        """Clean up speech service resources."""
        try:
            # Stop speech recognition
            self.stop_speech_recognition()
            
            # Clean up services
            if self.audio_service:
                self.audio_service.cleanup()
            
            if self.speech_engine:
                self.audio_service.cleanup()
            
            if self.system_integration:
                self.system_integration.cleanup()
            
            self.logger.info("Speech service cleaned up")
            
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")
    
    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup()
