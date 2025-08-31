#!/usr/bin/env python3
"""
Main entry point for the Speech-to-Text application.
Initializes all services and starts the application.
"""

import sys
import os
import signal
import asyncio
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from src.utils.logger import setup_logging, get_logger
from src.utils.config_manager import setup_config
from src.core.event_bus import setup_event_bus
from src.core.speech_service import SpeechService
from src.integration.hotkey_manager import HotkeyManager
from src.ui.system_tray import SystemTrayIcon


class SpeechApp:
    """Main application class."""
    
    def __init__(self):
        self.logger = None
        self.config = None
        self.event_bus = None
        self.speech_service = None
        self.hotkey_manager = None
        self.system_tray = None
        self.qt_app = None
        
        # Signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        # Initialize application
        self._init_app()
    
    def _init_app(self):
        """Initialize the application."""
        try:
            # Initialize configuration
            self.config = setup_config()
            self.logger = setup_logging(self.config.get_section('logging'))
            
            self.logger.info("Starting Speech-to-Text application...")
            
            # Initialize event bus
            self.event_bus = setup_event_bus()
            
            # Initialize services
            self._init_services()
            
            # Initialize UI
            self._init_ui()
            
            # Set up event handlers
            self._setup_event_handlers()
            
            self.logger.info("Application initialized successfully")
            
        except Exception as e:
            print(f"Failed to initialize application: {e}")
            sys.exit(1)
    
    def _init_services(self):
        """Initialize all application services."""
        try:
            # Initialize speech service
            self.speech_service = SpeechService()
            self.logger.info("Speech service initialized")
            
            # Initialize hotkey manager
            self.hotkey_manager = HotkeyManager()
            self.logger.info("Hotkey manager initialized")
            
            # Set up hotkey callbacks
            self.hotkey_manager.set_activate_callback(self._on_speech_activate)
            self.hotkey_manager.set_deactivate_callback(self._on_speech_deactivate)
            self.hotkey_manager.set_pause_callback(self._on_speech_pause)
            
        except Exception as e:
            self.logger.error(f"Failed to initialize services: {e}")
            raise
    
    def _init_ui(self):
        """Initialize the user interface."""
        try:
            # Create Qt application
            self.qt_app = QApplication(sys.argv)
            self.qt_app.setApplicationName("Speech-to-Text")
            self.qt_app.setApplicationVersion("1.0.0")
            
            # Create system tray
            self.system_tray = SystemTrayIcon()
            self.system_tray.show()
            
            self.logger.info("User interface initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize UI: {e}")
            raise
    
    def _setup_event_handlers(self):
        """Set up application event handlers."""
        try:
            # Subscribe to application events
            self.event_bus.subscribe(EventTypes.APP_STOPPING, self._on_app_stopping)
            
            # Subscribe to speech events
            self.event_bus.subscribe(EventTypes.SPEECH_STARTED, self._on_speech_started)
            self.event_bus.subscribe(EventTypes.SPEECH_STOPPED, self._on_speech_stopped)
            self.event_bus.subscribe(EventTypes.SPEECH_ERROR, self._on_speech_error)
            
            # Subscribe to text insertion events
            self.event_bus.subscribe(EventTypes.TEXT_INSERTED, self._on_text_inserted)
            
            self.logger.info("Event handlers set up successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to set up event handlers: {e}")
            raise
    
    def _on_speech_activate(self):
        """Handle speech activation."""
        try:
            if self.speech_service:
                self.speech_service.start_speech_recognition()
                self.logger.info("Speech recognition activated via hotkey")
        except Exception as e:
            self.logger.error(f"Error activating speech recognition: {e}")
    
    def _on_speech_deactivate(self):
        """Handle speech deactivation."""
        try:
            if self.speech_service:
                self.speech_service.stop_speech_recognition()
                self.logger.info("Speech recognition deactivated via hotkey")
        except Exception as e:
            self.logger.error(f"Error deactivating speech recognition: {e}")
    
    def _on_speech_pause(self, is_paused: bool):
        """Handle speech pause/resume."""
        try:
            action = "paused" if is_paused else "resumed"
            self.logger.info(f"Speech recognition {action}")
        except Exception as e:
            self.logger.error(f"Error handling speech pause: {e}")
    
    def _on_speech_started(self, event):
        """Handle speech started event."""
        self.logger.info("Speech recognition started")
    
    def _on_speech_stopped(self, event):
        """Handle speech stopped event."""
        self.logger.info("Speech recognition stopped")
    
    def _on_speech_error(self, event):
        """Handle speech error event."""
        error_msg = event.data if event.data else 'Unknown error'
        self.logger.error(f"Speech recognition error: {error_msg}")
    
    def _on_text_inserted(self, event):
        """Handle text inserted event."""
        try:
            data = event.data
            if data and 'text' in data:
                text = data['text']
                method = data.get('method', 'unknown')
                self.logger.info(f"Text inserted via {method}: {text[:50]}...")
        except Exception as e:
            self.logger.error(f"Error handling text inserted event: {e}")
    
    def _on_app_stopping(self, event):
        """Handle application stopping event."""
        self.logger.info("Application stopping...")
        self.cleanup()
    
    def _signal_handler(self, signum, frame):
        """Handle system signals."""
        signal_name = signal.Signals(signum).name
        self.logger.info(f"Received signal: {signal_name}")
        self.cleanup()
        sys.exit(0)
    
    def run(self):
        """Run the application."""
        try:
            self.logger.info("Starting application main loop...")
            
            # Start Qt event loop
            exit_code = self.qt_app.exec()
            
            self.logger.info(f"Application exited with code: {exit_code}")
            return exit_code
            
        except KeyboardInterrupt:
            self.logger.info("Application interrupted by user")
            return 0
        except Exception as e:
            self.logger.error(f"Application error: {e}")
            return 1
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up application resources."""
        try:
            self.logger.info("Cleaning up application...")
            
            # Clean up services
            if self.speech_service:
                self.speech_service.cleanup()
            
            if self.hotkey_manager:
                self.hotkey_manager.cleanup()
            
            if self.system_tray:
                self.system_tray.cleanup()
            
            # Clean up Qt application
            if self.qt_app:
                self.qt_app.quit()
            
            self.logger.info("Application cleanup completed")
            
        except Exception as e:
            print(f"Error during cleanup: {e}")


def main():
    """Main entry point."""
    try:
        # Create and run application
        app = SpeechApp()
        exit_code = app.run()
        sys.exit(exit_code)
        
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
