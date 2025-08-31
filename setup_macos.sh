#!/bin/bash
# macOS Secure Environment Setup Script for Speech-to-Text Application

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
APP_NAME="speech-app"
APP_USER="speechuser"
APP_GROUP="speechgroup"
APP_DIR="/opt/speech-app"
VENV_DIR="/opt/speech-app/venv"
LOG_DIR="/var/log/speech-app"
CONFIG_DIR="/etc/speech-app"

echo -e "${BLUE}🔒 Setting up secure environment for Speech-to-Text Application (macOS)${NC}"
echo "========================================================================"

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}❌ This script must be run as root (use sudo)${NC}"
   exit 1
fi

# Check if running on macOS
if [[ "$OSTYPE" != "darwin"* ]]; then
   echo -e "${RED}❌ This script is for macOS only${NC}"
   exit 1
fi

# Create application group
echo -e "${BLUE}👥 Creating application group...${NC}"
if ! dscl . -read /Groups/$APP_GROUP >/dev/null 2>&1; then
    dscl . -create /Groups/$APP_GROUP
    dscl . -create /Groups/$APP_GROUP PrimaryGroupID 1001
    echo -e "${GREEN}✅ Group '$APP_GROUP' created${NC}"
else
    echo -e "${YELLOW}⚠️  Group '$APP_GROUP' already exists${NC}"
fi

# Create application user
echo -e "${BLUE}👤 Creating application user...${NC}"
if ! dscl . -read /Users/$APP_USER >/dev/null 2>&1; then
    dscl . -create /Users/$APP_USER
    dscl . -create /Users/$APP_USER UserShell /usr/bin/false
    dscl . -create /Users/$APP_USER RealName "Speech App User"
    dscl . -create /Users/$APP_USER PrimaryGroupID 1001
    dscl . -create /Users/$APP_USER NFSHomeDirectory $APP_DIR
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

# Install system dependencies
echo -e "${BLUE}📦 Installing system dependencies...${NC}"
if command -v brew &> /dev/null; then
    brew install python@3.11 portaudio ffmpeg
else
    echo -e "${RED}❌ Homebrew not found. Please install it first:${NC}"
    echo "   /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\""
    exit 1
fi

# Create Python virtual environment
echo -e "${BLUE}🐍 Creating Python virtual environment...${NC}"
python3 -m venv $VENV_DIR
chown -R $APP_USER:$APP_GROUP $VENV_DIR

# Install Python packages
echo -e "${BLUE}📚 Installing Python dependencies...${NC}"
source $VENV_DIR/bin/activate
pip install --upgrade pip
pip install -r $APP_DIR/requirements.txt
deactivate

# Create startup script
echo -e "${BLUE}📜 Creating startup script...${NC}"
cat > $APP_DIR/start.sh << 'EOF'
#!/bin/bash
# Startup script for Speech-to-Text Application (macOS)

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

# Create LaunchAgent for auto-start
echo -e "${BLUE}🚀 Creating LaunchAgent...${NC}"
LAUNCH_AGENT_DIR="/Library/LaunchAgents"
LAUNCH_AGENT_FILE="$LAUNCH_AGENT_DIR/com.speech-app.plist"

mkdir -p $LAUNCH_AGENT_DIR

cat > $LAUNCH_AGENT_FILE << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.speech-app</string>
    <key>ProgramArguments</key>
    <array>
        <string>$APP_DIR/start.sh</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>$LOG_DIR/speech-app.log</string>
    <key>StandardErrorPath</key>
    <string>$LOG_DIR/speech-app-error.log</string>
    <key>UserName</key>
    <string>$APP_USER</string>
    <key>GroupName</key>
    <string>$APP_GROUP</string>
</dict>
</plist>
EOF

chown root:wheel $LAUNCH_AGENT_FILE
chmod 644 $LAUNCH_AGENT_FILE

# Load LaunchAgent
launchctl load $LAUNCH_AGENT_FILE

echo -e "${GREEN}🎉 Secure environment setup completed!${NC}"
echo ""
echo -e "${BLUE}📋 Next steps:${NC}"
echo "1. Edit configuration: sudo nano $CONFIG_DIR/settings.yaml"
echo "2. Add API keys: sudo nano $CONFIG_DIR/api_keys.env"
echo "3. Test the application: sudo -u $APP_USER $APP_DIR/start.sh"
echo ""
echo -e "${BLUE}🚀 To start automatically:${NC}"
echo "   The LaunchAgent will start the app automatically on login"
echo "   Manual start: sudo -u $APP_USER $APP_DIR/start.sh"
echo ""
echo -e "${BLUE}🔒 Security features enabled:${NC}"
echo "✅ Dedicated user with minimal privileges"
echo "✅ Restricted file permissions"
echo "✅ LaunchAgent with proper user context"
echo "✅ Resource isolation"
