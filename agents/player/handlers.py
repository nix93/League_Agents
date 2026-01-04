"""
Player Agent Handlers - Move decision logic.

Supports both legacy JSON-RPC and league.v2 protocol.
"""

import sys
from pathlib import Path
from typing import Dict, Any, TYPE_CHECKING
from strategy_even_odd import EvenOddStrategy

# Add SHARED to path if not already there
shared_path = Path(__file__).parent.parent.parent / "SHARED"
if str(shared_path) not in sys.path:
    sys.path.insert(0, str(shared_path))

# Import league.v2 protocol components
try:
    from league_sdk.protocol import MessageEnvelope, generate_utc_timestamp
    from league_sdk.errors import ProtocolErrors, LeagueError
    from league_sdk.conversation import ConversationManager
    LEAGUE_V2_AVAILABLE = True
except ImportError:
    LEAGUE_V2_AVAILABLE = False
    if TYPE_CHECKING:
        from league_sdk.protocol import MessageEnvelope
        from league_sdk.errors import LeagueError


def invite_to_match_handler(state: Dict[str, Any], match_id: str, opponent_id: str) -> Dict[str, Any]:
    """
    Handle match invitation from referee.
    
    Args:
        state: Shared state dictionary
        match_id: Match identifier
        opponent_id: Opponent player ID
        
    Returns:
        Acceptance response
    """
    logger = state["logger"]
    player_id = state["player_id"]
    
    # Record match invitation
    state["active_matches"][match_id] = {
        "match_id": match_id,
        "opponent_id": opponent_id,
        "status": "invited"
    }
    
    logger.info("match_invitation_received", match_id=match_id, opponent_id=opponent_id)
    
    return {
        "success": True,
        "message": f"Player {player_id} accepts match {match_id}",
        "player_id": player_id
    }


