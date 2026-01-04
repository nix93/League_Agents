# Quick Start Guide

This guide covers both the **legacy JSON-RPC 2.0** protocol and the new **league.v2** protocol.

## Protocol Selection

The system supports two communication protocols:

1. **JSON-RPC 2.0** (Legacy) - Simple request/response pattern
2. **League.v2** (Recommended) - Enhanced protocol with authentication, conversation tracking, and error handling

All examples below show both protocols. Choose league.v2 for new implementations.

## 1. Installation

```bash
# Install the SDK
cd SHARED/league_sdk
python3 -m pip install -e .

# Install dependencies
python3 -m pip install -r ../../requirements.txt
```

**Note:** We use `python3 -m pip` for reliability across all platforms (Windows, macOS, Linux).

## 2. Start the System

```bash
# From project root
./scripts/start_all.sh
```

This starts:
- League Manager: http://localhost:8000/mcp
- Referee REF01: http://localhost:8120/mcp
- Players P01-P04: http://localhost:8101-8104/mcp

## 3. Test Communication

### Option A: Legacy JSON-RPC 2.0

#### Initialize League Manager
```bash
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "initialize",
    "id": 1
  }'
```

#### Register a Player (JSON-RPC)
```bash
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "tools/call",
    "params": {
      "name": "register_player",
      "arguments": {
        "player_id": "P01",
        "league_id": "league_2025_even_odd"
      }
    },
    "id": 3
  }'
```

### Option B: League.v2 Protocol (Recommended)

#### Register a Player (League.v2)
```bash
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "protocol": "league.v2",
    "message_type": "LEAGUE_REGISTER_REQUEST",
    "sender": "player:P01",
    "timestamp": "2025-12-30T10:30:00.000Z",
    "conversation_id": "conv-reg-p01-001",
    "league_id": "league_2025_even_odd",
    "payload": {
      "player_meta": {
        "display_name": "Agent Alpha",
        "version": "1.0.0",
        "protocol_version": "2.1.0",
        "game_types": ["even_odd"]
      }
    }
  }'
```

**Response (with auth token):**
```json
{
  "protocol": "league.v2",
  "message_type": "LEAGUE_REGISTER_RESPONSE",
  "sender": "league_manager",
  "timestamp": "2025-12-30T10:30:00.123Z",
  "conversation_id": "conv-reg-p01-001",
  "payload": {
    "status": "ACCEPTED",
    "player_id": "P01",
    "display_name": "Agent Alpha",
    "auth_token": "tok_player_abc123def456...",
    "league_id": "league_2025_even_odd"
  }
}
```

#### Get Standings (League.v2)
```bash
# Save your auth token from registration
AUTH_TOKEN="tok_player_abc123def456..."

curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d "{
    \"protocol\": \"league.v2\",
    \"message_type\": \"STANDINGS_REQUEST\",
    \"sender\": \"player:P01\",
    \"timestamp\": \"$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)\",
    \"conversation_id\": \"conv-gen-001\",
    \"auth_token\": \"$AUTH_TOKEN\",
    \"league_id\": \"league_2025_even_odd\",
    \"payload\": {}
  }"
```

## 4. League.v2 Protocol Examples

### Player Registration Flow

1. **Player sends registration request:**
```json
{
  "protocol": "league.v2",
  "message_type": "LEAGUE_REGISTER_REQUEST",
  "sender": "player:P01",
  "timestamp": "2025-12-30T10:30:00.000Z",
  "conversation_id": "conv-reg-p01-001",
  "league_id": "league_2025_even_odd",
  "payload": {
    "player_meta": {
      "display_name": "Agent Alpha",
      "version": "1.0.0",
      "protocol_version": "2.1.0",
      "game_types": ["even_odd"]
    }
  }
}
```

