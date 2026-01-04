# HW7 - MCP Multi-Agent League System

A modular, MCP-based league management system for running competitive games between AI agents.

## Author

Nitay C.

## 🚀 Quick Start (5 Minutes)

**For new users, jump right in:**

```bash
# 1. Check if your system is ready (detects Python 3.10+)
./scripts/check_requirements.sh

# 2. If checks pass, install SDK and dependencies
# Note: Use the Python version shown by check_requirements.sh
# If python3 is < 3.10, use python3.11 or python3.10 explicitly
cd SHARED/league_sdk && python3 -m pip install -e . && cd ../..
python3 -m pip install -r requirements.txt

# 3. Start the system
./scripts/start_all.sh

# 4. Verify it's working
curl -s http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "method": "initialize", "id": 1}'
```

**System should now be running on:**
- League Manager: http://localhost:8000/mcp
- Referee REF01: http://localhost:8120/mcp  
- Players P01-P04: http://localhost:8101-8104/mcp

**First time?** See [INSTALLATION.md](INSTALLATION.md) for detailed setup instructions.

**Python 3.10+ Required:** If `check_requirements.sh` shows Python 3.9 or older, install Python 3.11:
```bash
brew install python@3.11  # macOS
# Then use python3.11 instead of python3 in commands above
```

---

## Project Overview

This system implements a distributed league protocol using multiple independent agents that communicate via MCP (Model Context Protocol). The architecture is game-agnostic, allowing easy integration of new games without changing the core protocol.

## System Components

### 1. League Manager (Port 8000)
- Player and referee registration
- Round-robin match scheduling
- League standings management
- Match result aggregation

### 2. Referee Agents (Ports 8120+)
- Match orchestration
- Move validation
- Game rule enforcement
- Result reporting to League Manager

### 3. Player Agents (Ports 8101+)
- Match participation
- Strategy implementation
- Move decision-making

## Project Structure

```
HW7/
├── agents/
│   ├── league_manager/        # League manager agent
│   │   ├── main.py
│   │   ├── handlers.py
│   │   ├── scheduler.py
│   │   └── tests/
│   ├── referee/               # Referee agent
│   │   ├── main.py
│   │   ├── handlers.py
│   │   ├── game_even_odd.py
│   │   └── tests/
│   └── player/                # Player agent
│       ├── main.py
│       ├── handlers.py
│       ├── strategy_even_odd.py
│       └── tests/
├── SHARED/
│   ├── config/                # Configuration files
│   │   ├── agents/
│   │   ├── defaults/
│   │   ├── games/
│   │   ├── leagues/
│   │   └── system.json
│   ├── data/                  # Runtime data (standings, matches)
│   ├── logs/                  # Structured JSON logs
│   └── league_sdk/            # Core SDK library
│       ├── config_loader.py
│       ├── config_models.py
│       ├── repositories.py
│       ├── logger.py
│       ├── mcp_server.py
│       ├── game_interface.py
│       ├── protocol.py
│       ├── auth.py
│       ├── errors.py
│       ├── retry.py
│       ├── conversation.py
│       └── tests/
├── tests/
│   └── integration/           # End-to-end integration tests
├── scripts/
│   ├── start_all.sh          # Start all agents
│   ├── stop_all.sh           # Stop all agents
│   └── run_tests.sh          # Run test suite
└── requirements.txt
```

## Installation

### Prerequisites

- Python 3.10+
- pip for package management

### Setup

1. **Install the league SDK:**

```bash
cd SHARED/league_sdk
python3 -m pip install -e .
```

**Note:** If you have multiple Python versions, use Python 3.10+ explicitly (e.g., `python3.11 -m pip install -e .`)

2. **Install dependencies:**

```bash
python3 -m pip install -r requirements.txt
```

**Note:** We use `python3 -m pip` instead of `pip` or `pip3` for maximum compatibility across all platforms. The SDK's `setup.py` is configured for a flat package structure (code in same directory as setup.py) which is intentional.

### Important: Python Version & Environment

**Python 3.10+ Required:**  
This system requires Python 3.10 or higher. Check your version:
```bash
python3 --version  # Should show 3.10.x or higher
```

If you have Python 3.9 or older, install a newer version:
```bash
# macOS (Homebrew)
brew install python@3.11

# Then use python3.11 explicitly
python3.11 -m pip install -e .
```

**PYTHONPATH Setup:**  
When running tests or agents manually, the project root must be in PYTHONPATH:

```bash
export PYTHONPATH=/path/to/HW7:$PYTHONPATH
```

The `start_all.sh` and test scripts handle this automatically. If you see import errors like `ModuleNotFoundError: No module named 'SHARED'`, set PYTHONPATH manually.

## Running the System

### Starting All Agents

