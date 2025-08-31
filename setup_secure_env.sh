#!/bin/bash
# Secure Environment Setup Script for Speech-to-Text Application
# This script creates a dedicated user and secure environment for running the application

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
APP_NAME="speech-app"
APP_USER="speechuser"
APP_GROUP="speechgroup"
APP_DIR="/opt/speech-app"
VENV_DIR="/opt/speech-app/venv"
LOG_DIR="/var/log/speech-app"
CONFIG_DIR="/etc/speech-app"
SERVICE_FILE="/etc/systemd/system/speech-app.service"

echo -e "${BLUE}🔒 Setting up secure environment for Speech-to-Text Application${NC}"
echo "================================================================"

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}❌ This script must be run as root (use sudo)${NC}"
   exit 1
fi

# Check OS
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    OS="linux"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    OS="macos"
else
    echo -e "${RED}❌ Unsupported operating system: $OSTYPE${NC}"
    exit 1
fi

echo -e "${BLUE}📋 Operating System: $OS${NC}"

# Create application group
echo -e "${BLUE}👥 Creating application group...${NC}"
if ! getent group $APP_GROUP >/dev/null 2>&1; then
    groupadd $APP_GROUP
    echo -e "${GREEN}✅ Group '$APP_GROUP' created${NC}"
else
    echo -e "${YELLOW}⚠️  Group '$APP_GROUP' already exists${NC}"
fi

# Create application user
echo -e "${BLUE}👤 Creating application user...${NC}"
if ! id "$APP_USER" &>/dev/null; then
    useradd -r -s /bin/false -g $APP_GROUP -d $APP_DIR $APP_USER
    echo -e "${GREEN}✅ User '$APP_USER' created${NC}"
else
    echo -e "${YELLOW}⚠️  User '$APP_USER' already exists${NC}"
fi

# Create application directories
echo -e "${BLUE}📁 Creating application directories...${NC}"
mkdir -p $APP_DIR
mkdir -p $LOG_DIR
mkdir -p $CONFIG_DIR
mkdir -p $APP_DIR/src
mkdir -p $APP_DIR/config

# Set proper ownership and permissions
echo -e "${BLUE}🔐 Setting directory permissions...${NC}"
chown -R $APP_USER:$APP_GROUP $APP_DIR
chown -R $APP_USER:$APP_GROUP $LOG_DIR
chown -R $APP_USER:$APP_GROUP $CONFIG_DIR

