#!/bin/bash

# Agentic Orchestration - Shutdown Script
# This script stops all services

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  Agentic Orchestration Shutdown${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Parse arguments
REMOVE_VOLUMES=false
if [ "$1" == "--volumes" ]; then
    REMOVE_VOLUMES=true
fi

# Stop containers
echo -e "${YELLOW}Stopping containers...${NC}"
docker stop agentic-orchestration 2>/dev/null || true
docker stop mock-backend 2>/dev/null || true
docker-compose stop qdrant 2>/dev/null || true
echo -e "${GREEN}✓ Containers stopped${NC}"
echo ""

# Remove containers
echo -e "${YELLOW}Removing containers...${NC}"
docker rm agentic-orchestration 2>/dev/null || true
docker rm mock-backend 2>/dev/null || true
echo -e "${GREEN}✓ Containers removed${NC}"
echo ""

# Stop Qdrant via docker-compose
echo -e "${YELLOW}Stopping Qdrant...${NC}"
docker-compose down
echo -e "${GREEN}✓ Qdrant stopped${NC}"
echo ""

# Remove volumes if requested
if [ "$REMOVE_VOLUMES" == true ]; then
    echo -e "${YELLOW}Removing volumes...${NC}"
    docker-compose down -v
    echo -e "${GREEN}✓ Volumes removed${NC}"
    echo ""
fi

echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}All services stopped${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

if [ "$REMOVE_VOLUMES" == false ]; then
    echo -e "${YELLOW}Note: Data volumes were preserved.${NC}"
    echo -e "To remove all data, run: ${BLUE}./stop.sh --volumes${NC}"
    echo ""
fi