```bash
./scripts/start_all.sh
```

This starts:
- League Manager on port 8000
- Referee REF01 on port 8120
- Players P01-P04 on ports 8101-8104

### Stopping All Agents

```bash
./scripts/stop_all.sh
```

## Running Tests

### Run All Tests

```bash
./RUN_ALL_TESTS.sh
```

### Run Specific Test Suites

```bash
# SDK tests
cd SHARED/league_sdk
python -m pytest tests/ -v

# Agent-specific tests
cd agents/league_manager
python -m pytest tests/ -v

cd agents/referee
python -m pytest tests/ -v

cd agents/player
python -m pytest tests/ -v

# Integration tests (requires agents to be running)
./scripts/start_all.sh
sleep 5  # Wait for agents to initialize
cd tests
python -m pytest integration/ -v
```

## Game Implementation

### Even/Odd Game (Reference Implementation)

The system includes the **Even/Odd** game as specified in the requirements:

**Rules:**
1. Two players choose "even" or "odd" (one must choose each)
2. Both players simultaneously show 1-5 fingers
3. If the sum matches a player's choice, that player wins the round
4. Best of 3 rounds wins the match

**Scoring:**
- Win: 3 points
- Draw: 1 point
- Loss: 0 points

### Adding a New Game

To add a new game:

1. Implement the `GameInterface` in the referee agent:

```python
from league_sdk.game_interface import GameInterface

class MyGame(GameInterface):
    def initialize_game(self, players):
        # Initialize game state
        pass
    
    def validate_move(self, game_state, player_id, move):
        # Validate move legality
        pass
    
    def apply_move(self, game_state, player_id, move):
        # Apply move to state
        pass
    
    def check_game_over(self, game_state):
        # Check win condition
        pass
    
    # ... implement other required methods
```

2. Add game to `SHARED/config/games/games_registry.json`
3. Update referee to load the new game type
4. No protocol changes needed!

## Communication Protocol

The system supports **two protocols** for agent communication:

### 1. Legacy JSON-RPC 2.0 (Backward Compatible)

Standard JSON-RPC 2.0 format with `tools/call` method.

### 2. League.v2 Protocol (Enhanced)

The enhanced **league.v2** protocol provides:
- **Authentication**: Secure token-based authentication
- **UTC Timestamps**: ISO 8601 timestamps with UTC timezone
- **Conversation Tracking**: Related messages linked via conversation IDs
- **Structured Errors**: Standardized error codes (E001-E021)
- **Protocol Versioning**: Backward-compatible version negotiation

See `QUICKSTART.md` for detailed protocol examples and usage.

## Configuration

### System Configuration

Edit `SHARED/config/system.json` to configure:
- Network ports
- Timeouts
- Security settings
- Protocol settings

### League Configuration

Edit `SHARED/config/leagues/league_2025_even_odd.json` to configure:
- Scoring rules
- League status
- Game type

### Agent Configuration

Edit `SHARED/config/agents/agents_config.json` to add/modify players and referees.

## Logging

All agents write structured JSON logs to `SHARED/logs/agents/`:

```bash
# View League Manager logs
tail -f SHARED/logs/agents/league_manager.log.jsonl | jq

# View Referee logs
tail -f SHARED/logs/agents/referee_REF01.log.jsonl | jq

# View Player logs
tail -f SHARED/logs/agents/player_P01.log.jsonl | jq
```

## Data Persistence

Runtime data is stored in `SHARED/data/`:

- `leagues/{league_id}/standings.json` - League standings
- `matches/{league_id}/{match_id}.json` - Match results
- `players/{player_id}/history.json` - Player match history

## Design Principles

1. **Modularity** - Each agent is independent and can run separately
2. **Game-Agnostic** - Core protocol doesn't change with new games
3. **Repository Pattern** - Clean separation of data access
4. **Lazy Loading** - Configs loaded on-demand with caching
5. **Type Safety** - Dataclasses for all data structures
6. **Structured Logging** - JSONL logs for all operations

## Architecture Highlights

### MCP Server Implementation

Each agent runs an MCP server that:
- Handles both JSON-RPC 2.0 and league.v2 protocols
- Provides standardized tool interfaces
- Implements conversation tracking
- Manages authentication tokens
- Handles errors with retry policies

### Repository Pattern

Data access is abstracted through repositories:
- `LeagueRepository` - League standings and configuration
- `MatchRepository` - Match results and history
- `PlayerRepository` - Player metadata and history

### Game Interface

The `GameInterface` abstract class defines the contract for all games:
- `initialize_game()` - Set up initial game state
- `validate_move()` - Check move legality
- `apply_move()` - Update game state
- `check_game_over()` - Determine game completion
- `get_legal_moves()` - Return available moves

## Troubleshooting

### Port Already in Use

