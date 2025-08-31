# Speech-to-Text Application

A lightweight, real-time speech recognition application that converts live speech to text and automatically inserts it into any currently focused window or application.

## Features

- **Real-time Speech Recognition**: Uses OpenAI Whisper for high-quality, local speech-to-text conversion
- **Global Hotkeys**: Activate speech recognition by holding Ctrl key (configurable)
- **Automatic Text Insertion**: Inserts transcribed text into focused applications via clipboard or direct typing
- **AI-Powered TTS**: Text-to-speech functionality with multiple engine support
- **System Tray Interface**: Modern PyQt6-based system tray with comprehensive settings
- **Cross-Platform**: Works on Windows, macOS, and Linux
- **Background Operation**: Runs silently in the background until activated

## Architecture

The application follows a microservices architecture with event-driven communication:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Audio Input   │    │  Speech-to-    │    │   Text Output   │
│   Service       │───▶│  Text Service  │───▶│   Service       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Hotkey        │    │  AI Processing  │    │  System        │
│  Manager       │    │  Service        │    │  Integration   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Requirements

- Python 3.8 or higher
- PyAudio (for audio capture)
- OpenAI Whisper (for speech recognition)
- PyQt6 (for GUI)
- Additional dependencies listed in `requirements.txt`

## Installation & Security Setup

### 🔒 **Secure Environment Setup (Recommended)**

For production use, we strongly recommend setting up a secure environment with a dedicated user and minimal privileges.

#### **Linux (Ubuntu/Debian/CentOS/RHEL/Fedora)**

1. **Clone the Repository**
   ```bash
   git clone <repository-url>
   cd speech-to-text-app
   ```

2. **Set Up Secure Environment**
   ```bash
   # Make scripts executable
   chmod +x setup_secure_env.sh deploy.sh
   
   # Run the secure environment setup (as root)
   sudo ./setup_secure_env.sh
   
   # Deploy the application
   sudo ./deploy.sh
   ```

3. **Configure the Application**
   ```bash
   # Edit main configuration
   sudo nano /etc/speech-app/settings.yaml
   
   # Add your API keys
   sudo nano /etc/speech-app/api_keys.env
   ```

4. **Start the Application**
   ```bash
   # Test first
   sudo -u speechuser /opt/speech-app/test_basic.py
   
   # Start manually
   sudo -u speechuser /opt/speech-app/start.sh
   
   # Or start as a service (auto-restart)
   sudo systemctl start speech-app
   sudo systemctl enable speech-app
   ```

#### **macOS**

1. **Clone the Repository**
   ```bash
   git clone <repository-url>
   cd speech-to-text-app
   ```

2. **Set Up Secure Environment**
   ```bash
   # Make scripts executable
   chmod +x setup_macos.sh deploy.sh
   
   # Run the secure environment setup (as root)
   sudo ./setup_macos.sh
   
   # Deploy the application
   sudo ./deploy.sh
   ```

3. **Configure the Application**
   ```bash
   # Edit main configuration
   sudo nano /etc/speech-app/settings.yaml
   
   # Add your API keys
   sudo nano /etc/speech-app/api_keys.env
   ```

4. **Start the Application**
   ```bash
   # Test first
   sudo -u speechuser /opt/speech-app/test_basic.py
   
   # Start manually
   sudo -u speechuser /opt/speech-app/start.sh
   
   # The LaunchAgent will start automatically on login
   ```

### 🚀 **Quick Start (Development)**

For development and testing only:

1. **Clone the Repository**
   ```bash
   git clone <repository-url>
   cd speech-to-text-app
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure API Keys (Optional)**
   ```bash
   cp config/api_keys.env.example config/api_keys.env
   # Edit config/api_keys.env with your actual API keys
   ```

5. **Run the Application**
   ```bash
   python main.py
   ```

## Usage

### Basic Usage

1. **Start the Application**
   ```bash
   python main.py
   ```

2. **Activate Speech Recognition**
   - Hold the `Ctrl` key to start recording
   - Speak clearly into your microphone
   - Release `Ctrl` to stop recording

3. **Text Insertion**
   - Transcribed text is automatically inserted into the currently focused application
   - Use the system tray icon to access settings and controls

### System Tray Controls

- **Right-click** the system tray icon to access the menu
- **Start/Stop Recording**: Manual control of speech recognition
- **Settings**: Configure audio, speech, hotkeys, and system options
- **Test Text Insertion**: Verify text insertion functionality
- **Exit**: Close the application

### Configuration

The application uses a YAML configuration file (`config/settings.yaml`) with the following sections:

- **Audio**: Sample rate, chunk size, format, device selection
- **Speech**: Recognition engine, language, timeout settings
- **TTS**: Text-to-speech engine and voice settings
- **Hotkeys**: Keyboard shortcuts for activation/deactivation
- **System**: Text insertion method and confirmation settings
- **Logging**: Log levels and file rotation

## Configuration Examples

### Audio Settings
```yaml
audio:
  sample_rate: 16000
  chunk_size: 1024
  channels: 1
  format: "int16"
```

### Speech Recognition
```yaml
speech:
  engine: "whisper"
  language: "en-US"
  timeout: 5.0
  whisper:
    model: "base"
    device: "cpu"
```

### Hotkeys
```yaml
hotkeys:
  activate: ["ctrl"]
  deactivate: ["ctrl", "shift", "q"]
  pause: ["ctrl", "shift", "p"]
