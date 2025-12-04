#!/bin/bash

# Agentic Orchestration - Startup Script
# Starts all services using docker-compose

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  Agentic Orchestration Startup${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo -e "${YELLOW}Warning: .env file not found${NC}"
    echo -e "${YELLOW}Copying .env.example to .env...${NC}"
    cp .env.example .env
    echo -e "${YELLOW}Please edit .env and add your LLM API key, then run this script again.${NC}"
    exit 1
fi

# Start all services with docker-compose
echo -e "${YELLOW}Starting all services...${NC}"
docker-compose up --build -d

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}All services are starting!${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo -e "Available services:"
echo -e "  • Qdrant:          ${BLUE}http://localhost:6333${NC}"
echo -e "  • Mock Backend:    ${BLUE}http://localhost:8089${NC}"
echo -e "  • Agent Service:   ${BLUE}http://localhost:8081${NC}"
echo -e "  • Swagger UI:      ${BLUE}http://localhost:8081/docs${NC}"
echo ""
echo -e "View logs:"
echo -e "  ${YELLOW}docker-compose logs -f${NC}"
echo -e "  ${YELLOW}docker-compose logs -f agent-service${NC}"
echo ""
echo -e "Stop all services:"
echo -e "  ${YELLOW}./stop.sh${NC}"
echo ""
