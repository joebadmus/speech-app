#!/bin/bash
# Deployment script for Speech-to-Text Application
# This script copies the application files to the secure environment

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
APP_DIR="/opt/speech-app"
APP_USER="speechuser"
APP_GROUP="speechgroup"

echo -e "${BLUE}🚀 Deploying Speech-to-Text Application${NC}"
echo "=============================================="

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}❌ This script must be run as root (use sudo)${NC}"
   exit 1
fi

# Check if secure environment exists
if [[ ! -d "$APP_DIR" ]]; then
    echo -e "${RED}❌ Secure environment not found. Run setup_secure_env.sh first.${NC}"
    exit 1
fi

# Check if user exists
if ! id "$APP_USER" &>/dev/null; then
    echo -e "${RED}❌ User '$APP_USER' not found. Run setup_secure_env.sh first.${NC}"
    exit 1
fi

echo -e "${BLUE}📁 Copying application files...${NC}"

# Copy source code
cp -r src/ $APP_DIR/
cp main.py $APP_DIR/
cp requirements.txt $APP_DIR/
cp test_basic.py $APP_DIR/

# Copy configuration files
cp -r config/ $APP_DIR/

# Set proper ownership and permissions
echo -e "${BLUE}🔐 Setting file permissions...${NC}"
chown -R $APP_USER:$APP_GROUP $APP_DIR
chmod 750 $APP_DIR
chmod 640 $APP_DIR/config/*
chmod 600 $APP_DIR/config/api_keys.env 2>/dev/null || true

# Install Python dependencies
echo -e "${BLUE}📚 Installing Python dependencies...${NC}"
cd $APP_DIR
source venv/bin/activate
pip install -r requirements.txt
deactivate

echo -e "${GREEN}✅ Deployment completed successfully!${NC}"
echo ""
echo -e "${BLUE}📋 Next steps:${NC}"
echo "1. Configure the application:"
echo "   sudo nano $APP_DIR/config/settings.yaml"
echo "2. Add your API keys:"
echo "   sudo nano $APP_DIR/config/api_keys.env"
echo "3. Test the application:"
echo "   sudo -u $APP_USER $APP_DIR/test_basic.py"
echo "4. Start the application:"
echo "   sudo -u $APP_USER $APP_DIR/start.sh"
echo ""
echo -e "${BLUE}🚀 To start as a service (Linux):${NC}"
echo "   sudo systemctl start speech-app"
echo "   sudo systemctl status speech-app"
echo ""
echo -e "${BLUE}🔒 Security reminder:${NC}"
echo "- The application runs as user '$APP_USER' with minimal privileges"
echo "- All files are properly secured with restrictive permissions"
echo "- Logs are stored in $APP_DIR/logs/"
echo "- Configuration is in $APP_DIR/config/"
