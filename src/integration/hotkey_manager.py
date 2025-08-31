"""
Global hotkey manager for the Speech-to-Text application.
Handles system-wide keyboard shortcuts for activating speech recognition.
"""

import asyncio
import threading
from typing import List, Callable, Optional, Dict, Any
from pynput import keyboard
from pynput.keyboard import Key, KeyCode

from ..utils.logger import get_logger
from ..utils.config_manager import get_config
from ..core.event_bus import get_event_bus, EventTypes


class HotkeyManager:
    """Manages global keyboard shortcuts for the application."""
    
    def __init__(self):
        self.config = get_config()
        self.logger = get_logger("hotkey_manager")
        self.event_bus = get_event_bus()
        
        # Hotkey configuration
        self.hotkey_config = self.config.get_section('hotkeys')
        self.activate_keys = self.hotkey_config.get('activate', ['ctrl'])
        self.deactivate_keys = self.hotkey_config.get('deactivate', ['ctrl', 'shift', 'q'])
        self.pause_keys = self.hotkey_config.get('pause', ['ctrl', 'shift', 'p'])
        
        # Keyboard listener
        self.keyboard_listener = None
        
        # Hotkey state
        self.is_active = False
        self.is_paused = False
        self.pressed_keys = set()
        
        # Callbacks
        self.activate_callback: Optional[Callable] = None
        self.deactivate_callback: Optional[Callable] = None
        self.pause_callback: Optional[Callable] = None
        
        # Thread safety
        self._lock = threading.Lock()
        
        # Initialize hotkeys
        self._init_hotkeys()
    
    def _init_hotkeys(self):
        """Initialize the keyboard listener and hotkeys."""
        try:
            # Convert key names to Key objects
            self.activate_keys = self._parse_key_combination(self.activate_keys)
            self.deactivate_keys = self._parse_key_combination(self.deactivate_keys)
            self.pause_keys = self._parse_key_combination(self.pause_keys)
            
            # Start keyboard listener
            self.keyboard_listener = keyboard.Listener(
                on_press=self._on_key_press,
                on_release=self._on_key_release
            )
            self.keyboard_listener.start()
            
            self.logger.info("Hotkey manager initialized successfully")
            self.logger.info(f"Activate: {self._format_key_combination(self.activate_keys)}")
            self.logger.info(f"Deactivate: {self._format_key_combination(self.deactivate_keys)}")
            self.logger.info(f"Pause: {self._format_key_combination(self.pause_keys)}")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize hotkey manager: {e}")
            raise
    
    def _parse_key_combination(self, key_names: List[str]) -> List[Any]:
        """Parse key names to Key objects."""
        parsed_keys = []
        
        for key_name in key_names:
            if key_name.lower() == 'ctrl':
                parsed_keys.append(Key.ctrl)
            elif key_name.lower() == 'shift':
                parsed_keys.append(Key.shift)
            elif key_name.lower() == 'alt':
                parsed_keys.append(Key.alt)
            elif key_name.lower() == 'cmd' or key_name.lower() == 'super':
                parsed_keys.append(Key.cmd)
            elif key_name.lower() == 'space':
                parsed_keys.append(Key.space)
            elif key_name.lower() == 'enter':
                parsed_keys.append(Key.enter)
            elif key_name.lower() == 'escape':
                parsed_keys.append(Key.esc)
            elif key_name.lower() == 'tab':
                parsed_keys.append(Key.tab)
            elif key_name.lower() == 'backspace':
                parsed_keys.append(Key.backspace)
            elif key_name.lower() == 'delete':
                parsed_keys.append(Key.delete)
            elif key_name.lower() == 'up':
                parsed_keys.append(Key.up)
            elif key_name.lower() == 'down':
                parsed_keys.append(Key.down)
            elif key_name.lower() == 'left':
                parsed_keys.append(Key.left)
            elif key_name.lower() == 'right':
                parsed_keys.append(Key.right)
            elif key_name.lower() == 'home':
                parsed_keys.append(Key.home)
            elif key_name.lower() == 'end':
                parsed_keys.append(Key.end)
            elif key_name.lower() == 'page_up':
                parsed_keys.append(Key.page_up)
            elif key_name.lower() == 'page_down':
                parsed_keys.append(Key.page_down)
            elif key_name.lower() == 'f1':
                parsed_keys.append(Key.f1)
            elif key_name.lower() == 'f2':
                parsed_keys.append(Key.f2)
            elif key_name.lower() == 'f3':
                parsed_keys.append(Key.f3)
            elif key_name.lower() == 'f4':
                parsed_keys.append(Key.f4)
            elif key_name.lower() == 'f5':
                parsed_keys.append(Key.f5)
            elif key_name.lower() == 'f6':
                parsed_keys.append(Key.f6)
            elif key_name.lower() == 'f7':
                parsed_keys.append(Key.f7)
            elif key_name.lower() == 'f8':
                parsed_keys.append(Key.f8)
            elif key_name.lower() == 'f9':
                parsed_keys.append(Key.f9)
            elif key_name.lower() == 'f10':
                parsed_keys.append(Key.f10)
            elif key_name.lower() == 'f11':
                parsed_keys.append(Key.f11)
            elif key_name.lower() == 'f12':
                parsed_keys.append(Key.f12)
            elif len(key_name) == 1:
                # Single character key
                parsed_keys.append(KeyCode.from_char(key_name.lower()))
            else:
                # Try to parse as a single character
                try:
                    parsed_keys.append(KeyCode.from_char(key_name.lower()))
                except ValueError:
                    self.logger.warning(f"Unknown key: {key_name}")
        
        return parsed_keys
    
    def _format_key_combination(self, keys: List[Any]) -> str:
        """Format key combination for display."""
        key_names = []
        for key in keys:
            if isinstance(key, Key):
                key_names.append(key.name)
            elif isinstance(key, KeyCode):
                key_names.append(key.char.upper() if key.char else str(key))
            else:
                key_names.append(str(key))
        
        return '+'.join(key_names)
    
    def _on_key_press(self, key):
        """Handle key press events."""
        try:
            with self._lock:
                # Add pressed key to set
                self.pressed_keys.add(key)
                
                # Check for hotkey combinations
                self._check_hotkeys()
                
        except Exception as e:
            self.logger.error(f"Error handling key press: {e}")
    
    def _on_key_release(self, key):
        """Handle key release events."""
        try:
            with self._lock:
                # Remove released key from set
                self.pressed_keys.discard(key)
                
                # Check if we should deactivate (when activate key is released)
                if key in self.activate_keys and self.is_active:
                    self._deactivate_speech()
                
        except Exception as e:
            self.logger.error(f"Error handling key release: {e}")
    
    def _check_hotkeys(self):
        """Check if any hotkey combinations are pressed."""
        # Check activate hotkey
        if self._is_combination_pressed(self.activate_keys) and not self.is_active:
            self._activate_speech()
        
        # Check deactivate hotkey
        elif self._is_combination_pressed(self.deactivate_keys):
            self._deactivate_speech()
        
        # Check pause hotkey
        elif self._is_combination_pressed(self.pause_keys):
            self._toggle_pause()
    
    def _is_combination_pressed(self, required_keys: List[Any]) -> bool:
        """Check if a combination of keys is pressed."""
        if not required_keys:
            return False
        
        # Check if all required keys are pressed
        for key in required_keys:
            if key not in self.pressed_keys:
                return False
        
        return True
    
    def _activate_speech(self):
        """Activate speech recognition."""
        if self.is_active:
            return
        
        self.is_active = True
        self.is_paused = False
        
        self.logger.info("Speech recognition activated")
        self.event_bus.publish_sync(EventTypes.HOTKEY_PRESSED, 'activate', 'hotkey_manager')
        
        # Call callback if provided
        if self.activate_callback:
            try:
                self.activate_callback()
            except Exception as e:
                self.logger.error(f"Error in activate callback: {e}")
    
    def _deactivate_speech(self):
        """Deactivate speech recognition."""
        if not self.is_active:
            return
        
        self.is_active = False
        self.is_paused = False
        
        self.logger.info("Speech recognition deactivated")
        self.event_bus.publish_sync(EventTypes.HOTKEY_RELEASED, 'deactivate', 'hotkey_manager')
        
        # Call callback if provided
        if self.deactivate_callback:
            try:
                self.deactivate_callback()
            except Exception as e:
                self.logger.error(f"Error in deactivate callback: {e}")
    
    def _toggle_pause(self):
        """Toggle pause state."""
        if not self.is_active:
            return
        
        self.is_paused = not self.is_paused
        
        action = 'paused' if self.is_paused else 'resumed'
        self.logger.info(f"Speech recognition {action}")
        
        # Call callback if provided
        if self.pause_callback:
            try:
                self.pause_callback(self.is_paused)
            except Exception as e:
                self.logger.error(f"Error in pause callback: {e}")
    
    def set_activate_callback(self, callback: Callable):
        """Set callback for when speech recognition is activated."""
        self.activate_callback = callback
    
    def set_deactivate_callback(self, callback: Callable):
        """Set callback for when speech recognition is deactivated."""
        self.deactivate_callback = callback
    
    def set_pause_callback(self, callback: Callable):
        """Set callback for when pause state changes."""
        self.pause_callback = callback
    
    def is_speech_active(self) -> bool:
        """Check if speech recognition is currently active."""
        with self._lock:
            return self.is_active and not self.is_paused
    
    def is_speech_paused(self) -> bool:
        """Check if speech recognition is paused."""
        with self._lock:
            return self.is_paused
    
    def force_activate(self):
        """Force activate speech recognition (for testing)."""
        self._activate_speech()
    
    def force_deactivate(self):
        """Force deactivate speech recognition (for testing)."""
        self._deactivate_speech()
    
    def update_hotkeys(self, new_config: Dict[str, List[str]]):
        """Update hotkey configuration."""
        try:
            with self._lock:
                # Update configuration
                if 'activate' in new_config:
                    self.activate_keys = self._parse_key_combination(new_config['activate'])
                
                if 'deactivate' in new_config:
                    self.deactivate_keys = self._parse_key_combination(new_config['deactivate'])
                
                if 'pause' in new_config:
                    self.pause_keys = self._parse_key_combination(new_config['pause'])
                
                self.logger.info("Hotkeys updated successfully")
                
        except Exception as e:
            self.logger.error(f"Error updating hotkeys: {e}")
    
    def get_current_hotkeys(self) -> Dict[str, List[str]]:
        """Get current hotkey configuration."""
        return {
            'activate': [str(key) for key in self.activate_keys],
            'deactivate': [str(key) for key in self.deactivate_keys],
            'pause': [str(key) for key in self.pause_keys]
        }
    
    def cleanup(self):
        """Clean up hotkey manager resources."""
        if self.keyboard_listener:
            self.keyboard_listener.stop()
            self.keyboard_listener = None
        
        self.pressed_keys.clear()
        self.is_active = False
        self.is_paused = False
        
        self.logger.info("Hotkey manager cleaned up")
    
    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup()
