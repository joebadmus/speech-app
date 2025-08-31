"""
System tray interface for the Speech-to-Text application.
Provides a modern PyQt6-based system tray with configuration and status display.
"""

import sys
import asyncio
from typing import Optional, Dict, Any
from PyQt6.QtWidgets import (
    QApplication, QSystemTrayIcon, QMenu, QAction, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton, QCheckBox, QComboBox, QSpinBox,
    QDoubleSpinBox, QGroupBox, QDialog, QTabWidget, QTextEdit, QSlider,
    QProgressBar, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QSettings
from PyQt6.QtGui import QIcon, QPixmap, QFont, QPalette, QColor

from ..utils.logger import get_logger
from ..utils.config_manager import get_config
from ..core.event_bus import get_event_bus, EventTypes


class SettingsDialog(QDialog):
    """Settings dialog for the application."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = get_config()
        self.logger = get_logger("settings_dialog")
        
        self.setWindowTitle("Speech-to-Text Settings")
        self.setModal(True)
        self.resize(600, 500)
        
        self._init_ui()
        self._load_settings()
    
    def _init_ui(self):
        """Initialize the user interface."""
        layout = QVBoxLayout()
        
        # Create tab widget
        tabs = QTabWidget()
        
        # Audio tab
        audio_tab = self._create_audio_tab()
        tabs.addTab(audio_tab, "Audio")
        
        # Speech tab
        speech_tab = self._create_speech_tab()
        tabs.addTab(speech_tab, "Speech Recognition")
        
        # TTS tab
        tts_tab = self._create_tts_tab()
        tabs.addTab(tts_tab, "Text-to-Speech")
        
        # Hotkeys tab
        hotkeys_tab = self._create_hotkeys_tab()
        tabs.addTab(hotkeys_tab, "Hotkeys")
        
        # System tab
        system_tab = self._create_system_tab()
        tabs.addTab(system_tab, "System")
        
        # Advanced tab
        advanced_tab = self._create_advanced_tab()
        tabs.addTab(advanced_tab, "Advanced")
        
        tabs.addTab(tabs)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self._save_settings)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        
        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.clicked.connect(self._reset_to_defaults)
        
        button_layout.addWidget(reset_btn)
        button_layout.addStretch()
        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(save_btn)
        
        layout.addWidget(tabs)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def _create_audio_tab(self) -> QWidget:
        """Create the audio settings tab."""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Sample rate
        sample_rate_layout = QHBoxLayout()
        sample_rate_layout.addWidget(QLabel("Sample Rate:"))
        self.sample_rate_combo = QComboBox()
        self.sample_rate_combo.addItems(['8000', '16000', '22050', '44100', '48000'])
        sample_rate_layout.addWidget(self.sample_rate_combo)
        sample_rate_layout.addStretch()
        
        # Chunk size
        chunk_size_layout = QHBoxLayout()
        chunk_size_layout.addWidget(QLabel("Chunk Size:"))
        self.chunk_size_spin = QSpinBox()
        self.chunk_size_spin.setRange(256, 4096)
        self.chunk_size_spin.setSingleStep(256)
        chunk_size_layout.addWidget(self.chunk_size_spin)
        chunk_size_layout.addStretch()
        
        # Audio format
        format_layout = QHBoxLayout()
        format_layout.addWidget(QLabel("Audio Format:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(['int16', 'int24', 'int32', 'float32'])
        format_layout.addWidget(self.format_combo)
        format_layout.addStretch()
        
        layout.addLayout(sample_rate_layout)
        layout.addLayout(chunk_size_layout)
        layout.addLayout(format_layout)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
    
    def _create_speech_tab(self) -> QWidget:
        """Create the speech recognition settings tab."""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Speech engine
        engine_layout = QHBoxLayout()
        engine_layout.addWidget(QLabel("Speech Engine:"))
        self.engine_combo = QComboBox()
        self.engine_combo.addItems(['whisper', 'azure', 'google'])
        engine_layout.addWidget(self.engine_combo)
        engine_layout.addStretch()
        
        # Language
        language_layout = QHBoxLayout()
        language_layout.addWidget(QLabel("Language:"))
        self.language_combo = QComboBox()
        self.language_combo.addItems(['en-US', 'en-GB', 'es-ES', 'fr-FR', 'de-DE'])
        language_layout.addWidget(self.language_combo)
        language_layout.addStretch()
        
        # Timeout
        timeout_layout = QHBoxLayout()
        timeout_layout.addWidget(QLabel("Timeout (seconds):"))
        self.timeout_spin = QDoubleSpinBox()
        self.timeout_spin.setRange(1.0, 30.0)
        self.timeout_spin.setSingleStep(0.5)
        timeout_layout.addWidget(self.timeout_spin)
        timeout_layout.addStretch()
        
        layout.addLayout(engine_layout)
        layout.addLayout(language_layout)
        layout.addLayout(timeout_layout)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
    
    def _create_tts_tab(self) -> QWidget:
        """Create the text-to-speech settings tab."""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # TTS engine
        tts_engine_layout = QHBoxLayout()
        tts_engine_layout.addWidget(QLabel("TTS Engine:"))
        self.tts_engine_combo = QComboBox()
        self.tts_engine_combo.addItems(['pyttsx3', 'elevenlabs', 'azure'])
        tts_engine_layout.addWidget(self.tts_engine_combo)
        tts_engine_layout.addStretch()
        
        # Voice rate
        rate_layout = QHBoxLayout()
        rate_layout.addWidget(QLabel("Voice Rate:"))
        self.rate_spin = QSpinBox()
        self.rate_spin.setRange(50, 300)
        self.rate_spin.setSingleStep(10)
        rate_layout.addWidget(self.rate_spin)
        rate_layout.addStretch()
        
        # Voice volume
        volume_layout = QHBoxLayout()
        volume_layout.addWidget(QLabel("Volume:"))
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        volume_layout.addWidget(self.volume_slider)
        volume_layout.addStretch()
        
        layout.addLayout(tts_engine_layout)
        layout.addLayout(rate_layout)
        layout.addLayout(volume_layout)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
    
    def _create_hotkeys_tab(self) -> QWidget:
        """Create the hotkeys settings tab."""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Activate hotkey
        activate_layout = QHBoxLayout()
        activate_layout.addWidget(QLabel("Activate:"))
        self.activate_combo = QComboBox()
        self.activate_combo.addItems(['ctrl', 'ctrl+shift', 'alt', 'alt+shift'])
        activate_layout.addWidget(self.activate_combo)
        activate_layout.addStretch()
        
        # Deactivate hotkey
        deactivate_layout = QHBoxLayout()
        deactivate_layout.addWidget(QLabel("Deactivate:"))
        self.deactivate_combo = QComboBox()
        self.deactivate_combo.addItems(['ctrl+shift+q', 'escape', 'ctrl+shift+esc'])
        deactivate_layout.addWidget(self.deactivate_combo)
        deactivate_layout.addStretch()
        
        layout.addLayout(activate_layout)
        layout.addLayout(deactivate_layout)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
    
    def _create_system_tab(self) -> QWidget:
        """Create the system settings tab."""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Text insertion method
        insertion_layout = QHBoxLayout()
        insertion_layout.addWidget(QLabel("Text Insertion:"))
        self.insertion_combo = QComboBox()
        self.insertion_combo.addItems(['clipboard', 'typing', 'both'])
        insertion_layout.addWidget(self.insertion_combo)
        insertion_layout.addStretch()
        
        # Confirm insertion
        self.confirm_checkbox = QCheckBox("Confirm text insertion")
        
        # Max text length
        max_length_layout = QHBoxLayout()
        max_length_layout.addWidget(QLabel("Max Text Length:"))
        self.max_length_spin = QSpinBox()
        self.max_length_spin.setRange(100, 10000)
        self.max_length_spin.setSingleStep(100)
        max_length_layout.addWidget(self.max_length_spin)
        max_length_layout.addStretch()
        
        layout.addLayout(insertion_layout)
        layout.addWidget(self.confirm_checkbox)
        layout.addLayout(max_length_layout)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
    
    def _create_advanced_tab(self) -> QWidget:
        """Create the advanced settings tab."""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Log level
        log_level_layout = QHBoxLayout()
        log_level_layout.addWidget(QLabel("Log Level:"))
        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(['DEBUG', 'INFO', 'WARNING', 'ERROR'])
        log_level_layout.addWidget(self.log_level_combo)
        log_level_layout.addStretch()
        
        # Log file
        log_file_layout = QHBoxLayout()
        log_file_layout.addWidget(QLabel("Log File:"))
        self.log_file_edit = QTextEdit()
        self.log_file_edit.setMaximumHeight(60)
        log_file_layout.addWidget(self.log_file_edit)
        
        browse_btn = QPushButton("Browse")
        browse_btn.clicked.connect(self._browse_log_file)
        log_file_layout.addWidget(browse_btn)
        
        layout.addLayout(log_level_layout)
        layout.addLayout(log_file_layout)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
    
    def _browse_log_file(self):
        """Browse for log file location."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Select Log File", "", "Log Files (*.log);;All Files (*)"
        )
        if file_path:
            self.log_file_edit.setPlainText(file_path)
    
    def _load_settings(self):
        """Load current settings into the UI."""
        try:
            # Audio settings
            sample_rate = str(self.config.get('audio.sample_rate', 16000))
            self.sample_rate_combo.setCurrentText(sample_rate)
            
            chunk_size = self.config.get('audio.chunk_size', 1024)
            self.chunk_size_spin.setValue(chunk_size)
            
            audio_format = self.config.get('audio.format', 'int16')
            self.format_combo.setCurrentText(audio_format)
            
            # Speech settings
            engine = self.config.get('speech.engine', 'whisper')
            self.engine_combo.setCurrentText(engine)
            
            language = self.config.get('speech.language', 'en-US')
            self.language_combo.setCurrentText(language)
            
            timeout = self.config.get('speech.timeout', 5.0)
            self.timeout_spin.setValue(timeout)
            
            # TTS settings
            tts_engine = self.config.get('tts.engine', 'pyttsx3')
            self.tts_engine_combo.setCurrentText(tts_engine)
            
            rate = self.config.get('tts.rate', 150)
            self.rate_spin.setValue(rate)
            
            volume = self.config.get('tts.volume', 0.9) * 100
            self.volume_slider.setValue(int(volume))
            
            # Hotkey settings
            activate = '+'.join(self.config.get('hotkeys.activate', ['ctrl']))
            self.activate_combo.setCurrentText(activate)
            
            deactivate = '+'.join(self.config.get('hotkeys.deactivate', ['ctrl', 'shift', 'q']))
            self.deactivate_combo.setCurrentText(deactivate)
            
            # System settings
            insertion_method = self.config.get('system.text_insertion_method', 'clipboard')
            self.insertion_combo.setCurrentText(insertion_method)
            
            confirm_insertion = self.config.get('system.confirm_insertion', True)
            self.confirm_checkbox.setChecked(confirm_insertion)
            
            max_length = self.config.get('system.max_text_length', 1000)
            self.max_length_spin.setValue(max_length)
            
            # Advanced settings
            log_level = self.config.get('logging.level', 'INFO')
            self.log_level_combo.setCurrentText(log_level)
            
            log_file = self.config.get('logging.file', 'speech_app.log')
            self.log_file_edit.setPlainText(log_file)
            
        except Exception as e:
            self.logger.error(f"Error loading settings: {e}")
    
    def _save_settings(self):
        """Save settings from the UI."""
        try:
            # Audio settings
            self.config.set('audio.sample_rate', int(self.sample_rate_combo.currentText()))
            self.config.set('audio.chunk_size', self.chunk_size_spin.value())
            self.config.set('audio.format', self.format_combo.currentText())
            
            # Speech settings
            self.config.set('speech.engine', self.engine_combo.currentText())
            self.config.set('speech.language', self.language_combo.currentText())
            self.config.set('speech.timeout', self.timeout_spin.value())
            
            # TTS settings
            self.config.set('tts.engine', self.tts_engine_combo.currentText())
            self.config.set('tts.rate', self.rate_spin.value())
            self.config.set('tts.volume', self.volume_slider.value() / 100.0)
            
            # Hotkey settings
            activate_keys = self.activate_combo.currentText().split('+')
            self.config.set('hotkeys.activate', activate_keys)
            
            deactivate_keys = self.deactivate_combo.currentText().split('+')
            self.config.set('hotkeys.deactivate', deactivate_keys)
            
            # System settings
            self.config.set('system.text_insertion_method', self.insertion_combo.currentText())
            self.config.set('system.confirm_insertion', self.confirm_checkbox.isChecked())
            self.config.set('system.max_text_length', self.max_length_spin.value())
            
            # Advanced settings
            self.config.set('logging.level', self.log_level_combo.currentText())
            self.config.set('logging.file', self.log_file_edit.toPlainText())
            
            # Save configuration
            self.config.save()
            
            self.logger.info("Settings saved successfully")
            QMessageBox.information(self, "Success", "Settings saved successfully!")
            
            self.accept()
            
        except Exception as e:
            self.logger.error(f"Error saving settings: {e}")
            QMessageBox.critical(self, "Error", f"Failed to save settings: {e}")
    
    def _reset_to_defaults(self):
        """Reset settings to default values."""
        reply = QMessageBox.question(
            self, "Reset to Defaults",
            "Are you sure you want to reset all settings to default values?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                # Reset configuration to defaults
                self.config.config = self.config._get_default_config()
                self.config.save()
                
                # Reload settings in UI
                self._load_settings()
                
                self.logger.info("Settings reset to defaults")
                QMessageBox.information(self, "Success", "Settings reset to defaults!")
                
            except Exception as e:
                self.logger.error(f"Error resetting settings: {e}")
                QMessageBox.critical(self, "Error", f"Failed to reset settings: {e}")


class SystemTrayIcon(QSystemTrayIcon):
    """System tray icon for the application."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = get_config()
        self.logger = get_logger("system_tray")
        self.event_bus = get_event_bus()
        
        # Create icon (placeholder)
        self._create_icon()
        
        # Create context menu
        self._create_context_menu()
        
        # Set up event handlers
        self._setup_event_handlers()
        
        # Status timer
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self._update_status)
        self.status_timer.start(1000)  # Update every second
        
        self.logger.info("System tray initialized")
    
    def _create_icon(self):
        """Create the system tray icon."""
        # Create a simple colored icon (you can replace this with a proper icon file)
        pixmap = QPixmap(32, 32)
        pixmap.fill(QColor(52, 152, 219))  # Blue color
        
        # Add a microphone symbol (simple text)
        painter = QPainter(pixmap)
        painter.setPen(QColor(255, 255, 255))
        painter.setFont(QFont("Arial", 20))
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "🎤")
        painter.end()
        
        self.setIcon(QIcon(pixmap))
        self.setToolTip("Speech-to-Text Application")
    
    def _create_context_menu(self):
        """Create the context menu."""
        menu = QMenu()
        
        # Status section
        status_group = menu.addAction("Status: Ready")
        status_group.setEnabled(False)
        self.status_action = status_group
        
        menu.addSeparator()
        
        # Control actions
        start_action = menu.addAction("Start Recording")
        start_action.triggered.connect(self._start_recording)
        
        stop_action = menu.addAction("Stop Recording")
        stop_action.triggered.connect(self._stop_recording)
        
        menu.addSeparator()
        
        # Settings
        settings_action = menu.addAction("Settings")
        settings_action.triggered.connect(self._show_settings)
        
        # Test
        test_action = menu.addAction("Test Text Insertion")
        test_action.triggered.connect(self._test_insertion)
        
        menu.addSeparator()
        
        # Exit
        exit_action = menu.addAction("Exit")
        exit_action.triggered.connect(self._exit_application)
        
        self.setContextMenu(menu)
    
    def _setup_event_handlers(self):
        """Set up event handlers."""
        # Subscribe to events
        self.event_bus.subscribe(EventTypes.SPEECH_RESULT, self._on_speech_result)
        self.event_bus.subscribe(EventTypes.SPEECH_ERROR, self._on_speech_error)
        self.event_bus.subscribe(EventTypes.AUDIO_STARTED, self._on_audio_started)
        self.event_bus.subscribe(EventTypes.AUDIO_STOPPED, self._on_audio_stopped)
    
    def _start_recording(self):
        """Start audio recording."""
        self.logger.info("Start recording requested from system tray")
        self.event_bus.publish_sync(EventTypes.HOTKEY_PRESSED, 'activate', 'system_tray')
    
    def _stop_recording(self):
        """Stop audio recording."""
        self.logger.info("Stop recording requested from system tray")
        self.event_bus.publish_sync(EventTypes.HOTKEY_RELEASED, 'deactivate', 'system_tray')
    
    def _show_settings(self):
        """Show the settings dialog."""
        dialog = SettingsDialog()
        dialog.exec()
    
    def _test_insertion(self):
        """Test text insertion functionality."""
        self.logger.info("Testing text insertion from system tray")
        # This would trigger a test of the text insertion system
        self.event_bus.publish_sync('test.insertion', 'Test text from system tray', 'system_tray')
    
    def _exit_application(self):
        """Exit the application."""
        self.logger.info("Exit requested from system tray")
        self.event_bus.publish_sync(EventTypes.APP_STOPPING, source='system_tray')
        QApplication.quit()
    
    def _on_speech_result(self, event):
        """Handle speech recognition result."""
        text = event.data.get('text', '') if event.data else ''
        self.showMessage(
            "Speech Recognized",
            f"Text: {text[:50]}{'...' if len(text) > 50 else ''}",
            QSystemTrayIcon.MessageIcon.Information,
            3000
        )
    
    def _on_speech_error(self, event):
        """Handle speech recognition error."""
        error_msg = event.data if event.data else 'Unknown error'
        self.showMessage(
            "Speech Recognition Error",
            error_msg,
            QSystemTrayIcon.MessageIcon.Warning,
            5000
        )
    
    def _on_audio_started(self, event):
        """Handle audio started event."""
        self.status_action.setText("Status: Recording")
        self.showMessage(
            "Recording Started",
            "Audio recording is now active",
            QSystemTrayIcon.MessageIcon.Information,
            2000
        )
    
    def _on_audio_stopped(self, event):
        """Handle audio stopped event."""
        self.status_action.setText("Status: Ready")
        self.showMessage(
            "Recording Stopped",
            "Audio recording has stopped",
            QSystemTrayIcon.MessageIcon.Information,
            2000
        )
    
    def _update_status(self):
        """Update the status display."""
        # This method can be used to update status information
        # based on the current state of the application
        pass
    
    def cleanup(self):
        """Clean up system tray resources."""
        if self.status_timer:
            self.status_timer.stop()
        
        self.logger.info("System tray cleaned up")
    
    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup()


# Missing import for QPainter
from PyQt6.QtGui import QPainter