2. **League Manager responds with auth token:**
```json
{
  "protocol": "league.v2",
  "message_type": "LEAGUE_REGISTER_RESPONSE",
  "sender": "league_manager",
  "timestamp": "2025-12-30T10:30:00.123Z",
  "conversation_id": "conv-reg-p01-001",
  "payload": {
    "status": "ACCEPTED",
    "player_id": "P01",
    "auth_token": "tok_player_abc123...",
    "league_id": "league_2025_even_odd"
  }
}
```

3. **All future messages include auth_token:**
```json
{
  "protocol": "league.v2",
  "message_type": "STANDINGS_REQUEST",
  "sender": "player:P01",
  "timestamp": "2025-12-30T10:31:00.000Z",
  "conversation_id": "conv-gen-001",
  "auth_token": "tok_player_abc123...",
  "league_id": "league_2025_even_odd",
  "payload": {}
}
```

### Match Flow (League.v2)

1. **Referee invites player to match:**
```json
{
  "protocol": "league.v2",
  "message_type": "GAME_INVITATION",
  "sender": "referee:REF01",
  "timestamp": "2025-12-30T10:32:00.000Z",
  "conversation_id": "conv-match-r1m1-001",
  "auth_token": "tok_referee_xyz789...",
  "league_id": "league_2025_even_odd",
  "match_id": "R1M1",
  "payload": {
    "opponent_id": "P02",
    "game_type": "even_odd"
  }
}
```

2. **Player accepts invitation:**
```json
{
  "protocol": "league.v2",
  "message_type": "GAME_INVITATION_RESPONSE",
  "sender": "player:P01",
  "timestamp": "2025-12-30T10:32:01.000Z",
  "conversation_id": "conv-match-r1m1-001",
  "auth_token": "tok_player_abc123...",
  "league_id": "league_2025_even_odd",
  "match_id": "R1M1",
  "payload": {
    "status": "ACCEPTED",
    "player_id": "P01"
  }
}
```

3. **Referee requests move:**
```json
{
  "protocol": "league.v2",
  "message_type": "MOVE_REQUEST",
  "sender": "referee:REF01",
  "timestamp": "2025-12-30T10:32:10.000Z",
  "conversation_id": "conv-match-r1m1-002",
  "auth_token": "tok_referee_xyz789...",
  "league_id": "league_2025_even_odd",
  "match_id": "R1M1",
  "payload": {
    "game_state": {
      "round": 1,
      "status": "waiting_for_moves"
    }
  }
}
```

4. **Player submits move:**
```json
{
  "protocol": "league.v2",
  "message_type": "MOVE_SUBMISSION",
  "sender": "player:P01",
  "timestamp": "2025-12-30T10:32:11.000Z",
  "conversation_id": "conv-match-r1m1-002",
  "auth_token": "tok_player_abc123...",
  "league_id": "league_2025_even_odd",
  "match_id": "R1M1",
  "payload": {
    "move": {
      "parity_choice": "even",
      "fingers": 3
    },
    "player_id": "P01"
  }
}
```

5. **Referee sends move result:**
```json
{
  "protocol": "league.v2",
  "message_type": "MOVE_RESULT",
  "sender": "referee:REF01",
  "timestamp": "2025-12-30T10:32:12.000Z",
  "conversation_id": "conv-match-r1m1-002",
  "auth_token": "tok_referee_xyz789...",
  "league_id": "league_2025_even_odd",
  "match_id": "R1M1",
  "payload": {
    "status": "ACCEPTED",
    "game_state": {
      "round": 1,
      "status": "round_complete",
      "round_winner": "P01"
    }
  }
}
```

6. **Match ends - Referee sends game over:**
```json
{
  "protocol": "league.v2",
  "message_type": "GAME_OVER",
  "sender": "referee:REF01",
  "timestamp": "2025-12-30T10:33:00.000Z",
  "conversation_id": "conv-match-r1m1-010",
  "auth_token": "tok_referee_xyz789...",
  "league_id": "league_2025_even_odd",
  "match_id": "R1M1",
  "payload": {
    "winner_id": "P01",
    "reason": "Best of 3 rounds won",
    "final_state": {
      "rounds_won": {"P01": 2, "P02": 1}
    }
  }
}
```

