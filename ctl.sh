#!/bin/bash
# Article Generator Control Script

SERVICE_NAME="article-generator"
SCRIPT_DIR="/home/sysadmin/article-generator"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

show_status() {
    echo -e "${BLUE}=== Service Status ===${NC}"
    sudo systemctl status $SERVICE_NAME --no-pager 2>/dev/null || echo "Service not installed"
    echo ""

    echo -e "${BLUE}=== Recent Logs ===${NC}"
    tail -20 $SCRIPT_DIR/logs/article_generator.log 2>/dev/null || echo "No logs yet"
    echo ""

    echo -e "${BLUE}=== Progress ===${NC}"
    cat $SCRIPT_DIR/data/progress.json 2>/dev/null || echo "No progress data"
    echo ""

    echo -e "${BLUE}=== News Queue ===${NC}"
    if [ -f "$SCRIPT_DIR/data/news_queue.json" ]; then
        QUEUE_SIZE=$(cat $SCRIPT_DIR/data/news_queue.json | python3 -c "import sys,json; print(len(json.load(sys.stdin)))" 2>/dev/null || echo "0")
        echo "Items in queue: $QUEUE_SIZE"
    else
        echo "No queue data"
    fi
}

case "$1" in
    start)
        echo -e "${GREEN}Starting Article Generator...${NC}"
        sudo systemctl start $SERVICE_NAME
        sleep 2
        show_status
        ;;
    stop)
        echo -e "${YELLOW}Stopping Article Generator...${NC}"
        sudo systemctl stop $SERVICE_NAME
        ;;
    restart)
        echo -e "${YELLOW}Restarting Article Generator...${NC}"
        sudo systemctl restart $SERVICE_NAME
        sleep 2
        show_status
        ;;
    status)
        show_status
        ;;
    logs)
        echo -e "${BLUE}=== Live Logs (Ctrl+C to exit) ===${NC}"
        tail -f $SCRIPT_DIR/logs/article_generator.log
        ;;
    run-single)
        echo -e "${GREEN}Running single article generation...${NC}"
        cd $SCRIPT_DIR
        ./venv/bin/python main.py --mode single
        ;;
    generate)
        cd $SCRIPT_DIR
        if [ -z "$2" ]; then
            # Interactive mode
            ./venv/bin/python main.py --mode topic
        else
            # Topic provided as argument
            shift
            TOPIC="$*"
            echo -e "${GREEN}Generating article for: $TOPIC${NC}"
            ./venv/bin/python main.py --mode topic --topic "$TOPIC"
        fi
        ;;
    test-news)
        echo -e "${GREEN}Testing news fetcher...${NC}"
        cd $SCRIPT_DIR
        ./venv/bin/python main.py --mode test-news
        ;;
    test-social)
        echo -e "${GREEN}Testing social media connections...${NC}"
        cd $SCRIPT_DIR
        ./venv/bin/python social_poster.py
        ;;
    social-status)
        echo -e "${BLUE}=== Social Media Configuration ===${NC}"
        cd $SCRIPT_DIR
        ./venv/bin/python -c "
from social_poster import SocialMediaManager
import asyncio

async def check():
    manager = SocialMediaManager()
    configured = manager.get_configured_platforms()
    print(f'Configured platforms: {len(configured)}')
    for p in configured:
        print(f'  - {p}')
    if not configured:
        print('  No platforms configured. Edit .env to add credentials.')

asyncio.run(check())
"
        ;;
    set-interval)
        if [ -z "$2" ]; then
            echo -e "${RED}Usage: $0 set-interval <hours>${NC}"
            echo "Example: $0 set-interval 2"
            exit 1
        fi
        sed -i "s/ARTICLE_INTERVAL_HOURS=.*/ARTICLE_INTERVAL_HOURS=$2/" $SCRIPT_DIR/.env
        echo -e "${GREEN}Interval set to $2 hours. Restart service to apply.${NC}"
        ;;
    enable)
        echo -e "${GREEN}Enabling Article Generator service...${NC}"
        sudo systemctl enable $SERVICE_NAME
        ;;
    disable)
        echo -e "${YELLOW}Disabling Article Generator service...${NC}"
        sudo systemctl disable $SERVICE_NAME
        ;;
    *)
        echo "Article Generator Control"
        echo ""
        echo "Usage: $0 {command}"
        echo ""
        echo "Commands:"
        echo "  start              Start the service"
        echo "  stop               Stop the service"
        echo "  restart            Restart the service"
        echo "  status             Show service status and info"
        echo "  logs               Follow live logs"
        echo "  run-single         Generate a single article from news"
        echo "  generate [topic]   Generate article from custom topic"
        echo "  test-news          Test news fetcher"
        echo "  test-social        Test social media connections"
        echo "  social-status      Show configured social platforms"
        echo "  set-interval N     Set article interval (hours)"
        echo "  enable             Enable service on boot"
        echo "  disable            Disable service on boot"
        echo ""
        echo "Examples:"
        echo "  $0 generate"
        echo "  $0 generate Le novità di Python 3.13"
        echo "  $0 generate \"Intelligenza artificiale nel 2026\""
        echo ""
        exit 1
        ;;
esac