# Set restrictive permissions
chmod 750 $APP_DIR
chmod 750 $LOG_DIR
chmod 750 $CONFIG_DIR
chmod 640 $CONFIG_DIR/* 2>/dev/null || true

# Install system dependencies
echo -e "${BLUE}📦 Installing system dependencies...${NC}"
if [[ "$OS" == "linux" ]]; then
    # Detect package manager
    if command -v apt-get &> /dev/null; then
        # Ubuntu/Debian
        apt-get update
        apt-get install -y python3 python3-pip python3-venv python3-dev
        apt-get install -y portaudio19-dev python3-pyaudio
        apt-get install -y libasound2-dev
        apt-get install -y ffmpeg
    elif command -v yum &> /dev/null; then
        # CentOS/RHEL
        yum install -y python3 python3-pip python3-devel
        yum install -y portaudio-devel
        yum install -y alsa-lib-devel
        yum install -y ffmpeg
    elif command -v dnf &> /dev/null; then
        # Fedora
        dnf install -y python3 python3-pip python3-devel
        dnf install -y portaudio-devel
        dnf install -y alsa-lib-devel
        dnf install -y ffmpeg
    else
        echo -e "${YELLOW}⚠️  Unsupported package manager. Please install Python 3.8+, PyAudio, and FFmpeg manually.${NC}"
    fi
elif [[ "$OS" == "macos" ]]; then
    # macOS
    if command -v brew &> /dev/null; then
        brew install python@3.11 portaudio ffmpeg
    else
        echo -e "${YELLOW}⚠️  Homebrew not found. Please install Python 3.8+, PyAudio, and FFmpeg manually.${NC}"
    fi
fi

# Create Python virtual environment
echo -e "${BLUE}🐍 Creating Python virtual environment...${NC}"
if [[ "$OS" == "linux" ]]; then
    python3 -m venv $VENV_DIR
elif [[ "$OS" == "macos" ]]; then
    python3 -m venv $VENV_DIR
fi

# Set ownership of virtual environment
chown -R $APP_USER:$APP_GROUP $VENV_DIR

# Activate virtual environment and install Python packages
echo -e "${BLUE}📚 Installing Python dependencies...${NC}"
source $VENV_DIR/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install required packages
pip install -r $APP_DIR/requirements.txt

# Deactivate virtual environment
deactivate

# Create systemd service file (Linux only)
if [[ "$OS" == "linux" ]]; then
    echo -e "${BLUE}🚀 Creating systemd service...${NC}"
    cat > $SERVICE_FILE << EOF
[Unit]
Description=Speech-to-Text Application
After=network.target sound.target
Wants=sound.target

[Service]
Type=simple
User=$APP_USER
Group=$APP_GROUP
WorkingDirectory=$APP_DIR
Environment=PATH=$VENV_DIR/bin
ExecStart=$VENV_DIR/bin/python main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$LOG_DIR $CONFIG_DIR
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictRealtime=true
RestrictSUIDSGID=true

# Resource limits
LimitNOFILE=65536
LimitNPROC=1024

[Install]
WantedBy=multi-user.target
EOF

    # Set proper permissions for service file
    chmod 644 $SERVICE_FILE
    
    # Reload systemd and enable service
    systemctl daemon-reload
    systemctl enable speech-app.service
    
    echo -e "${GREEN}✅ Systemd service created and enabled${NC}"
fi

# Create startup script
echo -e "${BLUE}📜 Creating startup script...${NC}"
cat > $APP_DIR/start.sh << 'EOF'
#!/bin/bash
# Startup script for Speech-to-Text Application

set -e

# Configuration
APP_DIR="/opt/speech-app"
VENV_DIR="/opt/speech-app/venv"
LOG_DIR="/var/log/speech-app"
CONFIG_DIR="/etc/speech-app"

# Check if running as correct user
if [[ "$(whoami)" != "speechuser" ]]; then
    echo "This script must be run as 'speechuser'"
    echo "Use: sudo -u speechuser $0"
    exit 1
fi

# Activate virtual environment
source $VENV_DIR/bin/activate

# Set environment variables
export PYTHONPATH=$APP_DIR/src
export SPEECH_APP_CONFIG=$CONFIG_DIR/settings.yaml
export SPEECH_APP_LOGS=$LOG_DIR

# Create log directory if it doesn't exist
mkdir -p $LOG_DIR

# Start the application
cd $APP_DIR
exec python main.py
EOF

chmod +x $APP_DIR/start.sh
chown $APP_USER:$APP_GROUP $APP_DIR/start.sh

# Create configuration files
echo -e "${BLUE}⚙️  Setting up configuration files...${NC}"

# Copy configuration files
if [[ -f "$APP_DIR/config/settings.yaml" ]]; then
    cp $APP_DIR/config/settings.yaml $CONFIG_DIR/
    chown $APP_USER:$APP_GROUP $CONFIG_DIR/settings.yaml
    chmod 640 $CONFIG_DIR/settings.yaml
fi

# Create API keys file template
if [[ -f "$APP_DIR/config/api_keys.env.example" ]]; then
    cp $APP_DIR/config/api_keys.env.example $CONFIG_DIR/api_keys.env
    chown $APP_USER:$APP_GROUP $CONFIG_DIR/api_keys.env
    chmod 600 $CONFIG_DIR/api_keys.env
    echo -e "${YELLOW}⚠️  Please edit $CONFIG_DIR/api_keys.env with your actual API keys${NC}"
fi

# Set up log rotation
if [[ "$OS" == "linux" ]]; then
    echo -e "${BLUE}📋 Setting up log rotation...${NC}"
    cat > /etc/logrotate.d/speech-app << EOF
$LOG_DIR/*.log {
    daily
    missingok
    rotate 7
    compress
    delaycompress
    notifempty
    create 640 $APP_USER $APP_GROUP
    postrotate
        systemctl reload speech-app.service > /dev/null 2>&1 || true
    endscript
}
EOF
    chmod 644 /etc/logrotate.d/speech-app
fi

# Create security policy file
echo -e "${BLUE}🔒 Creating AppArmor profile (if available)...${NC}"
if command -v apparmor_parser &> /dev/null; then
    cat > /etc/apparmor.d/usr.bin.speech-app << EOF
#include <tunables/global>

/usr/bin/speech-app {
  #include <abstractions/base>
  #include <abstractions/python>
  
  # Application files
  $APP_DIR/** r,
  $VENV_DIR/** r,
  
  # Configuration
  $CONFIG_DIR/** r,
  
  # Logs
  $LOG_DIR/** rw,
  
  # Audio devices
  /dev/snd/** rw,
  /dev/dsp* rw,
  
  # System integration
  /dev/input/** r,
  /proc/*/fd/ r,
  
  # Network (if using cloud services)
  network inet tcp,
  network inet udp,
  
  # Deny dangerous operations
  deny /proc/sys/** w,
  deny /sys/** w,
  deny /dev/mem rw,
  deny /dev/kmem rw,
}
EOF

    # Load AppArmor profile
    apparmor_parser -r /etc/apparmor.d/usr.bin.speech-app
    echo -e "${GREEN}✅ AppArmor profile created and loaded${NC}"
else
    echo -e "${YELLOW}⚠️  AppArmor not available, skipping security profile${NC}"
fi

# Final security hardening
echo -e "${BLUE}🔐 Final security hardening...${NC}"

# Remove unnecessary capabilities
if command -v setcap &> /dev/null; then
    # Remove capabilities that aren't needed
    setcap -r $VENV_DIR/bin/python 2>/dev/null || true
fi

# Set up audit logging
if [[ "$OS" == "linux" ]]; then
    # Add audit rules for the application
    echo "-w $APP_DIR -p wa -k speech-app" >> /etc/audit/rules.d/speech-app.rules
    echo "-w $CONFIG_DIR -p wa -k speech-app" >> /etc/audit/rules.d/speech-app.rules
    echo "-w $LOG_DIR -p wa -k speech-app" >> /etc/audit/rules.d/speech-app.rules
    
    # Restart auditd if it's running
    systemctl restart auditd 2>/dev/null || true
fi

echo -e "${GREEN}🎉 Secure environment setup completed!${NC}"
echo ""
echo -e "${BLUE}📋 Next steps:${NC}"
echo "1. Edit configuration: sudo nano $CONFIG_DIR/settings.yaml"
echo "2. Add API keys: sudo nano $CONFIG_DIR/api_keys.env"
echo "3. Test the application: sudo -u $APP_USER $APP_DIR/start.sh"
echo ""
if [[ "$OS" == "linux" ]]; then
    echo -e "${BLUE}🚀 To start as a service:${NC}"
    echo "   sudo systemctl start speech-app"
    echo "   sudo systemctl status speech-app"
fi
echo ""
echo -e "${BLUE}🔒 Security features enabled:${NC}"
echo "✅ Dedicated user with minimal privileges"
echo "✅ Restricted file permissions"
echo "✅ AppArmor profile (if available)"
echo "✅ Audit logging"
echo "✅ Resource limits"
echo "✅ Systemd service with security options"
echo ""
echo -e "${YELLOW}⚠️  Remember to:${NC}"
echo "- Keep the system updated"
echo "- Monitor logs regularly"
echo "- Review security policies periodically"
echo "- Use strong API keys and rotate them regularly"
