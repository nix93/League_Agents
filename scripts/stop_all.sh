#!/bin/bash
# Stop all MCP League System agents

echo "Stopping MCP League System..."

# Get the base directory
BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Try to read PIDs from file
if [ -f "$BASE_DIR/scripts/.pids" ]; then
    PIDS=$(cat "$BASE_DIR/scripts/.pids")
    for PID in $PIDS; do
        if ps -p $PID > /dev/null 2>&1; then
            echo "Killing process $PID..."
            kill $PID 2>/dev/null
        fi
    done
    rm "$BASE_DIR/scripts/.pids"
fi

# Fallback: kill by pattern
echo "Checking for remaining Python agents..."
pkill -f "agents/league_manager/main.py" 2>/dev/null
pkill -f "agents/referee/main.py" 2>/dev/null
pkill -f "agents/player/main.py" 2>/dev/null

# Final fallback: kill by port (catches orphaned processes)
echo "Checking for orphaned processes on ports..."
PORTS_CLEANED=0
for port in 8000 8101 8102 8103 8104 8120; do
    PID=$(lsof -ti:$port 2>/dev/null)
    if [ -n "$PID" ]; then
        echo "  Killing orphaned process on port $port (PID: $PID)"
        kill -9 $PID 2>/dev/null
        PORTS_CLEANED=1
    fi
done

if [ $PORTS_CLEANED -eq 0 ]; then
    echo "  No orphaned processes found."
fi

echo "All agents stopped."

