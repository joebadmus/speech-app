#!/usr/bin/env python3
"""
Basic test script for the Speech-to-Text application.
Tests core functionality without requiring full application startup.
"""

import sys
import os
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

def test_imports():
    """Test that all modules can be imported."""
    print("Testing module imports...")
    
    try:
        from src.utils.logger import get_logger
        from src.utils.config_manager import get_config
        from src.core.event_bus import get_event_bus, EventTypes
        print("✓ Core modules imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import core modules: {e}")
        return False
    
    try:
        from src.core.audio_service import AudioService
        print("✓ Audio service imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import audio service: {e}")
        return False
    
    try:
        from src.ai.whisper_engine import WhisperEngine
        print("✓ Whisper engine imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import Whisper engine: {e}")
        return False
    
    try:
        from src.integration.hotkey_manager import HotkeyManager
        print("✓ Hotkey manager imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import hotkey manager: {e}")
        return False
    
    try:
        from src.integration.system_integration import SystemIntegration
        print("✓ System integration imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import system integration: {e}")
        return False
    
    return True

def test_configuration():
    """Test configuration loading."""
    print("\nTesting configuration...")
    
    try:
        from src.utils.config_manager import get_config
        config = get_config()
        
        # Test basic configuration sections
        required_sections = ['audio', 'speech', 'tts', 'hotkeys', 'system', 'logging']
        for section in required_sections:
            if config.get_section(section):
                print(f"✓ Configuration section '{section}' loaded")
            else:
                print(f"✗ Configuration section '{section}' missing")
                return False
        
        # Test specific values
        sample_rate = config.get('audio.sample_rate')
        if sample_rate and isinstance(sample_rate, int):
            print(f"✓ Audio sample rate: {sample_rate}")
        else:
            print("✗ Invalid audio sample rate")
            return False
        
        print("✓ Configuration loaded successfully")
        return True
        
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False

def test_event_bus():
    """Test event bus functionality."""
    print("\nTesting event bus...")
    
    try:
        from src.core.event_bus import get_event_bus, EventTypes
        event_bus = get_event_bus()
        
        # Test event subscription
        test_events = []
        def test_callback(event):
            test_events.append(event)
        
        event_bus.subscribe(EventTypes.APP_STARTED, test_callback)
        print("✓ Event subscription successful")
        
        # Test event publishing
        event_bus.publish_sync(EventTypes.APP_STARTED, "test data", "test")
        print("✓ Event publishing successful")
        
        # Test event reception
        if test_events and len(test_events) > 0:
            event = test_events[0]
            if event.event_type == EventTypes.APP_STARTED and event.data == "test data":
                print("✓ Event reception successful")
            else:
                print("✗ Event data mismatch")
                return False
        else:
            print("✗ No events received")
            return False
        
        # Clean up
        event_bus.unsubscribe(EventTypes.APP_STARTED, test_callback)
        print("✓ Event bus test completed successfully")
        return True
        
    except Exception as e:
        print(f"✗ Event bus test failed: {e}")
        return False

def test_audio_service():
    """Test audio service initialization."""
    print("\nTesting audio service...")
    
    try:
        from src.core.audio_service import AudioService
        
        # Test service creation
        audio_service = AudioService()
        print("✓ Audio service created successfully")
        
        # Test device enumeration
        devices = audio_service.get_audio_devices()
        if devices and 'input' in devices:
            input_count = len(devices['input'])
            print(f"✓ Found {input_count} audio input devices")
        else:
            print("⚠ No audio input devices found (this may be normal)")
        
        # Clean up
        audio_service.cleanup()
        print("✓ Audio service test completed successfully")
        return True
        
    except Exception as e:
        print(f"✗ Audio service test failed: {e}")
        return False

def test_whisper_engine():
    """Test Whisper engine initialization."""
    print("\nTesting Whisper engine...")
    
    try:
        from src.ai.whisper_engine import WhisperEngine
        
        # Test service creation
        whisper_engine = WhisperEngine()
        print("✓ Whisper engine created successfully")
        
        # Test readiness
        if whisper_engine.is_ready():
            print("✓ Whisper engine is ready")
        else:
            print("⚠ Whisper engine not ready (may need model download)")
        
        # Test model info
        model_info = whisper_engine.get_model_info()
        if model_info:
            print(f"✓ Model info retrieved: {model_info.get('name', 'unknown')}")
        
        # Clean up
        whisper_engine.cleanup()
        print("✓ Whisper engine test completed successfully")
        return True
        
    except Exception as e:
        print(f"✗ Whisper engine test failed: {e}")
        return False

def test_hotkey_manager():
    """Test hotkey manager initialization."""
    print("\nTesting hotkey manager...")
    
    try:
        from src.integration.hotkey_manager import HotkeyManager
        
        # Test service creation
        hotkey_manager = HotkeyManager()
        print("✓ Hotkey manager created successfully")
        
        # Test hotkey configuration
        hotkeys = hotkey_manager.get_current_hotkeys()
        if hotkeys and 'activate' in hotkeys:
            print(f"✓ Hotkey configuration loaded: {hotkeys['activate']}")
        else:
            print("⚠ Hotkey configuration incomplete")
        
        # Clean up
        hotkey_manager.cleanup()
        print("✓ Hotkey manager test completed successfully")
        return True
        
    except Exception as e:
        print(f"✗ Hotkey manager test failed: {e}")
        return False

def test_system_integration():
    """Test system integration initialization."""
    print("\nTesting system integration...")
    
    try:
        from src.integration.system_integration import SystemIntegration
        
        # Test service creation
        system_integration = SystemIntegration()
        print("✓ System integration created successfully")
        
        # Test status retrieval
        status = system_integration.get_insertion_status()
        if status:
            print(f"✓ System integration status: {status.get('insertion_method', 'unknown')}")
        else:
            print("⚠ System integration status unavailable")
        
        # Clean up
        system_integration.cleanup()
        print("✓ System integration test completed successfully")
        return True
        
    except Exception as e:
        print(f"✗ System integration test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("Speech-to-Text Application - Basic Functionality Test")
    print("=" * 60)
    
    tests = [
        ("Module Imports", test_imports),
        ("Configuration", test_configuration),
        ("Event Bus", test_event_bus),
        ("Audio Service", test_audio_service),
        ("Whisper Engine", test_whisper_engine),
        ("Hotkey Manager", test_hotkey_manager),
        ("System Integration", test_system_integration),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{test_name}")
        print("-" * len(test_name))
        
        try:
            if test_func():
                passed += 1
            else:
                print(f"✗ {test_name} failed")
        except Exception as e:
            print(f"✗ {test_name} failed with exception: {e}")
    
    print("\n" + "=" * 60)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The application should work correctly.")
        return 0
    else:
        print("⚠ Some tests failed. Check the output above for details.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
