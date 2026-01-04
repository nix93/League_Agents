#!/bin/bash
# Run all tests for the MCP League System

echo "Running MCP League System Tests"
echo "================================"

# Get the base directory
BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Install dependencies if needed
if [ ! -d "$BASE_DIR/SHARED/league_sdk/league_sdk.egg-info" ]; then
    echo "Installing league_sdk..."
    cd "$BASE_DIR/SHARED/league_sdk"
    pip install -e . > /dev/null 2>&1
fi

# Run SDK tests
echo ""
echo "Running SDK Tests..."
echo "-------------------"
cd "$BASE_DIR/SHARED/league_sdk"
python -m pytest tests/ -v

# Run agent tests
echo ""
echo "Running Agent Tests..."
echo "---------------------"
cd "$BASE_DIR/agents/league_manager"
python -m pytest tests/ -v

cd "$BASE_DIR/agents/referee"
python -m pytest tests/ -v

cd "$BASE_DIR/agents/player"
python -m pytest tests/ -v

# Run integration tests
echo ""
echo "Running Integration Tests..."
echo "----------------------------"
cd "$BASE_DIR"
python -m pytest tests/integration/ -v

echo ""
echo "================================"
echo "All tests completed!"

