# Installation Guide

**Project**: MCP Multi-Agent League System  
**Author**: Nitay C.  
**Date**: December 31, 2025

---

## Quick Start (5 Minutes)

```bash
# 1. Navigate to project
cd /Users/nitayc/HW7

# 2. Install SDK package
cd SHARED/league_sdk
python3 -m pip install -e .

# 3. Install dependencies
cd ../..
python3 -m pip install -r requirements.txt

# 4. Verify installation
python3 -c "import league_sdk; print('✅ SDK installed successfully')"

# 5. Run tests
./RUN_ALL_TESTS.sh

# 6. Start system
./scripts/start_all.sh
```

---

## Detailed Installation Instructions

### Prerequisites

**Required:**
- Python 3.10 or higher
- pip (Python package manager)
- Git (if cloning from repository)

**Recommended:**
- Virtual environment (venv or conda)
- 500MB free disk space
- Ports 8000, 8101-8104, 8120 available

**Verify Python Version:**
```bash
python3 --version
# Should show: Python 3.10.x or higher
```

**Understanding pip vs pip3:**

You may see references to `pip`, `pip3`, or `python3 -m pip` in Python documentation. Here's what they mean:

| Command | Description | When it works |
|---------|-------------|---------------|
| `pip` | System default pip | May point to Python 2.x on some systems |
| `pip3` | Explicitly Python 3 pip | Common on macOS/Linux, may not exist on Windows |
| `python3 -m pip` | **Recommended** | Always uses pip for your Python 3.10+ installation |

**This guide uses `python3 -m pip`** for maximum reliability and cross-platform compatibility.

### Which Python Command Should I Use?

Different systems may have Python installed in different ways. Here's a quick reference:

| Your System | Recommended Command | Alternative |
|-------------|-------------------|-------------|
| **macOS (Homebrew Python 3.11)** | `python3.11` or `/opt/homebrew/bin/python3.11` | `python3` |
| **macOS (System Python)** | `python3` | - |
| **Linux (Ubuntu/Debian)** | `python3` or `python3.11` | `python3.10` |
| **Windows** | `python` or `py` | `python3` |

**Pro Tip:** You can check which Python you're using:
```bash
which python3       # Shows the path
python3 --version   # Shows the version
```

**If you have multiple Python versions installed**, you can use the specific version:
```bash
python3.11 -m pip install -e .   # Uses Python 3.11 specifically
```

---

## Quick Requirements Check

**Before starting installation, run the requirements checker:**

```bash
./scripts/check_requirements.sh
```

This script will verify:
- ✅ Python 3.10+ is installed
- ✅ Required dependencies are present
- ✅ Ports are available
- ✅ Directory structure is correct

If all checks pass, you're ready to go! If not, follow the instructions provided by the script.

---

## Installation Steps

### Step 1: Obtain the Project

**Option A: From directory**
```bash
cd /Users/nitayc/HW7
```

**Option B: Clone from repository** (if applicable)
```bash
git clone <repository-url> HW7
cd HW7
```

### Step 2: Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
# venv\Scripts\activate

# Verify activation (should show venv in prompt)
which python3
# Should show: /path/to/HW7/venv/bin/python3
```

### Step 3: Install League SDK Package

**Why this is important:**  
The `league_sdk` is a core package that all agents depend on. Installing it makes it importable from anywhere in the project.

**Note on pip vs pip3:**  
We use `python3 -m pip` which is the most reliable method because:
- It always uses the pip associated with your Python 3 installation
- Works on all platforms (Windows, macOS, Linux)
- Avoids confusion between `pip` and `pip3`

**Important - Use Python 3.10+ explicitly:**  
If you have multiple Python versions, use `python3.11` (or python3.10, python3.12, etc.) instead of `python3`:

```bash
# Navigate to SDK directory
cd SHARED/league_sdk

# Install in editable mode (use python3.11 if python3 is < 3.10)
python3 -m pip install -e .

# Or explicitly use Python 3.11+
python3.11 -m pip install -e .

# This command:
# - Installs Flask and Requests automatically (from setup.py)
# - Registers league_sdk as a package
# - Creates links so changes are immediately available
# - No need to set PYTHONPATH
```

**Note on setup.py:**  
The `setup.py` file uses `packages=["league_sdk"]` with `package_dir={"league_sdk": "."}` because the SDK code is in the same directory as setup.py (flat structure), not in a subdirectory. This is intentional and allows proper package registration.

**Verify SDK Installation:**
```bash
python3 -c "import league_sdk; print(league_sdk.__version__)"
# Should print: 1.0.0

python3 -c "from league_sdk import TokenManager, MessageEnvelope; print('OK')"
# Should print: OK
```

### Step 4: Install Project Dependencies

```bash
# Return to project root
cd ../..

# Install all dependencies
python3 -m pip install -r requirements.txt

