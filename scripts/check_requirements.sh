#!/bin/bash
# Check if system meets requirements for MCP League System

echo "╔════════════════════════════════════════════════════════════════════════════════╗"
echo "║                                                                                ║"
echo "║                    MCP LEAGUE SYSTEM - REQUIREMENTS CHECK                      ║"
echo "║                                                                                ║"
echo "╚════════════════════════════════════════════════════════════════════════════════╝"
echo ""

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ALL_OK=true

# Auto-detect Python 3.10+ (tries multiple versions)
PYTHON=""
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
fi

# Check Python version
echo "Checking Python version..."
if [ -n "$PYTHON" ]; then
    PYTHON_VERSION=$($PYTHON -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    PYTHON_PATH=$(which $PYTHON)
    echo "  ✅ Python $PYTHON_VERSION found at $PYTHON_PATH"
    echo "     Using: $PYTHON"
else
    # Check if python3 exists but is too old
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
        echo "  ❌ Python 3.10+ required (found $PYTHON_VERSION at $(which python3))"
    else
        echo "  ❌ Python 3 not found"
    fi
    echo "     Install with: brew install python@3.11"
    echo "     Then use: python3.11 instead of python3"
    ALL_OK=false
fi
echo ""

# Check if league SDK is installed
echo "Checking League SDK installation..."
if [ -n "$PYTHON" ] && $PYTHON -c "import sys; sys.path.insert(0, '$BASE_DIR/SHARED'); import league_sdk; print('Version:', league_sdk.__version__)" 2>/dev/null; then
    echo "  ✅ League SDK installed"
elif [ -n "$PYTHON" ]; then
    echo "  ❌ League SDK not installed"
    echo "     Install with:"
    echo "       cd $BASE_DIR/SHARED/league_sdk"
    echo "       $PYTHON -m pip install -e ."
    ALL_OK=false
else
    echo "  ⚠️  Cannot check - Python 3.10+ not found"
fi
echo ""

# Check required dependencies
echo "Checking dependencies..."
DEPS_OK=true

if [ -n "$PYTHON" ]; then
    if $PYTHON -c "import flask" 2>/dev/null; then
        FLASK_VERSION=$($PYTHON -c "import flask; print(flask.__version__)" 2>/dev/null || echo "unknown")
        echo "  ✅ Flask $FLASK_VERSION"
    else
        echo "  ❌ Flask not installed"
        DEPS_OK=false
    fi

    if $PYTHON -c "import requests" 2>/dev/null; then
        REQUESTS_VERSION=$($PYTHON -c "import requests; print(requests.__version__)")
        echo "  ✅ Requests $REQUESTS_VERSION"
    else
        echo "  ❌ Requests not installed"
        DEPS_OK=false
    fi

    if $PYTHON -c "import pytest" 2>/dev/null; then
        PYTEST_VERSION=$($PYTHON -c "import pytest; print(pytest.__version__)")
        echo "  ✅ Pytest $PYTEST_VERSION"
    else
        echo "  ❌ Pytest not installed"
        DEPS_OK=false
    fi

    if ! $DEPS_OK; then
        echo ""
        echo "  Install missing dependencies with:"
        echo "    cd $BASE_DIR"
        echo "    $PYTHON -m pip install -r requirements.txt"
        ALL_OK=false
    fi
else
    echo "  ⚠️  Cannot check - Python 3.10+ not found"
fi
echo ""

# Check if ports are available
echo "Checking port availability..."
PORTS_OK=true

for port in 8000 8101 8102 8103 8104 8120; do
    if lsof -i :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        echo "  ⚠️  Port $port is already in use"
        PORTS_OK=false
    else
        echo "  ✅ Port $port is available"
    fi
done

if ! $PORTS_OK; then
    echo ""
    echo "  Some ports are in use. You may need to stop existing agents:"
    echo "    ./scripts/stop_all.sh"
    echo ""
    echo "  Or find and kill processes using these ports:"
    echo "    lsof -i :8000 -sTCP:LISTEN"
fi
echo ""

# Check directory structure
echo "Checking directory structure..."
DIRS_OK=true

for dir in "SHARED/config" "SHARED/data" "SHARED/logs" "SHARED/league_sdk" "agents/league_manager" "agents/referee" "agents/player"; do
    if [ -d "$BASE_DIR/$dir" ]; then
        echo "  ✅ $dir exists"
    else
        echo "  ❌ $dir missing"
        DIRS_OK=false
    fi
done

if ! $DIRS_OK; then
    ALL_OK=false
fi
echo ""

# Create missing data directories
echo "Checking/creating data directories..."
mkdir -p "$BASE_DIR/SHARED/data/leagues" 2>/dev/null && echo "  ✅ SHARED/data/leagues"
mkdir -p "$BASE_DIR/SHARED/data/matches" 2>/dev/null && echo "  ✅ SHARED/data/matches"
mkdir -p "$BASE_DIR/SHARED/data/players" 2>/dev/null && echo "  ✅ SHARED/data/players"
mkdir -p "$BASE_DIR/SHARED/logs/agents" 2>/dev/null && echo "  ✅ SHARED/logs/agents"
mkdir -p "$BASE_DIR/SHARED/logs/league" 2>/dev/null && echo "  ✅ SHARED/logs/league"
echo ""

# Final summary
echo "╔════════════════════════════════════════════════════════════════════════════════╗"
echo "║                              SUMMARY                                           ║"
echo "╚════════════════════════════════════════════════════════════════════════════════╝"
echo ""

if $ALL_OK; then
    echo "✅ All requirements met!"
    echo ""
    echo "You're ready to start the system:"
    echo "  ./scripts/start_all.sh"
    echo ""
    echo "To run tests:"
    echo "  ./RUN_UNIT_TESTS.sh"
    echo ""
    exit 0
else
    echo "❌ Some requirements are not met."
    echo ""
    echo "Please follow the instructions above to fix the issues."
    echo ""
    if [ -n "$PYTHON" ]; then
        echo "Quick setup (using detected $PYTHON):"
        echo "  cd $BASE_DIR/SHARED/league_sdk"
        echo "  $PYTHON -m pip install -e ."
        echo "  cd $BASE_DIR"
        echo "  $PYTHON -m pip install -r requirements.txt"
    else
        echo "Quick setup (after installing Python 3.10+):"
        echo "  cd $BASE_DIR/SHARED/league_sdk"
        echo "  python3.11 -m pip install -e ."
        echo "  cd $BASE_DIR"
        echo "  python3.11 -m pip install -r requirements.txt"
    fi
    echo ""
    exit 1
fi

