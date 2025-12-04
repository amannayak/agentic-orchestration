#!/bin/bash

# Agentic Orchestration - Shutdown Script
# Stops all services using docker-compose

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  Agentic Orchestration Shutdown${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Parse arguments
REMOVE_VOLUMES=false
if [ "$1" == "--volumes" ] || [ "$1" == "-v" ]; then
    REMOVE_VOLUMES=true
fi

# Stop all services
echo -e "${YELLOW}Stopping all services...${NC}"

if [ "$REMOVE_VOLUMES" == true ]; then
    docker-compose down -v
    echo -e "${GREEN}✓ All services stopped and volumes removed${NC}"
else
    docker-compose down
    echo -e "${GREEN}✓ All services stopped${NC}"
fi

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}Shutdown complete${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

if [ "$REMOVE_VOLUMES" == false ]; then
    echo -e "${YELLOW}Note: Data volumes were preserved.${NC}"
    echo -e "To remove all data, run: ${BLUE}./stop.sh --volumes${NC}"
    echo ""
fi
