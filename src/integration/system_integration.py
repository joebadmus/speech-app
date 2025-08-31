"""
System integration service for inserting transcribed text into focused applications.
Handles clipboard operations and direct text typing.
"""

import asyncio
import time
import threading
from typing import Optional, Dict, Any
import pyautogui
import pyperclip
from pynput import keyboard

from ..utils.logger import get_logger
from ..utils.config_manager import get_config
from ..core.event_bus import get_event_bus, EventTypes


class SystemIntegration:
    """Manages system integration for text insertion."""
    
    def __init__(self):
        self.config = get_config()
        self.logger = get_logger("system_integration")
        self.event_bus = get_event_bus()
        
        # Configuration
        self.system_config = self.config.get_section('system')
        self.insertion_method = self.system_config.get('text_insertion_method', 'clipboard')
        self.typing_delay = self.system_config.get('typing_delay', 0.01)
        self.confirm_insertion = self.system_config.get('confirm_insertion', True)
        self.max_text_length = self.system_config.get('max_text_length', 1000)
        
        # State
        self.is_inserting = False
        self.last_inserted_text = ""
        
        # Thread safety
        self._lock = threading.Lock()
        
        # Initialize PyAutoGUI safety
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.01
        
        self.logger.info("System integration initialized")
        self.logger.info(f"Insertion method: {self.insertion_method}")
        self.logger.info(f"Typing delay: {self.typing_delay}s")
    
    def insert_text(self, text: str, method: Optional[str] = None) -> bool:
        """Insert text into the currently focused application."""
        if not text or not text.strip():
            self.logger.warning("Attempted to insert empty text")
            return False
        
        # Truncate text if too long
        if len(text) > self.max_text_length:
            self.logger.warning(f"Text too long ({len(text)} chars), truncating to {self.max_text_length}")
            text = text[:self.max_text_length]
        
        # Use specified method or default
        insertion_method = method or self.insertion_method
        
        try:
            with self._lock:
                if self.is_inserting:
                    self.logger.warning("Text insertion already in progress")
                    return False
                
                self.is_inserting = True
                
                # Confirm insertion if required
                if self.confirm_insertion and not self._confirm_insertion(text):
                    self.logger.info("Text insertion cancelled by user")
                    return False
                
                # Insert text using specified method
                success = False
                if insertion_method == 'clipboard':
                    success = self._insert_via_clipboard(text)
                elif insertion_method == 'typing':
                    success = self._insert_via_typing(text)
                elif insertion_method == 'both':
                    success = self._insert_via_clipboard(text) or self._insert_via_typing(text)
                else:
                    self.logger.error(f"Unknown insertion method: {insertion_method}")
                    return False
                
                if success:
                    self.last_inserted_text = text
                    self.logger.info(f"Text inserted successfully: {text[:50]}...")
                    
                    # Publish event
                    self.event_bus.publish_sync(
                        EventTypes.TEXT_INSERTED,
                        {
                            'text': text,
                            'method': insertion_method,
                            'timestamp': time.time()
                        },
                        'system_integration'
                    )
                    
                    return True
                else:
                    self.logger.error("Failed to insert text")
                    return False
                
        except Exception as e:
            self.logger.error(f"Error inserting text: {e}")
            return False
        finally:
            self.is_inserting = False
    
    def _insert_via_clipboard(self, text: str) -> bool:
        """Insert text using clipboard method."""
        try:
            # Store current clipboard content
            original_clipboard = pyperclip.paste()
            
            # Set new text to clipboard
            pyperclip.copy(text)
            
            # Wait a moment for clipboard to update
            time.sleep(0.1)
            
            # Paste using Ctrl+V
            pyautogui.hotkey('ctrl', 'v')
            
            # Wait for paste to complete
            time.sleep(0.1)
            
            # Restore original clipboard content
            pyperclip.copy(original_clipboard)
            
            self.logger.debug("Text inserted via clipboard")
            return True
            
        except Exception as e:
            self.logger.error(f"Error inserting text via clipboard: {e}")
            return False
    
    def _insert_via_typing(self, text: str) -> bool:
        """Insert text using direct typing method."""
        try:
            # Type the text character by character
            pyautogui.write(text, interval=self.typing_delay)
            
            self.logger.debug("Text inserted via typing")
            return True
            
        except Exception as e:
            self.logger.error(f"Error inserting text via typing: {e}")
            return False
    
    def _confirm_insertion(self, text: str) -> bool:
        """Confirm text insertion with user (placeholder for future implementation)."""
        # For now, always return True
        # In the future, this could show a confirmation dialog
        return True
    
    def get_focused_window_info(self) -> Dict[str, Any]:
        """Get information about the currently focused window."""
        try:
            # Get current mouse position
            x, y = pyautogui.position()
            
            # Get screen size
            screen_width, screen_height = pyautogui.size()
            
            return {
                'mouse_position': {'x': x, 'y': y},
                'screen_size': {'width': screen_width, 'height': screen_height},
                'timestamp': time.time()
            }
            
        except Exception as e:
            self.logger.error(f"Error getting focused window info: {e}")
            return {}
    
    def simulate_key_press(self, key: str):
        """Simulate a key press."""
        try:
            pyautogui.press(key)
            self.logger.debug(f"Simulated key press: {key}")
        except Exception as e:
            self.logger.error(f"Error simulating key press: {e}")
    
    def simulate_hotkey(self, *keys):
        """Simulate a hotkey combination."""
        try:
            pyautogui.hotkey(*keys)
            self.logger.debug(f"Simulated hotkey: {'+'.join(keys)}")
        except Exception as e:
            self.logger.error(f"Error simulating hotkey: {e}")
    
    def get_clipboard_content(self) -> str:
        """Get current clipboard content."""
        try:
            return pyperclip.paste()
        except Exception as e:
            self.logger.error(f"Error getting clipboard content: {e}")
            return ""
    
    def set_clipboard_content(self, text: str) -> bool:
        """Set clipboard content."""
        try:
            pyperclip.copy(text)
            return True
        except Exception as e:
            self.logger.error(f"Error setting clipboard content: {e}")
            return False
    
    def clear_clipboard(self):
        """Clear clipboard content."""
        try:
            pyperclip.copy("")
            self.logger.debug("Clipboard cleared")
        except Exception as e:
            self.logger.error(f"Error clearing clipboard: {e}")
    
    def get_insertion_status(self) -> Dict[str, Any]:
        """Get current insertion status."""
        return {
            'is_inserting': self.is_inserting,
            'last_inserted_text': self.last_inserted_text,
            'insertion_method': self.insertion_method,
            'typing_delay': self.typing_delay,
            'confirm_insertion': self.confirm_insertion,
            'max_text_length': self.max_text_length
        }
    
    def update_config(self, new_config: Dict[str, Any]):
        """Update configuration settings."""
        try:
            with self._lock:
                if 'text_insertion_method' in new_config:
                    self.insertion_method = new_config['text_insertion_method']
                
                if 'typing_delay' in new_config:
                    self.typing_delay = new_config['typing_delay']
                
                if 'confirm_insertion' in new_config:
                    self.confirm_insertion = new_config['confirm_insertion']
                
                if 'max_text_length' in new_config:
                    self.max_text_length = new_config['max_text_length']
                
                self.logger.info("System integration configuration updated")
                
        except Exception as e:
            self.logger.error(f"Error updating configuration: {e}")
    
    def test_insertion(self, test_text: str = "Test text insertion") -> bool:
        """Test text insertion functionality."""
        self.logger.info("Testing text insertion...")
        
        # Test clipboard method
        clipboard_success = self._insert_via_clipboard(test_text)
        self.logger.info(f"Clipboard insertion test: {'PASSED' if clipboard_success else 'FAILED'}")
        
        # Test typing method
        typing_success = self._insert_via_typing(test_text)
        self.logger.info(f"Typing insertion test: {'PASSED' if typing_success else 'FAILED'}")
        
        return clipboard_success or typing_success
    
    def cleanup(self):
        """Clean up system integration resources."""
        try:
            # Clear clipboard
            self.clear_clipboard()
            
            # Reset state
            self.is_inserting = False
            self.last_inserted_text = ""
            
            self.logger.info("System integration cleaned up")
            
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")
    
    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup()
