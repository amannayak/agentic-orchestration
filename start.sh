#!/bin/bash

# Agentic Orchestration - Startup Script
# This script starts all required services for the agentic orchestration system

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  Agentic Orchestration Startup${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo -e "${RED}Error: .env file not found${NC}"
    echo -e "${YELLOW}Please copy .env.example to .env and configure your API keys${NC}"
    exit 1
fi

# Step 1: Start Qdrant database
echo -e "${YELLOW}[1/4] Starting Qdrant database...${NC}"
docker-compose up -d qdrant
sleep 3
echo -e "${GREEN}✓ Qdrant started${NC}"
echo ""

# Step 2: Build Docker images
echo -e "${YELLOW}[2/4] Building Docker images...${NC}"
echo -e "  Building mock-backend..."
docker build -f mockBackend.Dockerfile -t mock-backend:latest . > /dev/null 2>&1
echo -e "${GREEN}  ✓ mock-backend built${NC}"

echo -e "  Building agentic-orchestration..."
docker build -f agent.Dockerfile -t agentic-orchestration:latest . > /dev/null 2>&1
echo -e "${GREEN}  ✓ agentic-orchestration built${NC}"
echo ""

# Step 3: Start mock backend
echo -e "${YELLOW}[3/4] Starting mock backend...${NC}"
docker run -d --name mock-backend \
    -p 8089:8080 \
    --restart unless-stopped \
    mock-backend:latest > /dev/null
sleep 2
echo -e "${GREEN}✓ Mock backend started on http://localhost:8089${NC}"
echo ""

# Step 4: Start agent service
echo -e "${YELLOW}[4/4] Starting agent service...${NC}"
docker run -d --name agentic-orchestration \
    --env-file .env \
    -p 8081:8081 \
    --restart unless-stopped \
    agentic-orchestration:latest > /dev/null
sleep 3
echo -e "${GREEN}✓ Agent service started on http://localhost:8081${NC}"
echo ""

# Wait for health checks
echo -e "${YELLOW}Waiting for services to be healthy...${NC}"
sleep 5

# Check health endpoints
echo -e "  Checking mock backend..."
if curl -f http://localhost:8089/ > /dev/null 2>&1; then
    echo -e "${GREEN}  ✓ Mock backend is healthy${NC}"
else
    echo -e "${RED}  ✗ Mock backend health check failed${NC}"
fi

echo -e "  Checking agent service..."
if curl -f http://localhost:8081/health > /dev/null 2>&1; then
    echo -e "${GREEN}  ✓ Agent service is healthy${NC}"
else
    echo -e "${RED}  ✗ Agent service health check failed${NC}"
fi

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}All services are running!${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo -e "Available services:"
echo -e "  • Qdrant:          ${BLUE}http://localhost:6333${NC}"
echo -e "  • Mock Backend:    ${BLUE}http://localhost:8089${NC}"
echo -e "  • Agent Service:   ${BLUE}http://localhost:8081${NC}"
echo -e "  • Swagger UI:      ${BLUE}http://localhost:8081/docs${NC}"
echo ""
echo -e "View logs:"
echo -e "  ${YELLOW}docker logs -f agentic-orchestration${NC}"
echo ""
echo -e "Stop all services:"
echo -e "  ${YELLOW}./stop.sh${NC}"
echo ""
