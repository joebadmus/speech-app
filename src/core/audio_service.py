"""
Audio service for capturing and processing audio input in real-time.
Handles microphone input, audio buffering, and format conversion.
"""

import asyncio
import pyaudio
import numpy as np
import wave
from typing import Optional, Callable, Dict, Any
from threading import Thread, Event as ThreadEvent
import queue

from ..utils.logger import get_logger
from ..utils.config_manager import get_config
from .event_bus import get_event_bus, EventTypes


class AudioService:
    """Manages audio input and output operations."""
    
    def __init__(self):
        self.config = get_config()
        self.logger = get_logger("audio_service")
        self.event_bus = get_event_bus()
        
        # Audio configuration
        self.audio_config = self.config.get_section('audio')
        self.sample_rate = self.audio_config.get('sample_rate', 16000)
        self.chunk_size = self.audio_config.get('chunk_size', 1024)
        self.channels = self.audio_config.get('channels', 1)
        self.format = self.audio_config.get('format', 'int16')
        
        # PyAudio instance
        self.pyaudio = None
        self.stream = None
        
        # Audio processing state
        self.is_recording = False
        self.is_playing = False
        self.audio_buffer = queue.Queue(maxsize=100)
        self.stop_event = ThreadEvent()
        
        # Audio processing thread
        self.audio_thread = None
        
        # Callbacks
        self.audio_callback: Optional[Callable] = None
        
        # Initialize PyAudio
        self._init_pyaudio()
    
    def _init_pyaudio(self):
        """Initialize PyAudio instance."""
        try:
            self.pyaudio = pyaudio.PyAudio()
            self.logger.info("PyAudio initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize PyAudio: {e}")
            raise
    
    def get_audio_devices(self) -> Dict[str, Dict[str, Any]]:
        """Get available audio input and output devices."""
        devices = {
            'input': {},
            'output': {}
        }
        
        try:
            for i in range(self.pyaudio.get_device_count()):
                device_info = self.pyaudio.get_device_info_by_index(i)
                
                if device_info['maxInputChannels'] > 0:
                    devices['input'][i] = {
                        'name': device_info['name'],
                        'channels': device_info['maxInputChannels'],
                        'sample_rate': device_info['defaultSampleRate']
                    }
                
                if device_info['maxOutputChannels'] > 0:
                    devices['output'][i] = {
                        'name': device_info['name'],
                        'channels': device_info['maxOutputChannels'],
                        'sample_rate': device_info['defaultSampleRate']
                    }
            
            self.logger.info(f"Found {len(devices['input'])} input and {len(devices['output'])} output devices")
            
        except Exception as e:
            self.logger.error(f"Error getting audio devices: {e}")
        
        return devices
    
    def start_recording(self, callback: Optional[Callable] = None):
        """Start recording audio from microphone."""
        if self.is_recording:
            self.logger.warning("Audio recording already in progress")
            return
        
        if callback:
            self.audio_callback = callback
        
        try:
            # Get format constant
            format_constant = self._get_format_constant()
            
            # Open audio stream
            self.stream = self.pyaudio.open(
                format=format_constant,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size,
                stream_callback=self._audio_callback
            )
            
            self.is_recording = True
            self.stop_event.clear()
            
            # Start audio processing thread
            self.audio_thread = Thread(target=self._audio_processing_loop, daemon=True)
            self.audio_thread.start()
            
            self.logger.info("Audio recording started")
            self.event_bus.publish_sync(EventTypes.AUDIO_STARTED, source="audio_service")
            
        except Exception as e:
            self.logger.error(f"Failed to start audio recording: {e}")
            self.event_bus.publish_sync(EventTypes.AUDIO_ERROR, str(e), "audio_service")
            raise
    
    def stop_recording(self):
        """Stop audio recording."""
        if not self.is_recording:
            return
        
        self.is_recording = False
        self.stop_event.set()
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
        
        if self.audio_thread and self.audio_thread.is_alive():
            self.audio_thread.join(timeout=1.0)
        
        self.logger.info("Audio recording stopped")
        self.event_bus.publish_sync(EventTypes.AUDIO_STOPPED, source="audio_service")
    
    def _audio_callback(self, in_data, frame_count, time_info, status):
        """Callback for audio stream data."""
        if status:
            self.logger.warning(f"Audio stream status: {status}")
        
        if self.is_recording:
            # Put audio data in buffer
            try:
                self.audio_buffer.put_nowait(in_data)
            except queue.Full:
                # Buffer is full, remove oldest data
                try:
                    self.audio_buffer.get_nowait()
                    self.audio_buffer.put_nowait(in_data)
                except queue.Empty:
                    pass
        
        return (in_data, pyaudio.paContinue)
    
    def _audio_processing_loop(self):
        """Main audio processing loop."""
        while not self.stop_event.is_set():
            try:
                # Get audio data from buffer
                audio_data = self.audio_buffer.get(timeout=0.1)
                
                # Process audio data
                if self.audio_callback:
                    try:
                        self.audio_callback(audio_data)
                    except Exception as e:
                        self.logger.error(f"Error in audio callback: {e}")
                
                # Publish audio data event
                self.event_bus.publish_sync(EventTypes.AUDIO_DATA, audio_data, "audio_service")
                
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Error in audio processing loop: {e}")
                break
    
    def _get_format_constant(self):
        """Get PyAudio format constant from string."""
        format_map = {
            'int16': pyaudio.paInt16,
            'int24': pyaudio.paInt24,
            'int32': pyaudio.paInt32,
            'float32': pyaudio.paFloat32
        }
        return format_map.get(self.format, pyaudio.paInt16)
    
    def get_audio_data(self) -> Optional[bytes]:
        """Get the latest audio data from the buffer."""
        try:
            return self.audio_buffer.get_nowait()
        except queue.Empty:
            return None
    
    def clear_buffer(self):
        """Clear the audio buffer."""
        while not self.audio_buffer.empty():
            try:
                self.audio_buffer.get_nowait()
            except queue.Empty:
                break
    
    def save_audio_to_file(self, filename: str, duration: float = 5.0):
        """Save audio to a WAV file for the specified duration."""
        if not self.is_recording:
            self.logger.warning("Cannot save audio: not currently recording")
            return
        
        try:
            frames = []
            start_time = asyncio.get_event_loop().time()
            
            while asyncio.get_event_loop().time() - start_time < duration:
                try:
                    audio_data = self.audio_buffer.get(timeout=0.1)
                    frames.append(audio_data)
                except queue.Empty:
                    break
            
            if frames:
                with wave.open(filename, 'wb') as wf:
                    wf.setnchannels(self.channels)
                    wf.setsampwidth(self.pyaudio.get_sample_size(self._get_format_constant()))
                    wf.setframerate(self.sample_rate)
                    wf.writeframes(b''.join(frames))
                
                self.logger.info(f"Audio saved to {filename}")
            
        except Exception as e:
            self.logger.error(f"Failed to save audio: {e}")
    
    def play_audio_file(self, filename: str):
        """Play an audio file."""
        if self.is_playing:
            self.logger.warning("Audio playback already in progress")
            return
        
        try:
            self.is_playing = True
            
            with wave.open(filename, 'rb') as wf:
                # Open output stream
                output_stream = self.pyaudio.open(
                    format=self.pyaudio.get_format_from_width(wf.getsampwidth()),
                    channels=wf.getnchannels(),
                    rate=wf.getframerate(),
                    output=True
                )
                
                # Read and play audio data
                data = wf.readframes(self.chunk_size)
                while data and self.is_playing:
                    output_stream.write(data)
                    data = wf.readframes(self.chunk_size)
                
                output_stream.stop_stream()
                output_stream.close()
            
            self.is_playing = False
            self.logger.info(f"Finished playing {filename}")
            
        except Exception as e:
            self.is_playing = False
            self.logger.error(f"Failed to play audio file: {e}")
    
    def stop_playback(self):
        """Stop audio playback."""
        self.is_playing = False
    
    def get_audio_levels(self, audio_data: bytes) -> Dict[str, float]:
        """Calculate audio levels from raw audio data."""
        try:
            # Convert bytes to numpy array
            if self.format == 'int16':
                audio_array = np.frombuffer(audio_data, dtype=np.int16)
            elif self.format == 'float32':
                audio_array = np.frombuffer(audio_data, dtype=np.float32)
            else:
                audio_array = np.frombuffer(audio_data, dtype=np.int16)
            
            # Calculate RMS (Root Mean Square) for volume level
            rms = np.sqrt(np.mean(audio_array.astype(np.float32) ** 2))
            
            # Normalize to 0-1 range
            if self.format == 'int16':
                normalized_rms = rms / 32768.0
            else:
                normalized_rms = min(rms, 1.0)
            
            return {
                'rms': float(rms),
                'normalized': float(normalized_rms),
                'db': float(20 * np.log10(max(normalized_rms, 1e-10)))
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating audio levels: {e}")
            return {'rms': 0.0, 'normalized': 0.0, 'db': -60.0}
    
    def cleanup(self):
        """Clean up audio resources."""
        self.stop_recording()
        self.stop_playback()
        
        if self.pyaudio:
            self.pyaudio.terminate()
            self.pyaudio = None
        
        self.logger.info("Audio service cleaned up")
    
    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup()
