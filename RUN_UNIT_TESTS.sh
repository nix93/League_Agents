#!/bin/bash
# Unit Test Runner - Runs ONLY unit tests (no integration/E2E)
# These tests do NOT require running agents

set -e  # Exit on error

echo "╔════════════════════════════════════════════════════════════════════════════════╗"
echo "║                                                                                ║"
echo "║                         MCP LEAGUE SYSTEM - UNIT TESTS ONLY                   ║"
echo "║                                                                                ║"
echo "╚════════════════════════════════════════════════════════════════════════════════╝"
echo ""

cd "$(dirname "$0")"
BASE_DIR="$(pwd)"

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

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Track test results
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# Function to run tests and capture results
run_test_suite() {
    local suite_name=$1
    local test_path=$2
    
    echo ""
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BLUE}▶ Running: $suite_name${NC}"
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    
    if $PYTHON -m pytest "$test_path" -v --tb=short 2>&1; then
        echo -e "${GREEN}✅ $suite_name: PASSED${NC}"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        echo -e "${RED}❌ $suite_name: FAILED${NC}"
        FAILED_TESTS=$((FAILED_TESTS + 1))
    fi
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
}

echo ""
echo -e "${YELLOW}╔════════════════════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${YELLOW}║                          UNIT TESTS                                            ║${NC}"
echo -e "${YELLOW}╚════════════════════════════════════════════════════════════════════════════════╝${NC}"

# SDK Unit Tests
run_test_suite "League SDK Tests" "SHARED/league_sdk/tests/"

# League Manager Unit Tests
run_test_suite "League Manager Tests" "agents/league_manager/tests/"

# Referee Unit Tests
run_test_suite "Referee Tests" "agents/referee/tests/"

# Player Unit Tests
run_test_suite "Player Tests" "agents/player/tests/"

# Summary
echo ""
echo "╔════════════════════════════════════════════════════════════════════════════════╗"
echo "║                                                                                ║"
echo "║                              TEST SUMMARY                                      ║"
echo "║                                                                                ║"
echo "╚════════════════════════════════════════════════════════════════════════════════╝"
echo ""
echo -e "  Total Test Suites: ${TOTAL_TESTS}"
echo -e "  ${GREEN}Passed: ${PASSED_TESTS}${NC}"
echo -e "  ${RED}Failed: ${FAILED_TESTS}${NC}"
echo ""

if [ $FAILED_TESTS -eq 0 ]; then
    echo -e "${GREEN}╔════════════════════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║                                                                                ║${NC}"
    echo -e "${GREEN}║                          ✅ ALL UNIT TESTS PASSED! ✅                          ║${NC}"
    echo -e "${GREEN}║                                                                                ║${NC}"
    echo -e "${GREEN}╚════════════════════════════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo -e "${YELLOW}Note: Integration tests require running agents and are tested separately.${NC}"
    echo -e "${YELLOW}To run integration tests, start agents with ./scripts/start_all.sh first.${NC}"
    echo ""
    exit 0
else
    echo -e "${RED}╔════════════════════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${RED}║                                                                                ║${NC}"
    echo -e "${RED}║                         ❌ SOME TESTS FAILED ❌                                ║${NC}"
    echo -e "${RED}║                                                                                ║${NC}"
    echo -e "${RED}╚════════════════════════════════════════════════════════════════════════════════╝${NC}"
    echo ""
    exit 1
fi