# This installs:
# - pytest (testing framework)
# - pytest-flask (Flask testing)
# - pytest-mock (mocking support)
```

**Verify Dependencies:**
```bash
python3 -m pip list | grep -E "flask|requests|pytest"
# Should show:
# Flask            3.0.x
# requests         2.31.x
# pytest           7.4.x
# pytest-flask     1.3.x
# pytest-mock      3.12.x
```

### Step 5: Verify File Structure

```bash
# Check that key directories exist
ls -la SHARED/config/
ls -la SHARED/data/
ls -la SHARED/logs/

# If any are missing, create them:
mkdir -p SHARED/data/leagues
mkdir -p SHARED/data/matches
mkdir -p SHARED/data/players
mkdir -p SHARED/logs/agents
mkdir -p SHARED/logs/league
```

### Step 6: Run Test Suite

**Verify installation by running all tests:**

```bash
# Make test script executable
chmod +x RUN_ALL_TESTS.sh

# Run all tests
./RUN_ALL_TESTS.sh

# Expected output:
# Running SDK tests...
# ===== 129 passed in 2.0s =====
# Running League Manager tests...
# ===== 15 passed in 0.5s =====
# Running Referee tests...
# ===== 12 passed in 0.4s =====
# Running Player tests...
# ===== 10 passed in 0.3s =====
# ✅ All unit tests passed!
```

**If tests fail:**
- Ensure SDK is installed: `pip show league_sdk`
- Check Python version: `python3 --version` (must be 3.10+)
- Verify dependencies: `pip list`
- Check error messages for missing modules

### Step 7: Start the System

```bash
# Make scripts executable
chmod +x scripts/start_all.sh
chmod +x scripts/stop_all.sh

# Start all agents
./scripts/start_all.sh

# Expected output:
# Starting League Manager on port 8000...
# Starting Referee REF01 on port 8120...
# Starting Player P01 on port 8101...
# Starting Player P02 on port 8102...
# Starting Player P03 on port 8103...
# Starting Player P04 on port 8104...
# ✅ All agents started successfully!
```

**Verify agents are running:**
```bash
# Check processes
ps aux | grep python | grep -E "league_manager|referee|player"

# Check ports
lsof -i :8000  # League Manager
lsof -i :8120  # Referee
lsof -i :8101  # Player P01
```

### Step 8: Run Integration Tests

**With agents running:**
```bash
# Wait for agents to initialize
sleep 5

# Run integration tests
cd tests
python3 -m pytest integration/ -v

# Expected output:
# test_e2e_complete_league.py::test_complete_league_workflow PASSED
# test_full_system.py::test_system_error_recovery PASSED
# ===== 2 passed in 15.0s =====
```

### Step 9: Stop the System

```bash
# Stop all agents
./scripts/stop_all.sh

# Verify all stopped
ps aux | grep python | grep -E "league_manager|referee|player"
# Should return nothing
```

---

## Installation Verification Checklist

Use this checklist to verify successful installation:

- [ ] Python 3.10+ installed and verified
- [ ] Virtual environment created and activated
- [ ] League SDK installed (`pip show league_sdk` works)
- [ ] SDK importable (`python3 -c "import league_sdk"` works)
- [ ] All dependencies installed (`pip list` shows Flask, Requests, Pytest)
- [ ] Directory structure verified (SHARED/config, data, logs exist)
- [ ] All unit tests pass (168/168)
- [ ] Agents start successfully
- [ ] Ports are accessible (8000, 8101-8104, 8120)
- [ ] Integration tests pass (2/2)
- [ ] Agents stop cleanly

---

## Troubleshooting

### Issue: Python Version Mismatch

**Symptom:**
```
ERROR: Package 'league-sdk' requires a different Python: 3.9.6 not in '>=3.10'
```

**Cause:** The system requires Python 3.10 or higher, but an older version is installed.

**Solution:**

1. **Check your current Python version:**
```bash
python3 --version
```

2. **Install Python 3.10+ via Homebrew (macOS):**
```bash
brew install python@3.11
```

3. **Use the specific Python version:**
```bash
# Option 1: Use python3.11 explicitly
python3.11 -m pip install -e .

# Option 2: Create an alias (add to ~/.zshrc or ~/.bashrc)
alias python3=/opt/homebrew/bin/python3.11

# Option 3: Use a virtual environment with the correct Python
python3.11 -m venv venv
source venv/bin/activate
```

4. **Verify the correct version:**
```bash
python3.11 --version
# Should show: Python 3.11.x
```

### Issue: "ModuleNotFoundError: No module named 'league_sdk'"

**Cause**: SDK not installed or installed in wrong environment

**Solution:**
```bash
# Check if SDK is installed
python3 -m pip show league_sdk

# If not found, install it
cd SHARED/league_sdk
python3 -m pip install -e .