```bash
# Stop all agents (improved with port cleanup)
./scripts/stop_all.sh

# If ports still occupied, force cleanup
lsof -i :8000
kill -9 <PID>

# Or clean all league ports at once
for port in 8000 8101 8102 8103 8104 8120; do
    lsof -ti:$port | xargs kill -9 2>/dev/null
done
```

### Agents Won't Start

Check logs in `SHARED/logs/agents/` for error details.

### E2E Tests Skipping

E2E tests start their own agents and require free ports:

```bash
# 1. Stop any running agents
./scripts/stop_all.sh

# 2. Verify ports are free
lsof -i :8000 || echo "✅ Port 8000 free"

# 3. Run E2E tests
python3 -m pytest tests/integration/test_e2e_complete_league.py -v
```

### Module Import Errors

If you see `ModuleNotFoundError: No module named 'league_sdk'`:

```bash
# Reinstall SDK with correct Python version
cd SHARED/league_sdk
python3.11 -m pip uninstall league_sdk -y
python3.11 -m pip install -e .

# Verify import works
python3.11 -c "import league_sdk; print('✅', league_sdk.__version__)"
```

## Testing Strategy

### Unit Tests
- SDK components (config, protocol, auth, errors, retry)
- Game logic (move validation, state transitions)
- Strategy implementations
- Handler functions

### Integration Tests
- Full league workflow (registration, scheduling, matches, standings)
- End-to-end game scenarios
- Error handling and recovery
- Protocol compliance

### Test Coverage
- **252 tests total** (236 unit + 16 integration)
- **~94% coverage** with recent quick wins
- Critical paths fully tested
- Edge cases and error handling covered

## Compliance

This implementation follows all specifications from the course requirements including:
- Core MCP protocol specifications
- Project structure and organization guidelines  
- Message format specifications
- Game rules and league protocol
- Enhanced protocol features
- Testing requirements

See **COMPLIANCE_REPORT.md** for detailed compliance verification.

## Documentation

### Quick Start Documents (Root Level)
- **README.md** (this file) - Main project overview and getting started
- **INSTALLATION.md** - Step-by-step installation guide
- **QUICKSTART.md** - Quick start guide with protocol examples
- **TESTING_GUIDE.md** - Comprehensive testing instructions and commands
- **SUBMISSION_SUMMARY.md** - Summary of submission and compliance
- **SUBMISSION_CHECKLIST.md** - Pre-submission verification checklist
- **COMPLIANCE_REPORT.md** - Full compliance verification against guidelines
- **FILE_LENGTH_COMPLIANCE.md** - File length guideline compliance note

### Test Scripts (Root Level)
- **RUN_UNIT_TESTS.sh** - Run all 236 unit tests (~2.5s)
- **RUN_ALL_TESTS.sh** - Run complete test suite

### Detailed Documentation (docs/ Folder)
- **docs/PRD.md** - Product Requirements Document
- **docs/REFERENCES.md** - Academic and professional citations (54 references)
- **docs/ARCHITECTURE.md** - Detailed system architecture
- **docs/DESIGN.md** - Design decisions and patterns
- **docs/TESTING.md** - Testing strategy overview
- **docs/TEST_RESULTS.md** - Comprehensive test results
- **docs/QUICK_WINS_REPORT.md** - Quick wins coverage report (+30 tests)
- **docs/PACKAGE_ORGANIZATION.md** - Package structure and Chapter 15 compliance
- **docs/IMPLEMENTATION_NOTES.md** - Development timeline and lessons learned

### Code Documentation
- Comprehensive docstrings in all modules, classes, and functions
- Type hints throughout codebase
- Inline comments for complex logic

## Testing

See **TESTING_GUIDE.md** for complete testing instructions.

### Quick Test Commands

Run all unit tests (fast, ~2.5s):
```bash
./RUN_UNIT_TESTS.sh
```

Run complete test suite:
```bash
./RUN_ALL_TESTS.sh
```

Run integration tests with agents:
```bash
python3 -m pytest tests/integration/test_e2e_complete_league.py -v
```

**Test Coverage**: 252 tests (236 unit + 16 E2E), ~94% code coverage  
**Latest**: Added 30 quick win tests for edge cases and error handling

## Recent Improvements

**December 31, 2025:**
- ✅ Fixed `setup.py` package configuration for flat directory structure
- ✅ Enhanced `stop_all.sh` with port-based cleanup to catch orphaned processes
- ✅ Updated documentation with Python 3.10+ requirements and setup.py notes
- ✅ Improved troubleshooting guides with E2E test requirements
- ✅ Verified all 252 tests passing (236 unit + 16 E2E integration)

## License

Educational project for coursework.

---

**For detailed protocol usage examples, see `QUICKSTART.md`**
