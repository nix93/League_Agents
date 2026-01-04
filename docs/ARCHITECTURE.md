# HW7 - System Architecture Document

**Author**: Nitay C.  
**Date**: December 31, 2025  
**Project**: MCP Multi-Agent League System

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Architectural Patterns](#architectural-patterns)
3. [Component Architecture](#component-architecture)
4. [Communication Architecture](#communication-architecture)
5. [Data Architecture](#data-architecture)
6. [Deployment Architecture](#deployment-architecture)
7. [Security Architecture](#security-architecture)
8. [Design Decisions](#design-decisions)

---

## 1. System Overview

### 1.1 Purpose

The MCP Multi-Agent League System is a distributed application designed to manage competitive games between AI agents using the Model Context Protocol (MCP). The system orchestrates leagues, matches, and game play through independent agent processes.

### 1.2 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Client Layer                                │
│                  (External Systems / Users)                      │
└────────────────────────┬────────────────────────────────────────┘
                         │ HTTP/JSON-RPC 2.0 / League.v2
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Agent Layer                                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   League     │  │   Referee    │  │   Player     │          │
│  │   Manager    │  │   Agents     │  │   Agents     │          │
│  │  (Port 8000) │  │ (Port 8120+) │  │ (Port 8101+) │          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
│         │                 │                  │                   │
└─────────┼─────────────────┼──────────────────┼───────────────────┘
          │                 │                  │
          │    ┌────────────▼──────────────────▼────┐
          │    │      League SDK Layer                │
          │    │  ┌────────────────────────────┐     │
          │    │  │  MCP Server Framework      │     │
          │    │  │  Protocol Handler          │     │
          │    │  │  Auth & Conversation Mgmt  │     │
          │    │  │  Error Handling & Retry    │     │
          │    │  └────────────────────────────┘     │
          │    └─────────────────────────────────────┘
          │                 │
          ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Data Layer                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ Config Files │  │  Data Files  │  │  Log Files   │          │
│  │   (JSON)     │  │   (JSON)     │  │   (JSONL)    │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
```

### 1.3 Key Characteristics

- **Distributed**: Independent agent processes communicate via HTTP
- **Protocol-Agnostic**: Supports both JSON-RPC 2.0 and League.v2 protocols
- **Game-Agnostic**: Core protocol independent of specific game rules
- **Extensible**: Easy to add new games, strategies, and agents
- **Resilient**: Built-in retry policies and error handling
- **Observable**: Structured logging for all operations

---

## 2. Architectural Patterns

### 2.1 Microservices Architecture

Each agent is an independent microservice with:
- Own process and port
- Independent deployment
- Isolated failures
- Horizontal scalability potential

**Benefits**:
- Fault isolation
- Independent development/testing
- Technology flexibility
- Scalability

### 2.2 Repository Pattern

Data access abstracted through repository interfaces:

```python
LeagueRepository
├── get_standings(league_id)
├── update_standings(league_id, standings)
└── add_player(league_id, player_id)

MatchRepository
├── save_match(match_id, match_data)
├── get_match(match_id)
└── list_matches(league_id)

PlayerRepository
├── get_history(player_id)
└── append_match(player_id, match_data)
```

**Benefits**:
- Separation of concerns
- Easy to switch storage backends
- Testability with mock repositories
- Consistent data access patterns

### 2.3 Strategy Pattern

Player behavior encapsulated in strategy classes:

```python
class EvenOddStrategy:
    def decide_parity(self, game_state) -> str
    def decide_fingers(self, game_state) -> int
```

**Benefits**:
- Easy to add new strategies
- Strategy-specific logic isolated
- Testable independently
- Runtime strategy selection

### 2.4 State Machine Pattern

Referee uses state machine for match orchestration:

```
START → WAITING_FOR_PLAYERS → ROUND_IN_PROGRESS → 
ROUND_COMPLETE → [MATCH_COMPLETE or next ROUND]
```

**Benefits**:
- Clear match flow
- Predictable state transitions
- Error recovery at each state
- Easy debugging

### 2.5 Facade Pattern

League SDK provides simplified interface to complex subsystems:

```python
class MCPServer:
    # Hides complexity of:
    # - HTTP server setup
    # - Protocol detection
    # - Authentication
    # - Error handling
    # - Logging
```

---

## 3. Component Architecture

### 3.1 League Manager Agent

**Responsibilities**:
- Player registration and authentication
- Referee registration
- Match scheduling (round-robin)
- Standings maintenance
- Match result aggregation

**Key Components**:
```
league_manager/
├── main.py              # Entry point, server setup
├── handlers.py          # Tool handlers (register, schedule, etc.)
├── scheduler.py         # Round-robin scheduling logic
└── tests/               # Unit tests
```

**Internal Architecture**:
```
[HTTP Request] → [MCPServer] → [Protocol Handler]
                                      ↓
                              [Route to Handler]
                                      ↓
                    ┌─────────────────┴─────────────────┐
                    ▼                                   ▼
            [Registration Handler]          [Standings Handler]
                    │                                   │
                    ▼                                   ▼
            [Token Manager]                    [League Repository]
                    │                                   │
                    ▼                                   ▼
            [Generate Token]                    [Update Standings]
```

### 3.2 Referee Agent

**Responsibilities**:
- Match invitation and coordination
- Move collection from players
- Game rule enforcement
- State validation
- Result determination and reporting

**Key Components**:
```
referee/
├── main.py              # Entry point, server setup
├── handlers.py          # Match orchestration handlers
├── game_even_odd.py     # Even/Odd game implementation
└── tests/               # Unit tests
```

**State Machine**:
```
┌───────────────────────────────────────────┐
│                  START                    │
└────────────────┬──────────────────────────┘
                 │
                 ▼
┌───────────────────────────────────────────┐
│         WAITING_FOR_PLAYERS               │
│  - Send invitations                       │
│  - Collect acceptances                    │
└────────────────┬──────────────────────────┘
                 │
                 ▼
┌───────────────────────────────────────────┐
│         ROUND_IN_PROGRESS                 │
│  - Request moves from both players        │
│  - Validate moves                         │
│  - Apply moves to game state              │
└────────────────┬──────────────────────────┘
                 │
                 ▼
┌───────────────────────────────────────────┐
│         ROUND_COMPLETE                    │
│  - Determine round winner                 │
│  - Update round scores                    │
│  - Check if match complete                │
└────────────────┬──────────────────────────┘
                 │
          ┌──────┴──────┐
          ▼             ▼
    [Next Round]  [MATCH_COMPLETE]
                        │
                        ▼
                  [Report Result]
```

### 3.3 Player Agent

**Responsibilities**:
- Accept match invitations
- Respond to move requests
- Execute strategy logic
- Handle game state updates

**Key Components**:
```
player/
├── main.py              # Entry point, server setup
├── handlers.py          # Move handlers
├── strategy_even_odd.py # Even/Odd strategy
└── tests/               # Unit tests
```

**Decision Flow**:
```
[Move Request] → [Handler] → [Strategy.decide_parity()]
                                      ↓
                              [Analyze game state]
                                      ↓
                              [Make decision]
                                      ↓
                              [Return: "even" or "odd"]
```

### 3.4 Shared SDK

**Core Modules**:

```
league_sdk/
├── mcp_server.py        # Base MCP server with dual protocol
├── protocol.py          # League.v2 message envelopes
├── auth.py              # Token generation & validation
├── errors.py            # Error codes & error messages
├── retry.py             # Retry policies & decorators
├── conversation.py      # Conversation ID tracking
├── config_loader.py     # Lazy-loading config system
├── config_models.py     # Dataclass models
├── repositories.py      # Data access layer
├── logger.py            # Structured JSON logging
└── game_interface.py    # Abstract game interface
```

**Module Dependencies**:
```
                    mcp_server.py
                         │
        ┌────────────────┼────────────────┐
        │                │                │
    protocol.py      auth.py         errors.py
        │                │                │
        │                │                │
    conversation.py  retry.py        logger.py
```

---

## 4. Communication Architecture

### 4.1 Protocol Stack

```
┌─────────────────────────────────────────┐
│        Application Layer                │
│  - JSON-RPC 2.0 (Legacy)               │
│  - League.v2 Protocol (Enhanced)       │
└────────────┬────────────────────────────┘
             │
┌────────────▼────────────────────────────┐
│        Transport Layer                  │
│  - HTTP/1.1                            │
│  - Content-Type: application/json      │
└────────────┬────────────────────────────┘
             │
┌────────────▼────────────────────────────┐
│        Network Layer                    │
│  - TCP/IP                              │
│  - Localhost (127.0.0.1)               │
└─────────────────────────────────────────┘
```

### 4.2 Message Flow Examples

**Player Registration (League.v2)**:
```
Player Agent                League Manager
     │                              │
     │  LEAGUE_REGISTER_REQUEST     │
     ├─────────────────────────────►│
     │                              │
     │  - Validate message          │
     │  - Check player not exists   │
     │  - Generate auth token       │
     │  - Store player info         │
     │                              │
     │  LEAGUE_REGISTER_RESPONSE    │
     │◄─────────────────────────────┤
     │  (includes auth_token)       │
     │                              │
```

**Match Play Flow**:
```
Referee          Player 1         Player 2        League Mgr
   │                 │                │                │
   │ GAME_INVITATION │                │                │
   ├────────────────►│                │                │
   │                 │ INVITATION_    │                │
   │◄────────────────┤   RESPONSE     │                │
   │                 │                │                │
   │                 │ GAME_INVITATION│                │
   │                 ├───────────────►│                │
   │                 │   INVITATION_  │                │
   │                 │◄───────────────┤   RESPONSE     │
   │                 │                │                │
   │  MOVE_REQUEST   │                │                │
   ├────────────────►│                │                │
   │                 │ MOVE_SUBMISSION│                │
   │◄────────────────┤                │                │
   │                 │                │                │
   │                 │  MOVE_REQUEST  │                │
   │                 ├───────────────►│                │
   │                 │   MOVE_        │                │
   │                 │◄───────────────┤  SUBMISSION    │
   │                 │                │                │
   │  [Determine winner]              │                │
   │                 │                │                │
   │  GAME_OVER      │                │                │
   ├────────────────►│                │                │
   │                 │    GAME_OVER   │                │
   │                 ├───────────────►│                │
   │                 │                │                │
   │  MATCH_RESULT_REPORT             │                │
   ├──────────────────────────────────┴───────────────►│
   │                 │                │   ACKNOWLEDGMENT│
   │◄────────────────────────────────────────────────────┤
```

### 4.3 Protocol Comparison

| Feature | JSON-RPC 2.0 | League.v2 |
|---------|--------------|-----------|
| **Format** | Simple RPC | Envelope structure |
| **Auth** | None | Token-based |
| **Timestamps** | Not required | UTC timestamps |
| **Conversation Tracking** | None | Conversation IDs |
| **Error Handling** | Basic codes | Structured (E001-E021) |
| **Retry Support** | No | Yes (retryable flag) |
| **Versioning** | None | Protocol version field |
| **Backward Compat** | N/A | Supports JSON-RPC |

---

## 5. Data Architecture

### 5.1 Storage Structure

```
SHARED/
├── config/                      # Static configuration
│   ├── system.json             # System settings
│   ├── agents/
│   │   └── agents_config.json  # Agent definitions
│   ├── games/
│   │   └── games_registry.json # Game types
│   └── leagues/
│       └── league_*.json       # League configs
│
├── data/                        # Runtime data
│   ├── leagues/
│   │   └── {league_id}/
│   │       └── standings.json   # Current standings
│   ├── matches/
│   │   └── {league_id}/
│   │       └── {match_id}.json  # Match results
│   └── players/
│       └── {player_id}/
│           └── history.json     # Player match history
│
└── logs/                        # Structured logs
    └── agents/
        └── {agent_id}.log.jsonl # JSONL format logs
```

### 5.2 Data Models

**Standings Model**:
```json
{
  "league_id": "league_2025_even_odd",
  "last_updated": "2025-12-31T10:30:00Z",
  "players": [
    {
      "player_id": "P01",
      "display_name": "Alice",
      "matches_played": 3,
      "wins": 2,
      "draws": 0,
      "losses": 1,
      "points": 6,
      "rank": 1
    }
  ]
}
```

**Match Result Model**:
```json
{
  "match_id": "R1M1",
  "league_id": "league_2025_even_odd",
  "player1_id": "P01",
  "player2_id": "P02",
  "winner_id": "P01",
  "timestamp": "2025-12-31T10:45:00Z",
  "rounds": [
    {
      "round": 1,
      "player1_choice": "even",
      "player2_choice": "odd",
      "result_value": 7,
      "winner": "P02"
    }
  ],
  "final_score": {"P01": 2, "P02": 1}
}
```

### 5.3 Configuration Management

**Loading Strategy**:
- **Lazy Loading**: Configs loaded on first access
- **Caching**: Configs cached in memory after load
- **Hot Reload**: Cache can be cleared for updates
- **Validation**: Parsed into dataclasses for type safety

**Configuration Hierarchy**:
```
system.json (global)
    ↓
defaults/ (agent type defaults)
    ↓
agents_config.json (specific agent overrides)
    ↓
environment variables (runtime overrides)
```

---

## 6. Deployment Architecture

### 6.1 Process Model

```
┌─────────────────────────────────────────────────────────┐
│                    Host Machine                         │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Process 1  │  │   Process 2  │  │   Process 3  │ │
│  │   League     │  │   Referee    │  │   Player P01 │ │
│  │   Manager    │  │   REF01      │  │              │ │
│  │  Port 8000   │  │  Port 8120   │  │  Port 8101   │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Process 4  │  │   Process 5  │  │   Process 6  │ │
│  │   Player P02 │  │   Player P03 │  │   Player P04 │ │
│  │  Port 8102   │  │  Port 8103   │  │  Port 8104   │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
│                                                          │
│  Shared Filesystem: SHARED/config/, SHARED/data/        │
└─────────────────────────────────────────────────────────┘
```

### 6.2 Port Allocation

| Component | Base Port | Range | Example |
|-----------|-----------|-------|---------|
| League Manager | 8000 | 8000 | league_manager:8000 |
| Referees | 8120 | 8120-8199 | referee_REF01:8120 |
| Players | 8101 | 8101-8199 | player_P01:8101 |

### 6.3 Startup Sequence

```bash
# 1. Start League Manager (must be first)
python agents/league_manager/main.py &

# 2. Start Referees (parallel)
python agents/referee/main.py --referee-id REF01 &

# 3. Start Players (parallel)
python agents/player/main.py --player-id P01 &
python agents/player/main.py --player-id P02 &
python agents/player/main.py --player-id P03 &
python agents/player/main.py --player-id P04 &

# 4. Wait for initialization
sleep 2

# 5. System ready
```

### 6.4 Shutdown Sequence

```bash
# 1. Stop accepting new requests (graceful)
# 2. Complete in-progress matches
# 3. Stop players
# 4. Stop referees
# 5. Stop league manager
# 6. Flush logs
```

---

## 7. Security Architecture

### 7.1 Authentication Flow

```
Player                    League Manager
  │                              │
  │  1. Register (no token)      │
  ├─────────────────────────────►│
  │                              │
  │  2. Generate Token           │
  │     tok_player_abc123...     │
  │◄─────────────────────────────┤
  │                              │
  │  3. All future requests      │
  │     include auth_token       │
  ├─────────────────────────────►│
  │                              │
  │  4. Validate token           │
  │     - Check exists           │
  │     - Check not expired      │
  │     - Check agent match      │
  │                              │
```

### 7.2 Token Structure

```
Format: tok_{agent_type}_{random_32_chars}

Example: tok_player_a7b3c9d2e1f4g5h6i8j9k0l1m2n3o4p5

Components:
- Prefix: "tok_" (identifier)
- Agent Type: "player", "referee", or "league_manager"
- Random: 32 character hex string (collision resistant)
```

### 7.3 Security Features

**Implemented**:
- ✅ Token-based authentication
- ✅ Token expiration (24 hour TTL)
- ✅ Agent type verification
- ✅ Token revocation support
- ✅ Conversation ID tracking

**Not Implemented** (future work):
- ❌ HTTPS/TLS encryption
- ❌ Token refresh mechanism
- ❌ Rate limiting
- ❌ IP whitelisting
- ❌ Request signing

### 7.4 Threat Model

**In Scope**:
- Unauthorized agent access
- Token theft/replay
- Message tampering
- Conversation hijacking

**Out of Scope**:
- Network-level attacks (local deployment)
- DDoS (single machine)
- Physical security
- Supply chain attacks

---

## 8. Design Decisions

### 8.1 Why HTTP instead of WebSockets?

**Decision**: Use HTTP REST-like calls

**Rationale**:
- Simpler implementation
- Better debugging (curl, Postman)
- Stateless requests (better for testing)
- MCP specification uses HTTP
- Request/response pattern fits use case

**Trade-offs**:
- Higher latency per message
- No server push (polling needed)
- More overhead per request

### 8.2 Why JSON Files instead of Database?

**Decision**: Use JSON file storage

**Rationale**:
- Simplicity for educational project
- Human-readable data
- Easy version control
- No setup required
- Sufficient for small scale

**Trade-offs**:
- Not suitable for high concurrency
- Limited query capabilities
- Manual file locking needed
- No ACID transactions

### 8.3 Why Dual Protocol Support?

**Decision**: Support both JSON-RPC 2.0 and League.v2

**Rationale**:
- Backward compatibility
- Gradual migration path
- Demonstrate protocol evolution
- MCP baseline is JSON-RPC 2.0
- Enhanced features in League.v2

**Implementation**:
- Protocol detection in first handler
- Shared handler functions
- Response format adaptation

### 8.4 Why Repository Pattern?

**Decision**: Abstract data access through repositories

**Rationale**:
- Separation of concerns
- Easy to switch storage backend
- Testability (mock repositories)
- Consistent API across agents

**Alternative Considered**: Direct file I/O in handlers
- Rejected due to code duplication

### 8.5 Why Independent Processes vs Threads?

**Decision**: Run agents as separate processes

**Rationale**:
- True isolation (fault tolerance)
- Independent deployment/restart
- Realistic distributed system simulation
- Each has own Flask server
- Scales horizontally

**Trade-offs**:
- Higher resource usage
- Inter-process communication overhead
- More complex orchestration

### 8.6 Why Dataclasses vs Dictionaries?

**Decision**: Use Python dataclasses for models

**Rationale**:
- Type safety
- IDE autocomplete
- Validation at creation
- Clear structure
- Better documentation

**Example**:
```python
@dataclass
class PlayerConfig:
    player_id: str
    display_name: str
    port: int
    strategy: str = "even_odd"
```

---

## Conclusion

The architecture is designed for:
- **Modularity**: Independent components
- **Extensibility**: Easy to add games/strategies
- **Testability**: Each component tested independently
- **Observability**: Comprehensive logging
- **Reliability**: Error handling and retry policies
- **Simplicity**: Clear patterns and structure

The system successfully demonstrates distributed agent coordination, protocol design, and game-agnostic architecture while maintaining educational clarity.

---

**Document Version**: 1.0  
**Last Updated**: December 31, 2025  
**Status**: Final for Submission

