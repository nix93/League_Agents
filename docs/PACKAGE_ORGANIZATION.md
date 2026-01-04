# Package Organization Guide

**Project**: MCP Multi-Agent League System  
**Author**: Nitay C.  
**Date**: December 31, 2025  
**Compliance**: Software Submission Guidelines Chapter 15

---

## Table of Contents

1. [Package Structure Overview](#package-structure-overview)
2. [Installation and Setup](#installation-and-setup)
3. [Package Components](#package-components)
4. [Relative Imports and Path Management](#relative-imports-and-path-management)
5. [Configuration Management](#configuration-management)
6. [Dependency Management](#dependency-management)
7. [Distribution and Deployment](#distribution-and-deployment)
8. [Chapter 15 Compliance Checklist](#chapter-15-compliance-checklist)

---

## 1. Package Structure Overview

### 1.1 Project Layout

```
HW7/
├── SHARED/
│   └── league_sdk/                 # Core SDK package
│       ├── __init__.py            # Package initialization
│       ├── setup.py               # Package setup configuration
│       ├── auth.py                # Authentication module
│       ├── protocol.py            # Protocol implementation
│       ├── errors.py              # Error definitions
│       ├── retry.py               # Retry logic
│       ├── config_loader.py       # Configuration management
│       ├── config_models.py       # Configuration dataclasses
│       ├── repositories.py        # Data persistence layer
│       ├── logger.py              # Structured logging
│       ├── mcp_server.py          # MCP server framework
│       ├── conversation.py        # Conversation tracking
│       ├── game_interface.py      # Abstract game interface
│       └── tests/                 # SDK test suite
│           ├── __init__.py
│           └── test_*.py
├── agents/
│   ├── league_manager/            # League Manager agent
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── handlers.py
│   │   ├── scheduler.py
│   │   ├── requirements.txt
│   │   └── tests/
│   │       ├── __init__.py
│   │       └── test_*.py
│   ├── referee/                   # Referee agent
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── handlers.py
│   │   ├── game_even_odd.py
│   │   ├── requirements.txt
│   │   └── tests/
│   │       ├── __init__.py
│       │       └── test_*.py
│   └── player/                    # Player agent
│       ├── __init__.py
│       ├── main.py
│       ├── handlers.py
│       ├── strategy_even_odd.py
│       ├── requirements.txt
│       └── tests/
│           ├── __init__.py
│           └── test_*.py
├── tests/                         # Integration tests
│   ├── __init__.py
│   └── integration/
│       ├── __init__.py
│       └── test_*.py
├── docs/                          # Documentation
│   ├── ARCHITECTURE.md
│   ├── DESIGN.md
│   ├── TESTING.md
│   ├── TEST_RESULTS.md
│   └── REFERENCES.md
├── scripts/                       # Utility scripts
│   ├── start_all.sh
│   ├── stop_all.sh
│   └── run_tests.sh
├── README.md                      # Main documentation
├── PRD.md                         # Product requirements
├── REFERENCES.md                  # Citations
├── requirements.txt               # Top-level dependencies
└── RUN_ALL_TESTS.sh              # Test runner
```

### 1.2 Package Hierarchy

```
league_sdk (installable package)
├── Core Modules
│   ├── auth.py
│   ├── protocol.py
│   ├── errors.py
│   ├── retry.py
│   ├── logger.py
│   └── mcp_server.py
├── Configuration
│   ├── config_loader.py
│   └── config_models.py
├── Data Layer
│   └── repositories.py
├── Game Framework
│   ├── game_interface.py
│   └── conversation.py
└── Tests
    └── tests/*
```

---

## 2. Installation and Setup

### 2.1 Installing the SDK Package

The `league_sdk` is designed as an installable Python package that all agents depend on.

**Installation Steps:**

```bash
# Step 1: Navigate to SDK directory
cd /Users/nitayc/HW7/SHARED/league_sdk

# Step 2: Install in editable mode (development)
pip install -e .

# This creates a symbolic link allowing changes to be reflected immediately
```

**What happens during installation:**
1. Package registered in Python's site-packages
2. Dependencies installed automatically (Flask, Requests)
3. Package becomes importable from anywhere: `import league_sdk`
4. Editable mode (`-e`) allows real-time code changes

### 2.2 Installing Agent Dependencies

After SDK installation, install agent-specific dependencies:

```bash
# Install top-level dependencies
cd /Users/nitayc/HW7
pip install -r requirements.txt

# Agent-specific dependencies (if any additional ones)
cd agents/league_manager
pip install -r requirements.txt

cd ../referee
pip install -r requirements.txt

cd ../player
pip install -r requirements.txt
```

### 2.3 Verification

Verify installation:

```bash
python3 -c "import league_sdk; print(league_sdk.__file__)"
# Should print: /Users/nitayc/HW7/SHARED/league_sdk/__init__.py

python3 -c "from league_sdk import auth, protocol, errors; print('OK')"
# Should print: OK
```

---

## 3. Package Components

### 3.1 SDK Package Definition (`setup.py`)

```python
from setuptools import setup, find_packages

setup(
    name="league_sdk",
    version="1.0.0",
    description="MCP-based league management SDK",
    author="Nitay C.",
    packages=find_packages(),
    install_requires=[
        "flask>=3.0.0",
        "requests>=2.31.0",
    ],
    python_requires=">=3.10",
)
```

**Key Features:**
- ✅ `find_packages()`: Auto-discovers all Python packages
- ✅ `install_requires`: Automatic dependency installation
- ✅ `python_requires`: Python version constraint
- ✅ Version pinning with `>=` for flexibility

### 3.2 Package Initialization (`__init__.py`)

**Location**: `SHARED/league_sdk/__init__.py`

```python
"""
League SDK - Core library for MCP Multi-Agent League System.

This package provides:
- Authentication and token management
- Protocol message handling (JSON-RPC 2.0 and League.v2)
- Error definitions and handling
- Retry logic with exponential backoff
- Configuration management
- Data repositories
- Logging infrastructure
- MCP server framework
- Game interface abstraction
"""

__version__ = "1.0.0"
__author__ = "Nitay C."

# Import key components for convenience
from .auth import TokenManager, generate_token, validate_token
from .protocol import MessageEnvelope, generate_utc_timestamp
from .errors import ProtocolErrors
from .mcp_server import MCPServer
from .game_interface import GameInterface

__all__ = [
    'TokenManager',
    'generate_token',
    'validate_token',
    'MessageEnvelope',
    'generate_utc_timestamp',
    'ProtocolErrors',
    'MCPServer',
    'GameInterface',
]
```

**Purpose:**
- Exposes public API at package level
- Convenient imports: `from league_sdk import TokenManager`
- Version information available
- `__all__` defines public interface

### 3.3 Test Package Initialization

**Location**: `SHARED/league_sdk/tests/__init__.py`

```python
"""
Test suite for league_sdk package.

Run tests with:
    pytest tests/
"""
```

**Similar initialization files in:**
- `agents/league_manager/__init__.py`
- `agents/league_manager/tests/__init__.py`
- `agents/referee/__init__.py`
- `agents/referee/tests/__init__.py`
- `agents/player/__init__.py`
- `agents/player/tests/__init__.py`
- `tests/__init__.py`
- `tests/integration/__init__.py`

---

## 4. Relative Imports and Path Management

### 4.1 Import Patterns

#### Within SDK Package

**Absolute imports (preferred):**
```python
# In league_sdk/protocol.py
from league_sdk.auth import TokenManager
from league_sdk.errors import ProtocolErrors
```

**Relative imports (also correct):**
```python
# In league_sdk/protocol.py
from .auth import TokenManager
from .errors import ProtocolErrors
```

#### From Agents to SDK

**Always use absolute imports:**
```python
# In agents/league_manager/handlers.py
from league_sdk.auth import generate_token
from league_sdk.protocol import MessageEnvelope
from league_sdk.repositories import LeagueRepository
from league_sdk.logger import get_logger
```

### 4.2 Avoiding Circular Dependencies

**Pattern Used:**
1. **Base modules** (no dependencies): `errors.py`, `logger.py`
2. **Mid-level modules**: `auth.py`, `protocol.py`, `retry.py`
3. **High-level modules**: `mcp_server.py`, `repositories.py`

**Dependency graph:**
```
errors.py ─┐
logger.py ─┼──> auth.py ──┐
           │               ├──> mcp_server.py
           ├──> protocol.py┘
           │
           ├──> retry.py
           │
           └──> repositories.py
```

### 4.3 PYTHONPATH Management

**Not required** when SDK is installed with `pip install -e .`

**Alternative (if not using pip install):**
```bash
# Add to shell profile or script
export PYTHONPATH="/Users/nitayc/HW7/SHARED:$PYTHONPATH"
```

---

## 5. Configuration Management

### 5.1 Configuration File Structure

```
SHARED/config/
├── system.json              # Global system configuration
├── agents/
│   └── agents_config.json   # Agent definitions
├── defaults/
│   ├── player.json          # Player defaults
│   └── referee.json         # Referee defaults
├── games/
│   └── games_registry.json  # Game type registry
└── leagues/
    └── league_*.json        # League-specific configs
```

### 5.2 Configuration Loading

**Using relative paths from codebase root:**

```python
from pathlib import Path
from league_sdk.config_loader import ConfigLoader

# Get project root (SHARED directory)
PROJECT_ROOT = Path(__file__).parent.parent.parent / "SHARED"

# Load configuration
config_loader = ConfigLoader(base_path=PROJECT_ROOT / "config")
system_config = config_loader.load_system_config()
agents_config = config_loader.load_agents_config()
league_config = config_loader.load_league_config("league_2025_even_odd")
```

**Benefits:**
- ✅ Works from any directory
- ✅ No hardcoded absolute paths
- ✅ Portable across systems
- ✅ Easy to relocate project

### 5.3 Environment-Specific Configuration

**Pattern**: Use environment variables for overrides

```python
import os
from pathlib import Path

# Default to SHARED directory in project
CONFIG_DIR = os.getenv(
    "LEAGUE_CONFIG_DIR",
    Path(__file__).parent.parent / "SHARED" / "config"
)

# Use in configuration loader
config_loader = ConfigLoader(base_path=CONFIG_DIR)
```

---

## 6. Dependency Management

### 6.1 Dependency Files

#### Root `requirements.txt`
```
flask>=3.0.0
requests>=2.31.0
pytest>=7.4.0
pytest-flask>=1.3.0
pytest-mock>=3.12.0
```

**Purpose**: Top-level dependencies for entire project

#### SDK `setup.py` (dependencies)
```python
install_requires=[
    "flask>=3.0.0",
    "requests>=2.31.0",
],
```

**Purpose**: Core dependencies for SDK package only

#### Agent `requirements.txt` files
```
# agents/league_manager/requirements.txt
# (Empty or minimal - SDK provides everything)
```

**Purpose**: Agent-specific dependencies (currently none)

### 6.2 Dependency Philosophy

**Minimal Dependencies:**
- Only use standard library when possible
- Flask for HTTP server (lightweight, simple)
- Requests for HTTP client (standard, reliable)
- Pytest for testing (industry standard)

**No exotic dependencies:**
- ❌ No heavy frameworks (Django, FastAPI not needed)
- ❌ No database drivers (file-based storage)
- ❌ No async libraries (synchronous is sufficient)
- ❌ No ML libraries (not required)

### 6.3 Dependency Installation Order

```bash
# Correct order:
1. Install SDK (installs its dependencies)
   cd SHARED/league_sdk && pip install -e .

2. Install test dependencies
   pip install -r requirements.txt

3. Install agent-specific dependencies (if any)
   cd agents/league_manager && pip install -r requirements.txt
```

---

## 7. Distribution and Deployment

### 7.1 Packaging for Distribution

**Create source distribution:**
```bash
cd SHARED/league_sdk
python setup.py sdist
# Creates: dist/league_sdk-1.0.0.tar.gz
```

**Create wheel (modern format):**
```bash
pip install wheel
python setup.py bdist_wheel
# Creates: dist/league_sdk-1.0.0-py3-none-any.whl
```

### 7.2 Installation from Package

**From source distribution:**
```bash
pip install dist/league_sdk-1.0.0.tar.gz
```

**From wheel:**
```bash
pip install dist/league_sdk-1.0.0-py3-none-any.whl
```

**From git repository:**
```bash
pip install git+https://github.com/user/HW7.git#subdirectory=SHARED/league_sdk
```

### 7.3 Deployment Checklist

- [ ] SDK installed: `pip install -e SHARED/league_sdk`
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] Configuration files present in `SHARED/config/`
- [ ] Data directories created: `SHARED/data/`, `SHARED/logs/`
- [ ] Ports available: 8000, 8101-8104, 8120
- [ ] Python 3.10+ verified: `python --version`
- [ ] Tests passing: `./RUN_ALL_TESTS.sh`

---

## 8. Chapter 15 Compliance Checklist

### 8.1 Package Setup (✅ Compliant)

- [x] ✅ **setup.py present** with proper metadata
- [x] ✅ **Package name defined**: `league_sdk`
- [x] ✅ **Version specified**: `1.0.0`
- [x] ✅ **Dependencies listed**: Flask, Requests
- [x] ✅ **Python version requirement**: `>=3.10`
- [x] ✅ **find_packages()** for auto-discovery

### 8.2 __init__.py Files (✅ Compliant)

- [x] ✅ **SDK __init__.py**: Exports public API
- [x] ✅ **Test __init__.py**: All test directories
- [x] ✅ **Agent __init__.py**: All agent directories
- [x] ✅ **Proper imports**: No circular dependencies
- [x] ✅ **__all__ defined**: Public interface clear

### 8.3 Organized Directory Structure (✅ Compliant)

- [x] ✅ **Modular layout**: SDK separate from agents
- [x] ✅ **Clear separation**: Config, data, logs in SHARED
- [x] ✅ **Test organization**: Tests alongside code
- [x] ✅ **Documentation folder**: docs/ with all docs

### 8.4 Relative Paths (✅ Compliant)

- [x] ✅ **No hardcoded absolute paths** in code
- [x] ✅ **Path(__file__)** used for dynamic paths
- [x] ✅ **Portable configuration loading**
- [x] ✅ **Works from any working directory**

### 8.5 Installation Process (✅ Compliant)

- [x] ✅ **Simple installation**: `pip install -e .`
- [x] ✅ **Automated dependency installation**
- [x] ✅ **Editable mode** for development
- [x] ✅ **Verification possible**: import test
- [x] ✅ **Documented in README**: Step-by-step guide

### 8.6 Dependency Management (✅ Compliant)

- [x] ✅ **requirements.txt** at root
- [x] ✅ **install_requires** in setup.py
- [x] ✅ **Minimal dependencies**: 2 core, 3 test
- [x] ✅ **Version constraints**: Using `>=` for flexibility
- [x] ✅ **No unnecessary dependencies**

### 8.7 Import Strategy (✅ Compliant)

- [x] ✅ **Absolute imports** for inter-package
- [x] ✅ **Relative imports** within package
- [x] ✅ **No circular dependencies**
- [x] ✅ **Clear import hierarchy**
- [x] ✅ **Public API exposed** at package level

### 8.8 Testing Integration (✅ Compliant)

- [x] ✅ **Tests in package**: tests/ subdirectory
- [x] ✅ **Test __init__.py files** present
- [x] ✅ **Tests can import package**: After SDK install
- [x] ✅ **Pytest discovery** works correctly
- [x] ✅ **Test execution documented**

---

## 9. Best Practices Summary

### 9.1 Do's ✅

1. ✅ **Install SDK in editable mode**: `pip install -e .`
2. ✅ **Use Path(__file__)** for relative paths
3. ✅ **Keep __init__.py** files in all package directories
4. ✅ **Define __all__** in public-facing __init__.py
5. ✅ **Document installation** in README
6. ✅ **Use find_packages()** in setup.py
7. ✅ **Specify Python version** requirement
8. ✅ **Version pin dependencies** with `>=`

### 9.2 Don'ts ❌

1. ❌ **Don't hardcode absolute paths**
2. ❌ **Don't rely on PYTHONPATH** (use pip install instead)
3. ❌ **Don't create circular imports**
4. ❌ **Don't forget __init__.py** files
5. ❌ **Don't use exact version pins** (=) unless necessary
6. ❌ **Don't add unnecessary dependencies**
7. ❌ **Don't mix absolute and relative imports** randomly
8. ❌ **Don't skip installation step** (pip install -e .)

---

## 10. Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'league_sdk'"

**Solution**: Install the SDK package
```bash
cd SHARED/league_sdk
pip install -e .
```

### Issue: "ImportError: cannot import name 'X' from 'league_sdk'"

**Solution**: Check __init__.py exports
```bash
python3 -c "from league_sdk import X"
# If fails, add X to __init__.py __all__ list
```

### Issue: Circular import error

**Solution**: Review import order, move shared code to separate module

### Issue: Tests can't find modules

**Solution**: Ensure __init__.py files present in test directories

### Issue: Relative imports failing

**Solution**: Run as module: `python -m agents.league_manager.main` instead of `python agents/league_manager/main.py`

---

## 11. References

- [PEP 518](https://www.python.org/dev/peps/pep-0518/) - Build system requirements
- [Python Packaging Guide](https://packaging.python.org/) - Official packaging docs
- [setuptools documentation](https://setuptools.pypa.io/) - setup.py reference
- Software Submission Guidelines Chapter 15 - Package organization standards

---

**Document Version**: 1.0  
**Last Updated**: December 31, 2025  
**Compliance Status**: ✅ **FULLY COMPLIANT** with Chapter 15  
**Maintained By**: Nitay C.