```

## Security Features

### **🔐 Application Security**
- **Input Validation**: All audio and text input is validated before processing
- **API Key Security**: API keys stored in environment variables, not in code
- **Permission Control**: Minimal required system permissions
- **Audit Logging**: Comprehensive logging of all actions
- **Rate Limiting**: Configurable request rate limiting for API calls

### **🛡️ System Security (Secure Environment)**
- **Dedicated User**: Application runs as `speechuser` with minimal privileges
- **Restricted Permissions**: Files and directories have restrictive permissions (750/640)
- **AppArmor Profile**: Linux security profile restricting application capabilities
- **Resource Limits**: CPU, memory, and file descriptor limits
- **Audit Logging**: System-level audit trails for security monitoring
- **Service Isolation**: Systemd service with security hardening options
- **Network Restrictions**: Limited network access for cloud services only

### **🔒 Security Best Practices**
- **Principle of Least Privilege**: Application only has access to required resources
- **Defense in Depth**: Multiple security layers (user, file, service, system)
- **Regular Updates**: Automated security updates and dependency management
- **Monitoring**: Comprehensive logging and audit trails
- **Incident Response**: Clear procedures for security incidents

## Troubleshooting

### Common Issues

1. **Audio Device Not Found**
   - Check microphone permissions
   - Verify audio device is not in use by other applications
   - Try different audio devices in settings

2. **Speech Recognition Not Working**
   - Ensure Whisper is properly installed
   - Check microphone input levels
   - Verify language settings match your speech

3. **Text Not Inserting**
   - Check text insertion method in settings
   - Verify target application accepts text input
   - Test with different insertion methods

4. **Hotkeys Not Responding**
   - Check for conflicts with other applications
   - Verify hotkey configuration in settings
   - Restart the application

### Debug Mode

Enable debug logging by modifying `config/settings.yaml`:

```yaml
logging:
  level: "DEBUG"
```

### Performance Optimization

- Use smaller Whisper models for faster processing
- Adjust audio chunk size based on your system
- Use GPU acceleration if available (CUDA)

## Secure Environment Architecture

### **🏗️ Security Design Principles**

The application follows the **Principle of Least Privilege** and **Defense in Depth**:

1. **User Level**: Dedicated `speechuser` with no shell access
2. **File Level**: Restrictive permissions (750/640) on all files
3. **Service Level**: Systemd service with security hardening
4. **System Level**: AppArmor profiles and audit logging

### **📁 Directory Structure (Secure Environment)**

```
/opt/speech-app/           # Application files (750 permissions)
├── src/                   # Source code
├── venv/                  # Python virtual environment
├── config/                # Configuration files (640 permissions)
├── start.sh               # Secure startup script
└── main.py                # Main application

/etc/speech-app/           # System configuration (640 permissions)
├── settings.yaml          # Main configuration
└── api_keys.env           # API keys (600 permissions)

/var/log/speech-app/       # Application logs (750 permissions)
└── *.log                  # Log files

/etc/systemd/system/       # Systemd service (644 permissions)
└── speech-app.service     # Service definition
```

### **🔐 Permission Matrix**

| Component | Owner | Group | Permissions | Purpose |
|-----------|-------|-------|-------------|---------|
| Application | speechuser | speechgroup | 750 | Code and runtime |
| Configuration | speechuser | speechgroup | 640 | Settings and keys |
| API Keys | speechuser | speechgroup | 600 | Sensitive data |
| Logs | speechuser | speechgroup | 750 | Audit trails |
| Service | root | root | 644 | System integration |

## Development

### Project Structure

```
speech-app/
├── src/
│   ├── core/           # Core services (audio, speech, event bus)
│   ├── ai/             # AI engines (Whisper, Azure, Google)
│   ├── integration/    # System integration (hotkeys, text insertion)
│   ├── ui/             # User interface (system tray, settings)
│   └── utils/          # Utilities (logging, configuration)
├── config/              # Configuration files
├── tests/               # Unit and integration tests
├── requirements.txt     # Python dependencies
└── main.py             # Application entry point
```

### Adding New Features

1. **New Speech Engine**: Implement in `src/ai/` and register in `SpeechService`
2. **New TTS Engine**: Add to `src/ai/tts_engines.py`
3. **New UI Component**: Create in `src/ui/` and integrate with main application
4. **New Integration**: Implement in `src/integration/` and register with event bus

### Testing

Run the test suite:

```bash
pytest tests/
```

### Code Style

The project uses:
- **Black** for code formatting
- **Flake8** for linting
- **Type hints** for better code documentation
- **Docstrings** for all public methods

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- **OpenAI Whisper** for speech recognition
- **PyQt6** for the user interface
- **PyAudio** for audio processing
- **PyAutoGUI** for system integration

## Support

For support and questions:
- Check the troubleshooting section
- Review the configuration examples
- Open an issue on GitHub
- Check the logs for detailed error information

## Roadmap

- [ ] Cloud-based speech recognition engines (Azure, Google)
- [ ] Advanced TTS engines (ElevenLabs, Azure)
- [ ] Voice activity detection
- [ ] Multi-language support
- [ ] Plugin system for custom engines
- [ ] Web interface for remote control
- [ ] Mobile companion app
- [ ] Integration with productivity tools
