# HW7 - Design Document

**Author**: Nitay C.  
**Date**: December 31, 2025  
**Project**: MCP Multi-Agent League System

---

## Table of Contents

1. [Design Overview](#design-overview)
2. [Protocol Design](#protocol-design)
3. [Component Design](#component-design)
4. [Game Design](#game-design)
5. [Data Design](#data-design)
6. [Error Handling Design](#error-handling-design)
7. [Testing Design](#testing-design)
8. [Future Enhancements](#future-enhancements)

---

## 1. Design Overview

### 1.1 Design Goals

1. **Modularity**: Each agent should be independent and reusable
2. **Extensibility**: Easy to add new games without changing core protocol
3. **Reliability**: Handle failures gracefully with retry mechanisms
4. **Observability**: Comprehensive logging for debugging
5. **Simplicity**: Clear, maintainable code structure
6. **Standards Compliance**: Follow MCP specification

### 1.2 Design Constraints

- **Single Machine Deployment**: All agents run on localhost
- **File-Based Storage**: No external database required
- **Python 3.10+**: Leverage modern Python features
- **Synchronous Communication**: HTTP request/response pattern
- **Educational Focus**: Prioritize clarity over optimization

### 1.3 Quality Attributes

| Attribute | Priority | Design Strategy |
|-----------|----------|-----------------|
| **Reliability** | High | Error codes, retries, validation |
| **Maintainability** | High | Clear patterns, documentation |
| **Testability** | High | Unit tests, mocks, integration tests |
| **Performance** | Medium | Adequate for educational use |
| **Scalability** | Low | Single machine deployment |
| **Security** | Medium | Token auth, basic validation |

---

## 2. Protocol Design

### 2.1 Message Envelope Design (League.v2)

**Purpose**: Standardize all agent communication with metadata

**Structure**:
```json
{
  "protocol": "league.v2",
  "message_type": "MOVE_SUBMISSION",
  "sender": "player:P01",
  "timestamp": "2025-12-31T10:30:00.000Z",
  "conversation_id": "conv-match-r1m1-005",
  "auth_token": "tok_player_abc123...",
  "league_id": "league_2025_even_odd",
  "match_id": "R1M1",
  "round_id": 1,
  "payload": {
    "move": {"parity_choice": "even", "fingers": 3}
  }
}
```

**Design Decisions**:

1. **Required Fields** (always present):
   - `protocol`: Version negotiation
   - `message_type`: Route to correct handler
   - `sender`: Identity tracking
   - `timestamp`: UTC for ordering and debugging

2. **Optional Fields** (context-dependent):
   - `auth_token`: After registration
   - `conversation_id`: For message threading
   - `league_id`, `match_id`, `round_id`: Scope identifiers

3. **Payload** (message-specific data):
   - Flexible structure per message type
   - Validated by receiving handler

**Why This Design?**
- ✅ Self-describing messages
- ✅ Easy routing based on message_type
- ✅ Conversation tracking built-in
- ✅ Authentication integrated
- ✅ Extensible without breaking changes

### 2.2 Error Code Design

**Philosophy**: Structured, actionable error reporting

**Code Structure**: `E{number:03d}`
- E001-E010: Communication errors (retryable)
- E011-E020: Protocol/auth errors (non-retryable)

**Error Object**:
```json
{
  "protocol": "league.v2",
  "message_type": "LEAGUE_ERROR",
  "error_code": "E011",
  "error_name": "AUTH_TOKEN_MISSING",
  "error_description": "Authentication token required",
  "context": {"message_type": "MOVE_SUBMISSION"},
  "retryable": false,
  "retry_count": 0,
  "max_retries": 3
}
```

**Design Features**:
- **Error Code**: Machine-readable identifier
- **Error Name**: Human-readable name
- **Description**: Helpful error message
- **Context**: Additional debug info
- **Retryable Flag**: Tells client if retry makes sense
- **Retry Metadata**: For exponential backoff

**Example Error Catalog**:

| Code | Name | Retryable | Use Case |
|------|------|-----------|----------|
| E001 | TIMEOUT_ERROR | Yes | Network delay |
| E003 | MISSING_REQUIRED_FIELD | No | Invalid message |
| E005 | PLAYER_NOT_REGISTERED | No | Unknown player |
| E009 | CONNECTION_ERROR | Yes | Server unavailable |
| E011 | AUTH_TOKEN_MISSING | No | No token provided |
| E012 | AUTH_TOKEN_INVALID | No | Bad token |
| E021 | INVALID_TIMESTAMP | No | Wrong format |

### 2.3 Conversation ID Design

**Purpose**: Thread related messages together

**Format**: `conv-{type}-{context}-{sequence}`

**Examples**:
```
conv-reg-p01-001           # Player P01 registration
conv-match-r1m1-005        # Round 1, Match 1, message 5
conv-gen-123               # General conversation
conv-round-r1m1-r2-003     # Round 2 of match R1M1
```

**Generation Strategy**:
- **Registration**: `generate_registration_id(agent_id)`
- **Match**: `generate_match_id(match_id, sequence)`
- **Round**: `generate_round_id(match_id, round_num, sequence)`
- **General**: `generate_general_id()`

**Design Benefits**:
- ✅ Easy to trace message flow
- ✅ Logical grouping
- ✅ Debugging aid
- ✅ Support for concurrent conversations

### 2.4 Authentication Design

**Token Generation**:
```python
def generate_token(agent_id: str, agent_type: str) -> str:
    random_part = secrets.token_hex(16)  # 32 chars
    return f"tok_{agent_type}_{random_part}"
```

**Token Lifecycle**:
```
1. Registration → Generate token → Store with TTL
2. Every request → Validate token → Check expiry
3. After TTL → Token expires → Re-register needed
4. On logout → Revoke token → Remove from storage
```

**Token Storage**:
```python
{
  "tok_player_abc123...": {
    "agent_id": "P01",
    "agent_type": "player",
    "created_at": "2025-12-31T10:00:00Z",
    "expires_at": "2026-01-01T10:00:00Z"
  }
}
```

**Security Properties**:
- **Unpredictable**: 32 character hex (128-bit entropy)
- **Scoped**: Agent type embedded
- **Time-limited**: 24 hour TTL
- **Revocable**: Can be invalidated
- **Stateless**: No session state needed

---

## 3. Component Design

### 3.1 League Manager Design

**Core Responsibilities**:
1. Maintain player registry
2. Maintain referee registry
3. Generate match schedules
4. Track league standings
5. Process match results

**State Management**:
```python
# In-memory state
registered_players: Dict[str, PlayerInfo]
registered_referees: Dict[str, RefereeInfo]
active_tokens: Dict[str, TokenInfo]

# Persistent state (files)
standings: SHARED/data/leagues/{league_id}/standings.json
```

**Key Algorithms**:

**Round-Robin Scheduling**:
```python
def generate_round_robin(players: List[str]) -> List[Tuple[str, str]]:
    """
    For N players, generate N-1 rounds where each player
    plays every other player exactly once.
    
    Algorithm: Rotating table method
    """
    n = len(players)
    matches = []
    
    for round in range(n - 1):
        for i in range(n // 2):
            p1_idx = i
            p2_idx = n - 1 - i
            
            if p1_idx != p2_idx:
                matches.append((
                    players[p1_idx],
                    players[p2_idx],
                    round + 1
                ))
        
        # Rotate players (keep first fixed)
        players = [players[0]] + [players[-1]] + players[1:-1]
    
    return matches
```

**Standings Calculation**:
```python
def update_standings(league_id: str, match_result: Dict):
    """
    Update standings based on match result.
    
    Scoring: Win=3pts, Draw=1pt, Loss=0pts
    Tiebreaker: Head-to-head, then goal difference
    """
    standings = load_standings(league_id)
    
    for player_id, result in match_result.items():
        player = standings.get_player(player_id)
        player.matches_played += 1
        
        if result == "win":
            player.wins += 1
            player.points += 3
        elif result == "draw":
            player.draws += 1
            player.points += 1
        else:  # loss
            player.losses += 1
    
    # Sort by points (descending)
    standings.sort(key=lambda p: p.points, reverse=True)
    
    # Assign ranks
    for rank, player in enumerate(standings, start=1):
        player.rank = rank
    
    save_standings(league_id, standings)
```

**Handler Design Pattern**:
```python
def handle_register_player(payload: Dict) -> Dict:
    """
    Pattern used for all handlers:
    1. Validate input
    2. Check preconditions
    3. Perform operation
    4. Update state
    5. Return response
    """
    # 1. Validate
    player_id = payload.get("player_id")
    if not player_id:
        raise LeagueError(E003, "Missing player_id")
    
    # 2. Check preconditions
    if player_id in registered_players:
        raise LeagueError(E006, "Player already registered")
    
    # 3. Perform operation
    token = token_manager.generate_token(player_id, "player")
    
    # 4. Update state
    registered_players[player_id] = PlayerInfo(...)
    
    # 5. Return response
    return {
        "status": "ACCEPTED",
        "player_id": player_id,
        "auth_token": token
    }
```

### 3.2 Referee Agent Design

**State Machine Implementation**:

```python
class MatchState(Enum):
    WAITING_FOR_PLAYERS = "waiting_for_players"
    ROUND_IN_PROGRESS = "round_in_progress"
    ROUND_COMPLETE = "round_complete"
    MATCH_COMPLETE = "match_complete"

class Match:
    def __init__(self, match_id, player1_id, player2_id, game_type):
        self.match_id = match_id
        self.player1_id = player1_id
        self.player2_id = player2_id
        self.game_type = game_type
        self.state = MatchState.WAITING_FOR_PLAYERS
        self.game = self._load_game(game_type)
        self.game_state = None
        self.rounds_won = {player1_id: 0, player2_id: 0}
    
    def start_match(self):
        """Transition: WAITING_FOR_PLAYERS → ROUND_IN_PROGRESS"""
        if self.state != MatchState.WAITING_FOR_PLAYERS:
            raise InvalidStateTransition()
        
        self.game_state = self.game.initialize_game([
            self.player1_id, self.player2_id
        ])
        self.state = MatchState.ROUND_IN_PROGRESS
    
    def process_moves(self, moves: Dict[str, Any]):
        """Process moves and transition state"""
        if self.state != MatchState.ROUND_IN_PROGRESS:
            raise InvalidStateTransition()
        
        # Validate and apply moves
        for player_id, move in moves.items():
            self.game.validate_move(self.game_state, player_id, move)
            self.game.apply_move(self.game_state, player_id, move)
        
        # Check if round is over
        is_over, winner = self.game.check_game_over(self.game_state)
        
        if is_over:
            if winner:
                self.rounds_won[winner] += 1
            
            # Check if match is complete (best of 3)
            if max(self.rounds_won.values()) >= 2:
                self.state = MatchState.MATCH_COMPLETE
            else:
                self.state = MatchState.ROUND_COMPLETE
                # Prepare for next round
                self.game_state = self.game.initialize_game([
                    self.player1_id, self.player2_id
                ])
```

**Move Collection Strategy**:

```python
async def collect_moves(self, match_id: str) -> Dict[str, Any]:
    """
    Collect moves from both players simultaneously.
    
    Strategy:
    1. Send MOVE_REQUEST to both players
    2. Collect responses with timeout
    3. If timeout, retry up to max_retries
    4. If still timeout, forfeit for that player
    """
    match = self.matches[match_id]
    moves = {}
    
    # Request moves concurrently
    tasks = [
        self._request_move(match.player1_id, match.game_state),
        self._request_move(match.player2_id, match.game_state)
    ]
    
    try:
        results = await asyncio.gather(*tasks, timeout=30.0)
        moves[match.player1_id] = results[0]
        moves[match.player2_id] = results[1]
    except asyncio.TimeoutError:
        # Handle timeout (forfeit logic)
        pass
    
    return moves
```

### 3.3 Player Agent Design

**Strategy Interface**:

```python
class GameStrategy(ABC):
    """Abstract base class for game strategies"""
    
    @abstractmethod
    def decide_move(self, game_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Decide next move based on game state.
        
        Args:
            game_state: Current game state from referee
        
        Returns:
            move: Dictionary containing move decision
        """
        pass
    
    @abstractmethod
    def get_strategy_name(self) -> str:
        """Return human-readable strategy name"""
        pass
```

**Even/Odd Strategy Implementation**:

```python
class EvenOddStrategy(GameStrategy):
    """
    Strategy for Even/Odd game.
    
    Logic:
    - Choose parity randomly (50/50)
    - Choose fingers randomly (1-5)
    
    Future: Could use opponent history, statistical analysis, etc.
    """
    
    def __init__(self, player_id: str):
        self.player_id = player_id
        self.match_history = []
    
    def decide_move(self, game_state: Dict[str, Any]) -> Dict[str, Any]:
        """Decide parity and fingers for this round"""
        
        # Analyze game state
        round_num = game_state.get("round", 1)
        opponent_id = self._get_opponent(game_state)
        
        # Make decision
        parity = self._decide_parity(game_state)
        fingers = self._decide_fingers(game_state)
        
        # Log decision internally
        self.match_history.append({
            "round": round_num,
            "parity": parity,
            "fingers": fingers
        })
        
        return {
            "parity_choice": parity,
            "fingers": fingers
        }
    
    def _decide_parity(self, game_state: Dict) -> str:
        """
        Decide "even" or "odd".
        
        Current: Random choice
        Future: Analyze opponent patterns
        """
        return random.choice(["even", "odd"])
    
    def _decide_fingers(self, game_state: Dict) -> int:
        """
        Decide how many fingers (1-5).
        
        Current: Random choice
        Future: Optimize based on parity choice
        """
        return random.randint(1, 5)
    
    def get_strategy_name(self) -> str:
        return "RandomEvenOddStrategy"
```

**Handler Design**:

```python
def handle_game_invitation(envelope: MessageEnvelope) -> Dict:
    """Accept all game invitations"""
    
    match_id = envelope.match_id
    opponent_id = envelope.payload.get("opponent_id")
    game_type = envelope.payload.get("game_type")
    
    # Log invitation
    logger.log("INFO", "game_invitation_received",
               match_id=match_id, opponent=opponent_id)
    
    # Always accept (for now)
    return {
        "status": "ACCEPTED",
        "player_id": player_id
    }

def handle_move_request(envelope: MessageEnvelope) -> Dict:
    """Process move request from referee"""
    
    match_id = envelope.match_id
    game_state = envelope.payload.get("game_state")
    
    # Use strategy to decide move
    strategy = self._get_strategy(game_state.get("game_type"))
    move = strategy.decide_move(game_state)
    
    # Log decision
    logger.log("INFO", "move_decided",
               match_id=match_id, move=move)
    
    return {
        "move": move,
        "player_id": player_id
    }
```

---

## 4. Game Design

### 4.1 Game Interface Design

**Purpose**: Abstract game rules from protocol logic

```python
class GameInterface(ABC):
    """
    Abstract interface that all games must implement.
    Allows referee to be game-agnostic.
    """
    
    @abstractmethod
    def initialize_game(self, players: List[str]) -> Dict[str, Any]:
        """
        Initialize game state for a new game.
        
        Returns:
            game_state: Initial state dictionary
        """
        pass
    
    @abstractmethod
    def validate_move(
        self, 
        game_state: Dict[str, Any],
        player_id: str,
        move: Dict[str, Any]
    ) -> bool:
        """
        Validate if a move is legal.
        
        Raises:
            InvalidMoveError: If move is illegal
        """
        pass
    
    @abstractmethod
    def apply_move(
        self,
        game_state: Dict[str, Any],
        player_id: str,
        move: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Apply move to game state.
        
        Returns:
            updated_game_state: New state after move
        """
        pass
    
    @abstractmethod
    def check_game_over(
        self,
        game_state: Dict[str, Any]
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if game is over and determine winner.
        
        Returns:
            (is_over, winner_id or None for draw)
        """
        pass
    
    @abstractmethod
    def get_legal_moves(
        self,
        game_state: Dict[str, Any],
        player_id: str
    ) -> List[Dict[str, Any]]:
        """
        Get all legal moves for a player.
        
        Returns:
            List of legal move dictionaries
        """
        pass
    
    @abstractmethod
    def get_game_state_for_player(
        self,
        game_state: Dict[str, Any],
        player_id: str
    ) -> Dict[str, Any]:
        """
        Get player-specific view of game state.
        Hides opponent's hidden information.
        
        Returns:
            Filtered game state for player
        """
        pass
```

### 4.2 Even/Odd Game Implementation

**Game Rules**:
1. Two players choose "even" or "odd" (must differ)
2. Both players show 1-5 fingers
3. Sum the fingers
4. If sum parity matches player's choice → player wins
5. Best of 3 rounds wins the match

**Implementation**:

```python
class EvenOddGame(GameInterface):
    """Even/Odd game implementation"""
    
    def initialize_game(self, players: List[str]) -> Dict[str, Any]:
        return {
            "game_type": "even_odd",
            "players": players,
            "round": 1,
            "max_rounds": 3,
            "rounds_won": {p: 0 for p in players},
            "current_moves": {},
            "round_history": [],
            "status": "waiting_for_moves"
        }
    
    def validate_move(
        self,
        game_state: Dict[str, Any],
        player_id: str,
        move: Dict[str, Any]
    ) -> bool:
        # Check required fields
        if "parity_choice" not in move:
            raise InvalidMoveError("Missing parity_choice")
        if "fingers" not in move:
            raise InvalidMoveError("Missing fingers")
        
        # Validate parity choice
        parity = move["parity_choice"]
        if parity not in ["even", "odd"]:
            raise InvalidMoveError(f"Invalid parity: {parity}")
        
        # Validate fingers
        fingers = move["fingers"]
        if not isinstance(fingers, int) or fingers < 1 or fingers > 5:
            raise InvalidMoveError(f"Invalid fingers: {fingers}")
        
        # Check if other player chose different parity
        other_moves = game_state.get("current_moves", {})
        for other_player, other_move in other_moves.items():
            if other_player != player_id:
                if other_move.get("parity_choice") == parity:
                    raise InvalidMoveError(
                        "Players must choose different parities"
                    )
        
        return True
    
    def apply_move(
        self,
        game_state: Dict[str, Any],
        player_id: str,
        move: Dict[str, Any]
    ) -> Dict[str, Any]:
        game_state["current_moves"][player_id] = move
        
        # If both players moved, evaluate round
        if len(game_state["current_moves"]) == 2:
            self._evaluate_round(game_state)
        
        return game_state
    
    def _evaluate_round(self, game_state: Dict[str, Any]):
        """Determine round winner"""
        moves = game_state["current_moves"]
        player_ids = list(moves.keys())
        
        # Calculate sum
        total = sum(moves[pid]["fingers"] for pid in player_ids)
        actual_parity = "even" if total % 2 == 0 else "odd"
        
        # Determine winner
        winner = None
        for player_id in player_ids:
            if moves[player_id]["parity_choice"] == actual_parity:
                winner = player_id
                game_state["rounds_won"][player_id] += 1
                break
        
        # Record history
        game_state["round_history"].append({
            "round": game_state["round"],
            "moves": dict(moves),
            "total": total,
            "actual_parity": actual_parity,
            "winner": winner
        })
        
        # Prepare for next round or end game
        game_state["current_moves"] = {}
        if max(game_state["rounds_won"].values()) >= 2:
            game_state["status"] = "complete"
        else:
            game_state["round"] += 1
            game_state["status"] = "waiting_for_moves"
    
    def check_game_over(
        self,
        game_state: Dict[str, Any]
    ) -> Tuple[bool, Optional[str]]:
        if game_state["status"] == "complete":
            # Find winner (player with most rounds won)
            rounds_won = game_state["rounds_won"]
            winner = max(rounds_won, key=rounds_won.get)
            
            # Check for draw (shouldn't happen in best-of-3)
            if rounds_won[winner] == rounds_won[
                [p for p in rounds_won if p != winner][0]
            ]:
                return (True, None)  # Draw
            
            return (True, winner)
        
        return (False, None)
    
    def get_legal_moves(
        self,
        game_state: Dict[str, Any],
        player_id: str
    ) -> List[Dict[str, Any]]:
        """Generate all possible moves"""
        moves = []
        
        # Determine available parities
        current_moves = game_state.get("current_moves", {})
        other_player_parity = None
        
        for pid, move in current_moves.items():
            if pid != player_id:
                other_player_parity = move.get("parity_choice")
        
        # Generate moves
        parities = ["even", "odd"]
        if other_player_parity:
            # Must choose opposite
            parities = [p for p in parities if p != other_player_parity]
        
        for parity in parities:
            for fingers in range(1, 6):
                moves.append({
                    "parity_choice": parity,
                    "fingers": fingers
                })
        
        return moves
    
    def get_game_state_for_player(
        self,
        game_state: Dict[str, Any],
        player_id: str
    ) -> Dict[str, Any]:
        """Return state without opponent's current move"""
        player_state = dict(game_state)
        
        # Hide opponent's current move
        if "current_moves" in player_state:
            player_state["current_moves"] = {
                pid: move
                for pid, move in game_state["current_moves"].items()
                if pid == player_id
            }
        
        return player_state
```

---

## 5. Data Design

### 5.1 Configuration Schema

**System Configuration** (`SHARED/config/system.json`):
```json
{
  "network": {
    "league_manager_host": "127.0.0.1",
    "league_manager_port": 8000,
    "referee_base_port": 8120,
    "player_base_port": 8101,
    "request_timeout_sec": 30,
    "connection_timeout_sec": 5
  },
  "security": {
    "enable_auth": true,
    "token_ttl_hours": 24,
    "max_failed_attempts": 3
  },
  "protocol": {
    "version": "2.1.0",
    "min_version": "2.0.0",
    "require_utc_timestamps": true,
    "max_retries": 3,
    "retry_delay_sec": 2.0
  },
  "logging": {
    "level": "INFO",
    "format": "json",
    "log_to_file": true,
    "log_dir": "SHARED/logs/agents"
  }
}
```

**Agent Configuration** (`SHARED/config/agents/agents_config.json`):
```json
{
  "referees": [
    {
      "referee_id": "REF01",
      "display_name": "Referee One",
      "port": 8120,
      "supported_games": ["even_odd"],
      "max_concurrent_matches": 5
    }
  ],
  "players": [
    {
      "player_id": "P01",
      "display_name": "Alice",
      "port": 8101,
      "strategy": "even_odd_random",
      "game_types": ["even_odd"]
    },
    {
      "player_id": "P02",
      "display_name": "Bob",
      "port": 8102,
      "strategy": "even_odd_random",
      "game_types": ["even_odd"]
    }
  ]
}
```

**League Configuration** (`SHARED/config/leagues/league_2025_even_odd.json`):
```json
{
  "league_id": "league_2025_even_odd",
  "display_name": "2025 Even/Odd Championship",
  "game_type": "even_odd",
  "status": "active",
  "start_date": "2025-01-01",
  "end_date": "2025-12-31",
  "scoring": {
    "win_points": 3,
    "draw_points": 1,
    "loss_points": 0
  },
  "format": {
    "type": "round_robin",
    "matches_per_pairing": 1
  },
  "rules": {
    "best_of_rounds": 3,
    "move_timeout_sec": 30,
    "forfeit_on_timeout": true
  }
}
```

### 5.2 Runtime Data Schema

**Standings** (`SHARED/data/leagues/{league_id}/standings.json`):
```json
{
  "league_id": "league_2025_even_odd",
  "last_updated": "2025-12-31T10:45:00.000Z",
  "players": [
    {
      "player_id": "P01",
      "display_name": "Alice",
      "matches_played": 3,
      "wins": 2,
      "draws": 0,
      "losses": 1,
      "goals_for": 6,
      "goals_against": 3,
      "goal_difference": 3,
      "points": 6,
      "rank": 1
    }
  ],
  "last_match_id": "R3M6"
}
```

**Match Result** (`SHARED/data/matches/{league_id}/{match_id}.json`):
```json
{
  "match_id": "R1M1",
  "league_id": "league_2025_even_odd",
  "round_number": 1,
  "referee_id": "REF01",
  "player1_id": "P01",
  "player2_id": "P02",
  "game_type": "even_odd",
  "start_time": "2025-12-31T10:30:00.000Z",
  "end_time": "2025-12-31T10:35:00.000Z",
  "status": "complete",
  "winner_id": "P01",
  "rounds": [
    {
      "round": 1,
      "player1_choice": "even",
      "player1_fingers": 3,
      "player2_choice": "odd",
      "player2_fingers": 4,
      "total": 7,
      "parity": "odd",
      "winner": "P02"
    },
    {
      "round": 2,
      "player1_choice": "even",
      "player1_fingers": 2,
      "player2_choice": "odd",
      "player2_fingers": 2,
      "total": 4,
      "parity": "even",
      "winner": "P01"
    },
    {
      "round": 3,
      "player1_choice": "odd",
      "player1_fingers": 5,
      "player2_choice": "even",
      "player2_fingers": 2,
      "total": 7,
      "parity": "odd",
      "winner": "P01"
    }
  ],
  "final_score": {
    "P01": 2,
    "P02": 1
  }
}
```

### 5.3 Log Format

**Structured JSONL** (`SHARED/logs/agents/{agent_id}.log.jsonl`):
```json
{"timestamp":"2025-12-31T10:30:00.123456Z","agent_id":"player_P01","level":"INFO","event":"server_started","port":8101}
{"timestamp":"2025-12-31T10:30:05.234567Z","agent_id":"player_P01","level":"INFO","event":"registration_sent","league_id":"league_2025_even_odd"}
{"timestamp":"2025-12-31T10:30:05.345678Z","agent_id":"player_P01","level":"INFO","event":"registration_accepted","auth_token":"tok_player_abc..."}
{"timestamp":"2025-12-31T10:30:10.456789Z","agent_id":"player_P01","level":"INFO","event":"game_invitation_received","match_id":"R1M1","opponent":"P02"}
{"timestamp":"2025-12-31T10:30:15.567890Z","agent_id":"player_P01","level":"INFO","event":"move_requested","match_id":"R1M1","round":1}
{"timestamp":"2025-12-31T10:30:15.678901Z","agent_id":"player_P01","level":"INFO","event":"move_decided","match_id":"R1M1","parity":"even","fingers":3}
```

---

## 6. Error Handling Design

### 6.1 Error Hierarchy

```
Exception
│
├── LeagueError (base for all protocol errors)
│   ├── TimeoutError (E001)
│   ├── ValidationError (E003)
│   ├── PlayerNotRegisteredError (E005)
│   ├── AuthTokenError
│   │   ├── TokenMissingError (E011)
│   │   └── TokenInvalidError (E012)
│   └── ProtocolError (E018)
│
└── GameError (base for game-specific errors)
    ├── InvalidMoveError (E014)
    ├── GameStateError (E015)
    └── IllegalStateError (E016)
```

### 6.2 Retry Strategy Design

**Retry Policy**:
```python
@dataclass
class RetryPolicy:
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 10.0
    exponential_base: float = 2.0
    jitter: bool = True

def get_delay(attempt: int, policy: RetryPolicy) -> float:
    """Calculate delay with exponential backoff and jitter"""
    delay = policy.base_delay * (policy.exponential_base ** attempt)
    delay = min(delay, policy.max_delay)
    
    if policy.jitter:
        # Add random jitter (±25%)
        jitter = random.uniform(0.75, 1.25)
        delay *= jitter
    
    return delay
```

**Retry Decorator**:
```python
def with_retry(
    policy: RetryPolicy,
    retryable_errors: List[Type[Exception]]
):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(policy.max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    # Check if error is retryable
                    if not any(isinstance(e, err) for err in retryable_errors):
                        raise
                    
                    # Check if we should retry
                    if attempt == policy.max_attempts - 1:
                        raise
                    
                    # Wait before retry
                    delay = get_delay(attempt, policy)
                    time.sleep(delay)
                    
                    logger.log("WARNING", "retrying_operation",
                              attempt=attempt + 1,
                              delay=delay,
                              error=str(e))
            
            return None  # Should never reach here
        
        return wrapper
    return decorator
```

**Usage**:
```python
@with_retry(
    policy=RetryPolicy(max_attempts=3),
    retryable_errors=[TimeoutError, ConnectionError]
)
def send_move_request(player_id: str, game_state: Dict) -> Dict:
    """Send move request with automatic retry"""
    response = requests.post(
        f"http://localhost:{player_port}/mcp",
        json=create_move_request(player_id, game_state),
        timeout=30
    )
    return response.json()
```

### 6.3 Validation Design

**Input Validation Pattern**:
```python
def validate_message_envelope(data: Dict) -> MessageEnvelope:
    """
    Validate and parse message envelope.
    Raises ValidationError with specific field info.
    """
    errors = []
    
    # Check required fields
    required = ["protocol", "message_type", "sender", "timestamp"]
    for field in required:
        if field not in data:
            errors.append(f"Missing required field: {field}")
    
    if errors:
        raise ValidationError("; ".join(errors))
    
    # Validate protocol version
    protocol = data["protocol"]
    if not protocol.startswith("league.v"):
        errors.append(f"Invalid protocol: {protocol}")
    
    # Validate timestamp format
    timestamp = data["timestamp"]
    try:
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            errors.append("Timestamp must include timezone (UTC)")
    except ValueError:
        errors.append(f"Invalid timestamp format: {timestamp}")
    
    # Validate sender format
    sender = data["sender"]
    if ":" not in sender:
        errors.append(f"Invalid sender format: {sender}")
    
    if errors:
        raise ValidationError("; ".join(errors))
    
    return MessageEnvelope.from_dict(data)
```

---

## 7. Testing Design

### 7.1 Test Strategy

**Testing Pyramid**:
```
         /\
        /  \      E2E Tests (2 tests)
       /____\     - Full league workflow
      /      \    - Complete game scenarios
     /        \   
    /  Unit    \  Unit Tests (129 tests)
   /   Tests    \ - SDK components
  /______________\- Game logic
                  - Strategies
```

### 7.2 Test Categories

**Unit Tests** (per component):
- **Config Loader**: Loading, caching, validation
- **Protocol**: Envelope creation, validation, parsing
- **Auth**: Token generation, validation, expiration
- **Errors**: Error codes, messages, retryability
- **Retry**: Policies, decorators, exponential backoff
- **Repositories**: CRUD operations
- **Game Logic**: Move validation, state transitions

**Integration Tests**:
- **Registration Flow**: Player → League Manager
- **Match Flow**: Full match lifecycle
- **Error Recovery**: Retry scenarios
- **Protocol Interop**: JSON-RPC ↔ League.v2

**End-to-End Tests**:
- **Complete League**: Registration → Matches → Standings
- **Multi-Match**: Concurrent games

### 7.3 Mock Design

**Mock Repositories**:
```python
class MockLeagueRepository:
    """In-memory repository for testing"""
    
    def __init__(self):
        self.standings = {}
        self.calls = []  # Track method calls
    
    def get_standings(self, league_id: str) -> Dict:
        self.calls.append(("get_standings", league_id))
        return self.standings.get(league_id, {})
    
    def update_standings(self, league_id: str, data: Dict):
        self.calls.append(("update_standings", league_id))
        self.standings[league_id] = data
```

**Mock HTTP Responses**:
```python
@pytest.fixture
def mock_player_response():
    """Mock player accepting invitation"""
    return {
        "protocol": "league.v2",
        "message_type": "GAME_INVITATION_RESPONSE",
        "payload": {
            "status": "ACCEPTED",
            "player_id": "P01"
        }
    }

@patch("requests.post")
def test_send_invitation(mock_post, mock_player_response):
    mock_post.return_value.json.return_value = mock_player_response
    
    response = send_invitation("P01", "R1M1", "even_odd")
    
    assert response["status"] == "ACCEPTED"
    mock_post.assert_called_once()
```

---

## 8. Future Enhancements

### 8.1 Planned Features

**Short Term**:
- [ ] Multiple concurrent matches
- [ ] ELO rating system
- [ ] Tournament brackets (single elimination)
- [ ] Player match history API
- [ ] Real-time match updates

**Medium Term**:
- [ ] WebSocket support for push notifications
- [ ] Web UI for league visualization
- [ ] Database backend (PostgreSQL)
- [ ] Docker containerization
- [ ] AI/LLM integration for strategies

**Long Term**:
- [ ] Multi-league support
- [ ] Cross-league player transfers
- [ ] Playoff systems
- [ ] Historical statistics
- [ ] Machine learning for opponent modeling

### 8.2 Additional Games

**Potential Games to Add**:
1. **Rock-Paper-Scissors**: Simple, simultaneous
2. **Tic-Tac-Toe**: Turn-based, perfect information
3. **Connect Four**: Turn-based, strategic
4. **Poker (simplified)**: Hidden information, betting
5. **Checkers**: Complex, turn-based

**Design Consideration**: All games should implement `GameInterface` without requiring protocol changes.

### 8.3 Performance Optimizations

**Current Bottlenecks**:
- File I/O for every standings update
- Synchronous HTTP requests
- JSON parsing overhead

**Optimization Strategies**:
- In-memory caching with periodic flush
- Async HTTP with `aiohttp`
- Protocol Buffers instead of JSON
- Connection pooling
- Database with indexes

---

## Conclusion

This design document outlines the key design decisions, patterns, and implementations for the MCP Multi-Agent League System. The design prioritizes:

1. **Clarity**: Simple, understandable patterns
2. **Extensibility**: Easy to add games and strategies
3. **Reliability**: Comprehensive error handling
4. **Testability**: Mockable components, clear interfaces
5. **Maintainability**: Consistent patterns throughout

The system successfully demonstrates distributed agent coordination while maintaining clean separation of concerns and game-agnostic architecture.

---

**Document Version**: 1.0  
**Last Updated**: December 31, 2025  
**Status**: Final for Submission

