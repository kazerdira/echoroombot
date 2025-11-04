#!/bin/bash

set -e

echo "================================"
echo "Echo Chamber Buster - Deployment"
echo "================================"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
   echo -e "${RED}Please do not run as root${NC}"
   exit 1
fi

# Check prerequisites
command -v docker >/dev/null 2>&1 || { echo -e "${RED}Docker is required but not installed. Aborting.${NC}" >&2; exit 1; }
command -v docker-compose >/dev/null 2>&1 || { echo -e "${RED}Docker Compose is required but not installed. Aborting.${NC}" >&2; exit 1; }

echo -e "${GREEN}✓ Prerequisites check passed${NC}"
echo ""

# Check for .env file
if [ ! -f .env ]; then
    echo -e "${YELLOW}⚠ .env file not found${NC}"
    echo "Creating from template..."
    cp .env.example .env
    echo -e "${YELLOW}Please edit .env file with your configuration before continuing.${NC}"
    echo "Required variables:"
    echo "  - TELEGRAM_BOT_TOKEN"
    echo "  - SECRET_KEY"
    echo "  - DB_PASSWORD"
    echo ""
    read -p "Press Enter after editing .env file..."
fi

# Validate required env variables
if ! grep -q "TELEGRAM_BOT_TOKEN=.*[^=]" .env; then
    echo -e "${RED}Error: TELEGRAM_BOT_TOKEN not set in .env${NC}"
    exit 1
fi

if ! grep -q "SECRET_KEY=.*[^=]" .env; then
    echo -e "${RED}Error: SECRET_KEY not set in .env${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Environment configuration valid${NC}"
echo ""

# Select deployment mode
echo "Select deployment mode:"
echo "1) Development (with hot reload)"
echo "2) Production"
echo "3) Production with monitoring (Prometheus + Grafana)"
read -p "Enter choice [1-3]: " mode

case $mode in
    1)
        echo "Starting in development mode..."
        docker-compose down
        docker-compose build
        docker-compose up
        ;;
    2)
        echo "Starting in production mode..."
        docker-compose down
        docker-compose build
        docker-compose up -d
        echo ""
        echo -e "${GREEN}✓ Services started${NC}"
        echo ""
        echo "Check status: docker-compose ps"
        echo "View logs: docker-compose logs -f bot"
        echo "Stop services: docker-compose down"
        ;;
    3)
        echo "Starting in production mode with monitoring..."
        docker-compose down
        docker-compose build
        docker-compose --profile monitoring up -d
        echo ""
        echo -e "${GREEN}✓ Services started with monitoring${NC}"
        echo ""
        echo "Access points:"
        echo "  - Bot: Check logs with 'docker-compose logs -f bot'"
        echo "  - Prometheus: http://localhost:9090"
        echo "  - Grafana: http://localhost:3000 (admin/admin)"
        echo ""
        echo "Stop services: docker-compose --profile monitoring down"
        ;;
    *)
        echo -e "${RED}Invalid choice${NC}"
        exit 1
        ;;
esac

# Wait for services to be healthy
if [ "$mode" != "1" ]; then
    echo ""
    echo "Waiting for services to be healthy..."
    sleep 5
    
    # Check if bot is running
    if docker-compose ps | grep -q "bot.*Up"; then
        echo -e "${GREEN}✓ Bot is running${NC}"
        
        # Initialize database if needed
        echo "Initializing database..."
        docker-compose exec -T bot python -c "from src.database.connection import init_database; init_database()" 2>/dev/null || true
        
        echo ""
        echo -e "${GREEN}Deployment complete!${NC}"
        echo ""
        echo "Next steps:"
        echo "1. Send /start to your bot on Telegram"
        echo "2. Monitor logs: docker-compose logs -f bot"
        echo "3. Check health: docker-compose ps"
    else
        echo -e "${RED}Error: Bot failed to start${NC}"
        echo "Check logs: docker-compose logs bot"
        exit 1
    fi
fi

echo ""
echo "================================"
echo "Deployment finished!"
echo "================================"