# Verify installation
python3 -c "import league_sdk; print('OK')"
```

### Issue: "ImportError: cannot import name 'X' from 'league_sdk'"

**Cause**: Outdated installation or corrupted package

**Solution:**
```bash
# Reinstall SDK
cd SHARED/league_sdk
python3 -m pip uninstall league_sdk -y
python3 -m pip install -e .
```

### Issue: "Permission denied" when running scripts

**Cause**: Scripts not executable

**Solution:**
```bash
chmod +x RUN_ALL_TESTS.sh
chmod +x scripts/start_all.sh
chmod +x scripts/stop_all.sh
```

### Issue: "Address already in use" when starting agents

**Cause**: Previous agents still running or port in use

**Solution:**
```bash
# Stop all agents
./scripts/stop_all.sh

# Check for orphaned processes
ps aux | grep python | grep -E "league_manager|referee|player"

# Kill specific port
lsof -ti:8000 | xargs kill -9
```

### Issue: Tests fail with "Connection refused"

**Cause**: Integration tests need running agents

**Solution:**
```bash
# Start agents first
./scripts/start_all.sh
sleep 5

# Then run integration tests
cd tests
python3 -m pytest integration/ -v
```

### Issue: "SyntaxError" or weird errors

**Cause**: Using Python < 3.10

**Solution:**
```bash
# Check Python version
python3 --version

# Use Python 3.10+ or install it
# On macOS with Homebrew:
brew install python@3.10

# On Ubuntu:
sudo apt-get install python3.10
```

### Issue: pip install fails with dependency errors

**Cause**: pip or setuptools outdated

**Solution:**
```bash
# Upgrade pip and setuptools
python3 -m pip install --upgrade pip setuptools

# Try installation again
cd SHARED/league_sdk
python3 -m pip install -e .
```

---

## Platform-Specific Notes

### macOS

```bash
# If using Homebrew Python
brew install python@3.10

# Create virtual environment
python3.10 -m venv venv
source venv/bin/activate

# Continue with normal installation
```

### Linux (Ubuntu/Debian)

```bash
# Install Python 3.10+
sudo apt-get update
sudo apt-get install python3.10 python3.10-venv python3-pip

# Create virtual environment
python3.10 -m venv venv
source venv/bin/activate

# Continue with normal installation
```

### Windows

```powershell
# Install Python from python.org (3.10+)
# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Continue with normal installation
# Note: Use 'python' instead of 'python3' on Windows
```

---

## Advanced Installation Options

### Installing from Wheel

If you have a pre-built wheel:

```bash
# Build wheel
cd SHARED/league_sdk
python3 setup.py bdist_wheel

# Install from wheel
python3 -m pip install dist/league_sdk-1.0.0-py3-none-any.whl
```

### Installing in Production

For production deployment (non-editable):

```bash
# Install normally (not editable)
cd SHARED/league_sdk
python3 -m pip install .

# This creates a copy in site-packages
# Changes to source won't be reflected automatically
```

### Installing with Development Tools

For developers who want linting and type checking:

```bash
# Install development dependencies
python3 -m pip install flake8 mypy black

# Run linter
flake8 SHARED/league_sdk

# Run type checker
mypy SHARED/league_sdk

# Format code
black SHARED/league_sdk
```

---

## Uninstallation

To completely remove the installation:

```bash
# 1. Stop all agents
./scripts/stop_all.sh

# 2. Uninstall SDK
python3 -m pip uninstall league_sdk -y

# 3. Uninstall dependencies
python3 -m pip uninstall flask requests pytest pytest-flask pytest-mock -y

# 4. Deactivate virtual environment
deactivate

# 5. Remove virtual environment (optional)
rm -rf venv/

# 6. Clean up generated files (optional)
rm -rf SHARED/league_sdk/*.egg-info
rm -rf SHARED/league_sdk/build
rm -rf SHARED/league_sdk/dist
find . -type d -name __pycache__ -exec rm -rf {} +
find . -type f -name "*.pyc" -delete
```

---

## Next Steps

After successful installation:

1. **Read the documentation:**
   - `README.md` - Project overview
   - `docs/ARCHITECTURE.md` - System architecture
   - `docs/DESIGN.md` - Design decisions
   - `QUICKSTART.md` - Quick start guide

2. **Explore the code:**
   - Start with `SHARED/league_sdk/` to understand core components
   - Review `agents/` to see how agents are implemented
   - Check `tests/` to understand testing approach

3. **Run a league:**
   ```bash
   ./scripts/start_all.sh
   # Watch the logs in SHARED/logs/agents/
   tail -f SHARED/logs/agents/league_manager.log.jsonl | jq
   ```

4. **Extend the system:**
   - Add a new game (implement `GameInterface`)
   - Create a new strategy
   - Add more players or referees

---

## Support and Resources

**Documentation:**
- `README.md` - Main documentation
- `docs/` - Detailed documentation
- Inline docstrings in code

**Testing:**
- `TESTING.md` - Testing guide
- `docs/TEST_RESULTS.md` - Test results
- `RUN_ALL_TESTS.sh` - Run all tests

**Configuration:**
- `SHARED/config/` - Configuration files
- `docs/PACKAGE_ORGANIZATION.md` - Package structure

---

**Installation Guide Version**: 1.0  
**Last Updated**: December 31, 2025  
**Status**: Complete and Verified  
**Maintained By**: Nitay C.

