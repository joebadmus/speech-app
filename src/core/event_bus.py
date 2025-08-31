"""
Event bus system for the Speech-to-Text application.
Provides a centralized communication hub for all services.
"""

import asyncio
import weakref
from typing import Any, Callable, Dict, List, Optional, Set
from collections import defaultdict

from ..utils.logger import get_logger


class Event:
    """Base event class for all application events."""
    
    def __init__(self, event_type: str, data: Any = None, source: str = None):
        self.event_type = event_type
        self.data = data
        self.source = source
        self.timestamp = asyncio.get_event_loop().time()
    
    def __repr__(self):
        return f"Event({self.event_type}, data={self.data}, source={self.source})"


class EventBus:
    """Centralized event bus for inter-service communication."""
    
    def __init__(self):
        self._subscribers: Dict[str, Set[weakref.ref]] = defaultdict(set)
        self._async_subscribers: Dict[str, Set[weakref.ref]] = defaultdict(set)
        self._logger = get_logger("event_bus")
        self._loop = None
    
    def subscribe(self, event_type: str, callback: Callable, async_callback: bool = False):
        """Subscribe to an event type."""
        if async_callback:
            self._async_subscribers[event_type].add(weakref.ref(callback))
            self._logger.debug(f"Async subscriber added for event: {event_type}")
        else:
            self._subscribers[event_type].add(weakref.ref(callback))
            self._logger.debug(f"Subscriber added for event: {event_type}")
    
    def unsubscribe(self, event_type: str, callback: Callable):
        """Unsubscribe from an event type."""
        # Remove from sync subscribers
        self._subscribers[event_type].discard(weakref.ref(callback))
        
        # Remove from async subscribers
        self._async_subscribers[event_type].discard(weakref.ref(callback))
        
        self._logger.debug(f"Subscriber removed for event: {event_type}")
    
    def publish(self, event: Event):
        """Publish an event to all subscribers."""
        self._logger.debug(f"Publishing event: {event}")
        
        # Publish to sync subscribers
        dead_refs = set()
        for ref in self._subscribers[event.event_type]:
            callback = ref()
            if callback is not None:
                try:
                    callback(event)
                except Exception as e:
                    self._logger.error(f"Error in sync subscriber: {e}")
            else:
                dead_refs.add(ref)
        
        # Clean up dead references
        self._subscribers[event.event_type] -= dead_refs
        
        # Publish to async subscribers
        if self._async_subscribers[event.event_type]:
            asyncio.create_task(self._publish_async(event))
    
    async def _publish_async(self, event: Event):
        """Publish event to async subscribers."""
        dead_refs = set()
        
        for ref in self._async_subscribers[event.event_type]:
            callback = ref()
            if callback is not None:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(event)
                    else:
                        callback(event)
                except Exception as e:
                    self._logger.error(f"Error in async subscriber: {e}")
            else:
                dead_refs.add(ref)
        
        # Clean up dead references
        self._async_subscribers[event.event_type] -= dead_refs
    
    def publish_sync(self, event_type: str, data: Any = None, source: str = None):
        """Publish a synchronous event."""
        event = Event(event_type, data, source)
        self.publish(event)
    
    async def publish_async(self, event_type: str, data: Any = None, source: str = None):
        """Publish an asynchronous event."""
        event = Event(event_type, data, source)
        await self._publish_async(event)
    
    def get_subscriber_count(self, event_type: str) -> int:
        """Get the number of subscribers for an event type."""
        sync_count = len(self._subscribers[event_type])
        async_count = len(self._async_subscribers[event_type])
        return sync_count + async_count
    
    def list_event_types(self) -> List[str]:
        """Get a list of all event types with subscribers."""
        all_types = set(self._subscribers.keys()) | set(self._async_subscribers.keys())
        return list(all_types)
    
    def clear_subscribers(self, event_type: str = None):
        """Clear all subscribers for an event type or all events."""
        if event_type:
            self._subscribers[event_type].clear()
            self._async_subscribers[event_type].clear()
            self._logger.info(f"Cleared subscribers for event: {event_type}")
        else:
            self._subscribers.clear()
            self._async_subscribers.clear()
            self._logger.info("Cleared all subscribers")


# Global event bus instance
_event_bus: Optional[EventBus] = None


def get_event_bus() -> EventBus:
    """Get or create global event bus."""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus


def setup_event_bus() -> EventBus:
    """Setup global event bus."""
    global _event_bus
    _event_bus = EventBus()
    return _event_bus


# Common event types
class EventTypes:
    """Common event type constants."""
    
    # Audio events
    AUDIO_STARTED = "audio.started"
    AUDIO_STOPPED = "audio.stopped"
    AUDIO_DATA = "audio.data"
    AUDIO_ERROR = "audio.error"
    
    # Speech recognition events
    SPEECH_STARTED = "speech.started"
    SPEECH_RESULT = "speech.result"
    SPEECH_ERROR = "speech.error"
    SPEECH_TIMEOUT = "speech.timeout"
    
    # Text-to-speech events
    TTS_STARTED = "tts.started"
    TTS_COMPLETED = "tts.completed"
    TTS_ERROR = "tts.error"
    
    # System events
    HOTKEY_PRESSED = "hotkey.pressed"
    HOTKEY_RELEASED = "hotkey.released"
    TEXT_INSERTED = "text.inserted"
    APP_STARTED = "app.started"
    APP_STOPPING = "app.stopping"
    
    # Configuration events
    CONFIG_CHANGED = "config.changed"
    CONFIG_RELOADED = "config.reloaded"
