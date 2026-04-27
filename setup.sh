#!/bin/bash
# Article Generator Setup Script

set -e

echo "========================================"
echo "  Article Generator - Setup"
echo "========================================"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Check if running as sysadmin
if [ "$USER" != "sysadmin" ]; then
    echo -e "${RED}Please run this script as sysadmin user${NC}"
    exit 1
fi

cd /home/sysadmin/article-generator

# Create virtual environment
echo -e "${YELLOW}Creating Python virtual environment...${NC}"
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo -e "${YELLOW}Installing dependencies...${NC}"
pip install --upgrade pip
pip install -r requirements.txt

# Create directories
echo -e "${YELLOW}Creating directories...${NC}"
mkdir -p logs data

# Set permissions for uploads directory
echo -e "${YELLOW}Setting up uploads directory...${NC}"
sudo mkdir -p /var/www/antoniopedoto.it/frontend/PersonalPortfolio/uploads/articles
sudo chown -R www-data:www-data /var/www/antoniopedoto.it/frontend/PersonalPortfolio/uploads/articles
sudo chmod -R 775 /var/www/antoniopedoto.it/frontend/PersonalPortfolio/uploads/articles
sudo usermod -a -G www-data sysadmin

# Install systemd service
echo -e "${YELLOW}Installing systemd service...${NC}"
sudo cp article-generator.service /etc/systemd/system/
sudo systemctl daemon-reload

echo ""
echo -e "${GREEN}========================================"
echo "  Setup Complete!"
echo "========================================${NC}"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your SMTP credentials for email notifications"
echo "   nano /home/sysadmin/article-generator/.env"
echo ""
echo "2. Test the service:"
echo "   ./venv/bin/python main.py --mode single"
echo ""
echo "3. Start the service:"
echo "   sudo systemctl start article-generator"
echo "   sudo systemctl enable article-generator"
echo ""
echo "4. Check status:"
echo "   sudo systemctl status article-generator"
echo "   tail -f logs/article_generator.log"
echo ""
echo "5. Change article interval (default: 1 hour):"
echo "   Edit ARTICLE_INTERVAL_HOURS in .env file"
echo ""