def request_move_handler(state: Dict[str, Any], match_id: str, game_state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle move request from referee.
    
    Args:
        state: Shared state dictionary
        match_id: Match identifier
        game_state: Current game state
        
    Returns:
        Player's move
    """
    logger = state["logger"]
    player_id = state["player_id"]
    
    # Use strategy from state
    strategy = state.get("strategy")
    if not strategy:
        from strategy_even_odd import EvenOddStrategy
        strategy = EvenOddStrategy()
    
    # Make move decision
    move = strategy.choose_move(game_state, player_id)
    
    logger.info("move_chosen", match_id=match_id, move=move)
    
    return {
        "success": True,
        "player_id": player_id,
        "match_id": match_id,
        "move": move
    }


# ============================================================================
# League.v2 Protocol Handlers
# ============================================================================

def handle_game_invitation(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle GAME_INVITATION from referee (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Response envelope dictionary
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    player_id = state["player_id"]
    match_id = envelope.match_id
    
    # Extract invitation details
    opponent_id = envelope.payload.get("opponent_id")
    game_type = envelope.payload.get("game_type")
    
    if not match_id:
        raise LeagueError(
            ProtocolErrors.E003,
            context={"missing_field": "match_id"}
        )
    
    # Record match invitation
    state["active_matches"][match_id] = {
        "match_id": match_id,
        "opponent_id": opponent_id,
        "game_type": game_type,
        "status": "invited",
        "conversation_id": envelope.conversation_id
    }
    
    logger.info("game_invitation_received_v2", match_id=match_id, opponent_id=opponent_id)
    
    # Accept invitation
    response = MessageEnvelope.create(
        message_type="GAME_INVITATION_RESPONSE",
        sender=f"player:{player_id}",
        conversation_id=envelope.conversation_id,
        payload={
            "status": "ACCEPTED",
            "player_id": player_id
        },
        auth_token=state.get("auth_token"),
        league_id=envelope.league_id,
        match_id=match_id
    )
    
    return response.to_dict()


def handle_move_request(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle MOVE_REQUEST from referee (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Response envelope dictionary (MOVE_SUBMISSION)
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    player_id = state["player_id"]
    match_id = envelope.match_id
    
    # Extract game state
    game_state = envelope.payload.get("game_state")
    
    if not game_state:
        raise LeagueError(
            ProtocolErrors.E003,
            context={"missing_field": "game_state"}
        )
    
    # Make move decision using strategy from state
    strategy = state.get("strategy")
    if not strategy:
        from strategy_even_odd import EvenOddStrategy
        strategy = EvenOddStrategy()
    
    move = strategy.choose_move(game_state, player_id)
    
    logger.info("move_request_v2", match_id=match_id, move=move)
    
    # Submit move
    response = MessageEnvelope.create(
        message_type="MOVE_SUBMISSION",
        sender=f"player:{player_id}",
        conversation_id=envelope.conversation_id,
        payload={
            "move": move,
            "player_id": player_id
        },
        auth_token=state.get("auth_token"),
        league_id=envelope.league_id,
        match_id=match_id
    )
    
    return response.to_dict()


def handle_game_state_update(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle GAME_STATE_UPDATE from referee (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Acknowledgment response
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    player_id = state["player_id"]
    match_id = envelope.match_id
    
    # Extract game state
    game_state = envelope.payload.get("game_state")
    status = envelope.payload.get("status")
    
    # Update local match state
    if match_id in state["active_matches"]:
        state["active_matches"][match_id]["game_state"] = game_state
        state["active_matches"][match_id]["status"] = status
    
    logger.info("game_state_update_v2", match_id=match_id, status=status)
    
    # Send acknowledgment
    response = MessageEnvelope.create(
        message_type="GAME_STATE_ACKNOWLEDGMENT",
        sender=f"player:{player_id}",
        conversation_id=envelope.conversation_id,
        payload={"status": "ACKNOWLEDGED"},
        auth_token=state.get("auth_token"),
        league_id=envelope.league_id,
        match_id=match_id
    )
    
    return response.to_dict()


def handle_game_over(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle GAME_OVER from referee (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Acknowledgment response
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    player_id = state["player_id"]
    match_id = envelope.match_id
    
    # Extract game result
    winner_id = envelope.payload.get("winner_id")
    reason = envelope.payload.get("reason")
    final_state = envelope.payload.get("final_state")
    
    # Update local match state
    if match_id in state["active_matches"]:
        state["active_matches"][match_id]["status"] = "completed"
        state["active_matches"][match_id]["winner_id"] = winner_id
        state["active_matches"][match_id]["reason"] = reason
    
    # Determine if we won
    did_win = (winner_id == player_id)
    
    logger.info("game_over_v2", match_id=match_id, winner_id=winner_id, did_win=did_win, reason=reason)
    
    # Send acknowledgment
    response = MessageEnvelope.create(
        message_type="GAME_OVER_ACKNOWLEDGMENT",
        sender=f"player:{player_id}",
        conversation_id=envelope.conversation_id,
        payload={
            "status": "ACKNOWLEDGED",
            "player_id": player_id
        },
        auth_token=state.get("auth_token"),
        league_id=envelope.league_id,
        match_id=match_id
    )
    
    return response.to_dict()


def handle_move_result(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle MOVE_RESULT from referee (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Acknowledgment response
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    player_id = state["player_id"]
    match_id = envelope.match_id
    
    # Extract move result
    status = envelope.payload.get("status")
    game_state = envelope.payload.get("game_state")
    
    # Update local match state
    if match_id in state["active_matches"]:
        state["active_matches"][match_id]["game_state"] = game_state
    
    logger.info("move_result_v2", match_id=match_id, status=status)
    
    # Send acknowledgment
    response = MessageEnvelope.create(
        message_type="MOVE_RESULT_ACKNOWLEDGMENT",
        sender=f"player:{player_id}",
        conversation_id=envelope.conversation_id,
        payload={"status": "ACKNOWLEDGED"},
        auth_token=state.get("auth_token"),
        league_id=envelope.league_id,
        match_id=match_id
    )
    
    return response.to_dict()


def handle_round_announcement(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle ROUND_ANNOUNCEMENT from league manager.
    
    Message format from messages.pdf section 4.3.1
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Empty dict (no response required for broadcast)
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    round_id = envelope.round_id
    matches = envelope.payload.get("matches", [])
    
    logger.info("round_announcement_received", round_id=round_id, num_matches=len(matches))
    
    # Store round info locally
    if "rounds" not in state:
        state["rounds"] = {}
    
    state["rounds"][round_id] = {
        "matches": matches,
        "timestamp": envelope.timestamp
    }
    
    # No response required (broadcast message)
    return {}


def handle_round_completed(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle ROUND_COMPLETED from league manager.
    
    Message format from messages.pdf section 4.3.2
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Empty dict (no response required for broadcast)
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    round_id = envelope.round_id
    results = envelope.payload.get("results", [])
    
    logger.info("round_completed_received", round_id=round_id, num_results=len(results))
    
    # Store round results locally
    if "round_results" not in state:
        state["round_results"] = {}
    
    state["round_results"][round_id] = results
    
    # No response required (broadcast message)
    return {}


def handle_league_completed(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle LEAGUE_COMPLETED from league manager.
    
    Message format from messages.pdf section 4.4
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Empty dict (no response required for broadcast)
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    player_id = state["player_id"]
    final_standings = envelope.payload.get("final_standings", {})
    
    logger.info("league_completed_received", league_id=envelope.league_id)
    
    # Store final standings
    state["final_standings"] = final_standings
    state["league_status"] = "COMPLETED"
    
    # No response required (broadcast message)
    return {}


def handle_standings_update(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle LEAGUE_STANDINGS_UPDATE from league manager.
    
    Message format from messages.pdf section 4.8
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Empty dict (no response required for broadcast)
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    standings = envelope.payload
    
    logger.info("standings_update_received", league_id=envelope.league_id)
    
    # Store current standings
    state["current_standings"] = standings
    
    # No response required (broadcast message)
    return {}


def handle_choose_parity_call(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle CHOOSE_PARITY_CALL from referee.
    
    Message format from messages.pdf section 4.5.1
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Response envelope dictionary (CHOOSE_PARITY_RESPONSE)
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    player_id = state["player_id"]
    match_id = envelope.match_id
    
    # Use strategy from state
    strategy = state.get("strategy")
    if not strategy:
        from strategy_even_odd import EvenOddStrategy
        strategy = EvenOddStrategy()
    
    # Make parity choice - use strategy's internal logic
    game_state = {"phase": "choice", "player_choices": {}}
    move = strategy.choose_move(game_state, player_id)
    choice = move.get("choice", "even")
    
    logger.info("parity_choice_made", match_id=match_id, choice=choice)
    
    # Send response
    response = MessageEnvelope.create(
        message_type="CHOOSE_PARITY_RESPONSE",
        sender=f"player:{player_id}",
        conversation_id=envelope.conversation_id,
        payload={
            "parity_choice": choice  # Must be "even" or "odd" (lowercase)
        },
        match_id=match_id,
        league_id=envelope.league_id,
        auth_token=state.get("auth_token")
    )
    
    return response.to_dict()


def handle_game_join_ack(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle GAME_JOIN_ACK from referee (acknowledgment of our game join response).
    
    Message format from messages.pdf section 4.6
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Empty dict (no response required for ACK)
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    match_id = envelope.match_id
    
    logger.info("game_join_ack_received", match_id=match_id)
    
    # Update match status
    if match_id in state.get("active_matches", {}):
        state["active_matches"][match_id]["join_confirmed"] = True
    
    # No response required (already an ACK)
    return {}
