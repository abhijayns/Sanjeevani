#!/bin/bash
# ============================================================
# Sanjeevani — One-command startup script
# Usage: ./start.sh
# ============================================================

set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

BACKEND_PID=""
FRONTEND_PID=""

# Colors
GREEN='\033[0;32m'
TEAL='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
DIM='\033[2m'
NC='\033[0m'

echo ""
echo -e "${TEAL}🏥 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${TEAL}   Sanjeevani — Health Triage Assistant${NC}"
echo -e "${TEAL}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# -----------------------------------------------------------
# Cleanup on exit: kill background processes
# -----------------------------------------------------------
cleanup() {
    echo ""
    echo -e "${YELLOW}🛑 Shutting down Sanjeevani...${NC}"
    if [ -n "$BACKEND_PID" ] && kill -0 $BACKEND_PID 2>/dev/null; then
        kill $BACKEND_PID 2>/dev/null
        wait $BACKEND_PID 2>/dev/null
        echo -e "   ${DIM}Backend stopped.${NC}"
    fi
    if [ -n "$FRONTEND_PID" ] && kill -0 $FRONTEND_PID 2>/dev/null; then
        kill $FRONTEND_PID 2>/dev/null
        wait $FRONTEND_PID 2>/dev/null
        echo -e "   ${DIM}Frontend stopped.${NC}"
    fi
    echo -e "${GREEN}✅ Sanjeevani stopped. Stay healthy!${NC}"
    exit 0
}
trap cleanup SIGINT SIGTERM EXIT

# -----------------------------------------------------------
# Helper: check if a port is in use
# -----------------------------------------------------------
check_port() {
    local port=$1
    local name=$2
    if lsof -iTCP:$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        echo -e "${RED}❌ Port $port is already in use (needed for $name).${NC}"
        echo -e "   ${DIM}Kill the process using: lsof -ti:$port | xargs kill -9${NC}"
        exit 1
    fi
}

# -----------------------------------------------------------
# 0. Pre-flight checks
# -----------------------------------------------------------
echo -e "${DIM}Running pre-flight checks...${NC}"

# Check required tools
for cmd in python3 node npm; do
    if ! command -v $cmd &>/dev/null; then
        echo -e "${RED}❌ '$cmd' is not installed. Please install it first.${NC}"
        exit 1
    fi
done

# Check ports
check_port 8080 "Backend"
check_port 5173 "Frontend"

# Check .env
if [ ! -f "$BACKEND_DIR/.env" ]; then
    echo -e "${RED}❌ Missing backend/.env file.${NC}"
    echo -e "   Copy .env.example and add your API key:"
    echo -e "   ${TEAL}cp backend/.env.example backend/.env${NC}"
    exit 1
fi

# Check if API key is actually set (not the placeholder)
if grep -q "your_api_key_here" "$BACKEND_DIR/.env" 2>/dev/null; then
    echo -e "${YELLOW}⚠️  API key in backend/.env is still the placeholder.${NC}"
    echo -e "   ${DIM}Edit backend/.env and set your real GEMINI_API_KEY.${NC}"
    echo -e "   ${DIM}Continuing anyway (fallback mode will be used)...${NC}"
    echo ""
fi

echo -e "${GREEN}✅ Pre-flight checks passed${NC}"

# -----------------------------------------------------------
# 1. Backend setup
# -----------------------------------------------------------
echo ""
echo -e "${TEAL}📦 Setting up backend...${NC}"

cd "$BACKEND_DIR"

# Create venv if it doesn't exist
if [ ! -d "venv" ]; then
    echo -e "   ${DIM}Creating Python virtual environment...${NC}"
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install deps
echo -e "   ${DIM}Installing Python dependencies...${NC}"
if ! pip install -r requirements.txt -q 2>&1; then
    echo -e "${RED}❌ Failed to install Python dependencies.${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Backend ready${NC}"

# -----------------------------------------------------------
# 2. Frontend setup
# -----------------------------------------------------------
echo -e "${TEAL}📦 Setting up frontend...${NC}"

cd "$FRONTEND_DIR"

# Install node_modules if needed
if [ ! -d "node_modules" ]; then
    echo -e "   ${DIM}Installing npm dependencies...${NC}"
    if ! npm install 2>&1 | tail -3; then
        echo -e "${RED}❌ Failed to install npm dependencies.${NC}"
        exit 1
    fi
fi

echo -e "${GREEN}✅ Frontend ready${NC}"

# -----------------------------------------------------------
# 3. Start backend (background)
# -----------------------------------------------------------
echo ""
echo -e "${TEAL}🚀 Starting backend on http://localhost:8080 ...${NC}"

cd "$BACKEND_DIR"
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8080 --reload &
BACKEND_PID=$!

# Wait for backend to be ready (max 20 seconds)
echo -n "   Waiting for backend"
BACKEND_READY=false
for i in $(seq 1 20); do
    if ! kill -0 $BACKEND_PID 2>/dev/null; then
        echo ""
        echo -e "${RED}❌ Backend process died. Check for errors above.${NC}"
        exit 1
    fi
    if curl -s http://localhost:8080/health > /dev/null 2>&1; then
        echo ""
        echo -e "${GREEN}✅ Backend running${NC}"
        BACKEND_READY=true
        break
    fi
    echo -n "."
    sleep 1
done

if [ "$BACKEND_READY" = false ]; then
    echo ""
    echo -e "${YELLOW}⚠️  Backend didn't respond to health check in 20s, but process is running.${NC}"
    echo -e "   ${DIM}It may still be starting up. Continuing...${NC}"
fi

# -----------------------------------------------------------
# 4. Start frontend (background)
# -----------------------------------------------------------
echo -e "${TEAL}🚀 Starting frontend on http://localhost:5173 ...${NC}"

cd "$FRONTEND_DIR"
npm run dev -- --host &
FRONTEND_PID=$!

sleep 2

# Verify frontend is running
if ! kill -0 $FRONTEND_PID 2>/dev/null; then
    echo -e "${RED}❌ Frontend process died. Check for errors above.${NC}"
    exit 1
fi

# -----------------------------------------------------------
# 5. Ready!
# -----------------------------------------------------------
echo ""
echo -e "${TEAL}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}🏥 Sanjeevani is running!${NC}"
echo ""
echo -e "   Frontend:  ${TEAL}http://localhost:5173${NC}"
echo -e "   Backend:   ${TEAL}http://localhost:8080${NC}"
echo -e "   API Docs:  ${TEAL}http://localhost:8080/docs${NC}"
echo ""
echo -e "   Press ${YELLOW}Ctrl+C${NC} to stop everything."
echo -e "${TEAL}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Keep script alive, wait for either process
wait