### Error Handling Example

**Invalid move submission (missing auth token):**
```json
{
  "protocol": "league.v2",
  "message_type": "LEAGUE_ERROR",
  "sender": "league_manager",
  "timestamp": "2025-12-30T10:35:00.000Z",
  "conversation_id": "conv-match-r1m1-005",
  "error_code": "E011",
  "error_name": "AUTH_TOKEN_MISSING",
  "error_description": "Authentication token required but not provided",
  "context": {
    "message_type": "MOVE_SUBMISSION"
  },
  "retryable": false
}
```

**Retryable timeout error:**
```json
{
  "protocol": "league.v2",
  "message_type": "GAME_ERROR",
  "sender": "referee:REF01",
  "timestamp": "2025-12-30T10:36:00.000Z",
  "conversation_id": "conv-match-r1m1-006",
  "match_id": "R1M1",
  "error_code": "E001",
  "error_name": "TIMEOUT_ERROR",
  "error_description": "Response not received within timeout period",
  "context": {
    "player_id": "P02",
    "timeout_sec": 30
  },
  "retryable": true,
  "retry_count": 1,
  "max_retries": 3
}
```

## 5. Run a Complete League (Legacy JSON-RPC)

### Register all players
```bash
for player in P01 P02 P03 P04; do
  curl -X POST http://localhost:8000/mcp \
    -H "Content-Type: application/json" \
    -d "{
      \"jsonrpc\": \"2.0\",
      \"method\": \"tools/call\",
      \"params\": {
        \"name\": \"register_player\",
        \"arguments\": {
          \"player_id\": \"$player\",
          \"league_id\": \"league_2025_even_odd\"
        }
      },
      \"id\": 1
    }"
done
```

### Start the league
```bash
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "tools/call",
    "params": {
      "name": "start_league",
      "arguments": {
        "league_id": "league_2025_even_odd"
      }
    },
    "id": 6
  }'
```

## 6. Run Tests

```bash
# All tests
./scripts/run_tests.sh

# SDK tests only
cd SHARED/league_sdk
python -m pytest tests/ -v

# Integration tests (requires agents running)
python -m pytest tests/integration/ -v
```

## 7. Stop the System

```bash
./scripts/stop_all.sh
```

## 8. View Logs

```bash
# League Manager logs
tail -f SHARED/logs/agents/league_manager.log.jsonl | jq

# Referee logs
tail -f SHARED/logs/agents/referee_REF01.log.jsonl | jq

# Player logs
tail -f SHARED/logs/agents/player_P01.log.jsonl | jq
```

## 9. Inspect Data

```bash
# Standings
cat SHARED/data/leagues/league_2025_even_odd/standings.json | jq

# Match results
ls SHARED/data/matches/league_2025_even_odd/

# Player history
cat SHARED/data/players/P01/history.json | jq
```

## Troubleshooting

### Port already in use
```bash
# Find process using port 8000
lsof -i :8000

# Kill process
kill <PID>
```

### Agent won't start
Check logs in `SHARED/logs/agents/` for error details.

### Tests failing
Ensure all agents are running before integration tests:
```bash
./scripts/start_all.sh
sleep 5  # Wait for agents to initialize
./scripts/run_tests.sh
```

## Next Steps

### For Legacy JSON-RPC Users
- Continue using existing code as-is (fully supported)
- Consider migrating to league.v2 for enhanced features

### For League.v2 Protocol Users
- Implement authentication token storage
- Handle conversation IDs for message threading
- Implement retry logic for retryable errors
- Validate UTC timestamps on all messages
- Use structured error codes for debugging

### General
- Modify player strategies in `agents/player/strategy_even_odd.py`
- Add new games by implementing `GameInterface`
- Integrate LLM for intelligent player decisions
- Build a web UI for visualization
- Explore the comprehensive test suite in `SHARED/league_sdk/tests/`

For detailed protocol specifications, see the PDF documentation in the project root.

