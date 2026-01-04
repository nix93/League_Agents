#!/bin/bash
# Start all agents for the MCP League System

echo "Starting MCP League System..."
echo "=============================="

# Get the base directory
BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Auto-detect Python 3.10+ (tries multiple versions)
if command -v python3.13 &> /dev/null && python3.13 -c "import sys; exit(0 if sys.version_info >= (3,10) else 1)" 2>/dev/null; then
    PYTHON=python3.13
elif command -v python3.12 &> /dev/null && python3.12 -c "import sys; exit(0 if sys.version_info >= (3,10) else 1)" 2>/dev/null; then
    PYTHON=python3.12
elif command -v python3.11 &> /dev/null && python3.11 -c "import sys; exit(0 if sys.version_info >= (3,10) else 1)" 2>/dev/null; then
    PYTHON=python3.11
elif command -v python3.10 &> /dev/null && python3.10 -c "import sys; exit(0 if sys.version_info >= (3,10) else 1)" 2>/dev/null; then
    PYTHON=python3.10
elif command -v python3 &> /dev/null && python3 -c "import sys; exit(0 if sys.version_info >= (3,10) else 1)" 2>/dev/null; then
    PYTHON=python3
else
    echo "❌ ERROR: Python 3.10+ not found!"
    echo ""
    echo "This system requires Python 3.10 or higher."
    echo "Please install Python 3.10+ and try again."
    echo ""
    echo "On macOS with Homebrew:"
    echo "  brew install python@3.11"
    echo ""
    exit 1
fi

echo "Using Python: $PYTHON ($($PYTHON --version 2>&1))"
echo ""

# Set up PYTHONPATH for imports
export PYTHONPATH="$BASE_DIR:$PYTHONPATH"

# Start League Manager
echo "Starting League Manager on port 8000..."
cd "$BASE_DIR/agents/league_manager"
$PYTHON main.py > /dev/null 2>&1 &
LEAGUE_MANAGER_PID=$!
echo "League Manager started (PID: $LEAGUE_MANAGER_PID)"

sleep 2

# Start Referee
echo "Starting Referee REF01 on port 8120..."
cd "$BASE_DIR/agents/referee"
$PYTHON main.py --referee-id REF01 --port 8120 > /dev/null 2>&1 &
REFEREE_PID=$!
echo "Referee started (PID: $REFEREE_PID)"

sleep 1

# Start Players
echo "Starting Player P01 on port 8101..."
cd "$BASE_DIR/agents/player"
$PYTHON main.py --player-id P01 --port 8101 > /dev/null 2>&1 &
P01_PID=$!
echo "Player P01 started (PID: $P01_PID)"

echo "Starting Player P02 on port 8102..."
$PYTHON main.py --player-id P02 --port 8102 > /dev/null 2>&1 &
P02_PID=$!
echo "Player P02 started (PID: $P02_PID)"

echo "Starting Player P03 on port 8103..."
$PYTHON main.py --player-id P03 --port 8103 > /dev/null 2>&1 &
P03_PID=$!
echo "Player P03 started (PID: $P03_PID)"

echo "Starting Player P04 on port 8104..."
$PYTHON main.py --player-id P04 --port 8104 > /dev/null 2>&1 &
P04_PID=$!
echo "Player P04 started (PID: $P04_PID)"

echo ""
echo "=============================="
echo "All agents started successfully!"
echo ""
echo "League Manager: http://localhost:8000/mcp"
echo "Referee REF01:  http://localhost:8120/mcp"
echo "Player P01:     http://localhost:8101/mcp"
echo "Player P02:     http://localhost:8102/mcp"
echo "Player P03:     http://localhost:8103/mcp"
echo "Player P04:     http://localhost:8104/mcp"
echo ""
echo "To stop all agents, run: ./scripts/stop_all.sh"
echo "=============================="

# Save PIDs to file for stop script
echo "$LEAGUE_MANAGER_PID $REFEREE_PID $P01_PID $P02_PID $P03_PID $P04_PID" > "$BASE_DIR/scripts/.pids"

