"""
Referee Agent Handlers - Match management logic.

Supports both legacy JSON-RPC and league.v2 protocol.
"""

import requests
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List, TYPE_CHECKING
from game_even_odd import EvenOddGame

# Add SHARED to path if not already there
shared_path = Path(__file__).parent.parent.parent / "SHARED"
if str(shared_path) not in sys.path:
    sys.path.insert(0, str(shared_path))

# Import league.v2 protocol components
try:
    from league_sdk.protocol import MessageEnvelope, generate_utc_timestamp
    from league_sdk.errors import ProtocolErrors, LeagueError, create_game_error
    from league_sdk.conversation import ConversationManager
    from league_sdk.retry import with_retry, RetryableError, RetryPolicy
    LEAGUE_V2_AVAILABLE = True
except ImportError:
    LEAGUE_V2_AVAILABLE = False
    if TYPE_CHECKING:
        from league_sdk.protocol import MessageEnvelope
        from league_sdk.errors import LeagueError


def start_match_handler(state: Dict[str, Any], match_id: str, player1_id: str, 
                        player2_id: str, game_type: str, league_id: str) -> Dict[str, Any]:
    """
    Start a new match.
    
    Args:
        state: Shared state dictionary
        match_id: Match identifier
        player1_id: First player ID
        player2_id: Second player ID
        game_type: Type of game to play
        league_id: League identifier
        
    Returns:
        Match initialization result
    """
    logger = state["logger"]
    config_loader = state["config_loader"]
    
    # Check if match already exists
    if match_id in state["current_matches"]:
        return {
            "success": False,
            "error": f"Match {match_id} already in progress"
        }
    
    # Initialize game
    if game_type == "even_odd":
        game = EvenOddGame()
    else:
        return {
            "success": False,
            "error": f"Unknown game type: {game_type}"
        }
    
    game_state = game.initialize_game([player1_id, player2_id])
    
    # Create match state
    match_state = {
        "match_id": match_id,
        "league_id": league_id,
        "game_type": game_type,
        "player1_id": player1_id,
        "player2_id": player2_id,
        "game": game,
        "game_state": game_state,
        "status": "in_progress",
    }
    
    state["current_matches"][match_id] = match_state
    
    # Get player endpoints
    player1_config = config_loader.get_player_config(player1_id)
    player2_config = config_loader.get_player_config(player2_id)
    
    # Invite players to match
    _invite_player(player1_config.default_endpoint, match_id, player2_id, logger)
    _invite_player(player2_config.default_endpoint, match_id, player1_id, logger)
    
    logger.info("match_started", match_id=match_id, player1=player1_id, player2=player2_id)
    
    return {
        "success": True,
        "message": "Match started",
        "match_id": match_id,
        "game_state": game.format_state_for_player(game_state, player1_id)
    }


def _invite_player(endpoint: str, match_id: str, opponent_id: str, logger):
    """Send match invitation to a player."""
    try:
        response = requests.post(
            endpoint,
            json={
                "jsonrpc": "2.0",
                "method": "tools/call",
                "params": {
                    "name": "invite_to_match",
                    "arguments": {
                        "match_id": match_id,
                        "opponent_id": opponent_id
                    }
                },
                "id": 1
            },
            timeout=5
        )
        logger.info("player_invited", endpoint=endpoint, match_id=match_id)
    except Exception as e:
        logger.warning("player_invite_failed", endpoint=endpoint, error=str(e))


def submit_move_handler(state: Dict[str, Any], match_id: str, player_id: str, move: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle a move submission from a player.
    
    Args:
        state: Shared state dictionary
        match_id: Match identifier
        player_id: Player making the move
        move: Move data
        
    Returns:
        Move result
    """
    logger = state["logger"]
    match_repo = state["match_repo"]
    
    # Get match
    if match_id not in state["current_matches"]:
        return {
            "success": False,
            "error": f"Match {match_id} not found"
        }
    
    match_state = state["current_matches"][match_id]
    game = match_state["game"]
    game_state = match_state["game_state"]
    
    # Validate move
    is_valid, error_msg = game.validate_move(game_state, player_id, move)
    if not is_valid:
        logger.warning("invalid_move", match_id=match_id, player_id=player_id, error=error_msg)
        return {
            "success": False,
            "error": error_msg
        }
    
    # Apply move
    new_game_state = game.apply_move(game_state, player_id, move)
    match_state["game_state"] = new_game_state
    
    logger.info("move_applied", match_id=match_id, player_id=player_id, move=move)
    
    # Check if game is over
    is_over, winner_id, reason = game.check_game_over(new_game_state)
    
    if is_over:
        match_state["status"] = "completed"
        match_state["winner_id"] = winner_id
        
        # Save match result
        match_data = {
            "match_id": match_id,
            "league_id": match_state["league_id"],
            "player1_id": match_state["player1_id"],
            "player2_id": match_state["player2_id"],
            "winner_id": winner_id,
            "reason": reason,
            "game_state": new_game_state,
        }
        match_repo.save_match(match_state["league_id"], match_id, match_data)
        
        # Report to League Manager
        _report_to_league_manager(state, match_id, winner_id, new_game_state)
        
        logger.info("match_completed", match_id=match_id, winner_id=winner_id)
        
        return {
            "success": True,
            "game_over": True,
            "winner_id": winner_id,
            "reason": reason,
            "game_state": game.format_state_for_player(new_game_state, player_id)
        }
    
    return {
        "success": True,
        "game_over": False,
        "game_state": game.format_state_for_player(new_game_state, player_id)
    }


def _report_to_league_manager(state: Dict[str, Any], match_id: str, winner_id: str, game_state: Dict[str, Any]):
    """Report match result to League Manager."""
    logger = state["logger"]
    system_config = state["system_config"]
    
    lm_port = system_config.network.default_league_manager_port
    lm_endpoint = f"http://localhost:{lm_port}/mcp"
    
    # Calculate scores
    scores = game_state.get("scores", {})
    player1_score = list(scores.values())[0] if scores else 0
    player2_score = list(scores.values())[1] if scores else 0
    
    try:
        response = requests.post(
            lm_endpoint,
            json={
                "jsonrpc": "2.0",
                "method": "tools/call",
                "params": {
                    "name": "report_match_result",
                    "arguments": {
                        "match_id": match_id,
                        "winner_id": winner_id,
                        "player1_score": player1_score,
                        "player2_score": player2_score,
                    }
                },
                "id": 1
            },
            timeout=10
        )
        logger.info("result_reported_to_lm", match_id=match_id)
    except Exception as e:
        logger.error("failed_to_report_result", match_id=match_id, error=str(e))


def get_game_state_handler(state: Dict[str, Any], match_id: str, player_id: str = None) -> Dict[str, Any]:
    """
    Get current game state.
    
    Args:
        state: Shared state dictionary
        match_id: Match identifier
        player_id: Player requesting state (for filtering)
        
    Returns:
        Current game state
    """
    if match_id not in state["current_matches"]:
        return {
            "success": False,
            "error": f"Match {match_id} not found"
        }
    
    match_state = state["current_matches"][match_id]
    game = match_state["game"]
    game_state = match_state["game_state"]
    
    if player_id:
        filtered_state = game.format_state_for_player(game_state, player_id)
    else:
        filtered_state = game_state
    
    return {
        "success": True,
        "match_id": match_id,
        "status": match_state["status"],
        "game_state": filtered_state
    }


# ============================================================================
# League.v2 Protocol Handlers
# ============================================================================

def handle_game_invitation_response(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle GAME_INVITATION_RESPONSE from a player (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Response envelope dictionary
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    match_id = envelope.match_id
    
    # Extract player acceptance
    status = envelope.payload.get("status")
    
    if not match_id:
        raise LeagueError(
            ProtocolErrors.E003,
            context={"missing_field": "match_id"}
        )
    
    # Track acceptance
    if match_id not in state.get("match_acceptances", {}):
        state["match_acceptances"][match_id] = []
    
    state["match_acceptances"][match_id].append({
        "player": envelope.sender,
        "status": status,
        "timestamp": envelope.timestamp
    })
    
    logger.info("game_invitation_response_v2", match_id=match_id, sender=envelope.sender, status=status)
    
    # Send acknowledgment
    response = MessageEnvelope.create(
        message_type="GAME_INVITATION_ACKNOWLEDGMENT",
        sender=state["referee_id"],
        conversation_id=envelope.conversation_id,
        payload={"status": "ACKNOWLEDGED"},
        match_id=match_id,
        league_id=envelope.league_id
    )
    
    return response.to_dict()


def handle_move_submission(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle MOVE_SUBMISSION from a player (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Response envelope dictionary (MOVE_RESULT or GAME_OVER)
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    match_id = envelope.match_id
    
    # Extract player ID from sender
    sender_parts = envelope.sender.split(":")
    if len(sender_parts) != 2:
        raise LeagueError(
            ProtocolErrors.E013,
            context={"sender": envelope.sender}
        )
    
    player_id = sender_parts[1]
    
    # Extract move from payload
    move = envelope.payload.get("move")
    
    if not move:
        raise LeagueError(
            ProtocolErrors.E003,
            context={"missing_field": "move"}
        )
    
    # Process move using existing handler
    result = submit_move_handler(state, match_id, player_id, move)
    
    if not result.get("success"):
        # Invalid move
        raise LeagueError(
            ProtocolErrors.E008,
            context={
                "match_id": match_id,
                "player_id": player_id,
                "error": result.get("error")
            }
        )
    
    # Create response based on game status
    if result.get("game_over"):
        # Game ended - send GAME_OVER
        response = MessageEnvelope.create(
            message_type="GAME_OVER",
            sender=state["referee_id"],
            conversation_id=envelope.conversation_id,
            payload={
                "winner_id": result.get("winner_id"),
                "reason": result.get("reason"),
                "final_state": result.get("game_state")
            },
            match_id=match_id,
            league_id=envelope.league_id
        )
    else:
        # Game continues - send MOVE_RESULT
        response = MessageEnvelope.create(
            message_type="MOVE_RESULT",
            sender=state["referee_id"],
            conversation_id=envelope.conversation_id,
            payload={
                "status": "ACCEPTED",
                "game_state": result.get("game_state")
            },
            match_id=match_id,
            league_id=envelope.league_id
        )
    
    logger.info("move_submission_v2", match_id=match_id, player_id=player_id, game_over=result.get("game_over"))
    
    return response.to_dict()


def handle_game_state_request(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle GAME_STATE_REQUEST from a player (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Response envelope dictionary
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    match_id = envelope.match_id
    
    # Extract player ID from sender
    sender_parts = envelope.sender.split(":")
    if len(sender_parts) == 2:
        player_id = sender_parts[1]
    else:
        player_id = None
    
    # Get game state using existing handler
    result = get_game_state_handler(state, match_id, player_id)
    
    if not result.get("success"):
        raise LeagueError(
            ProtocolErrors.E007,
            context={"match_id": match_id}
        )
    
    # Create response
    response = MessageEnvelope.create(
        message_type="GAME_STATE_UPDATE",
        sender=state["referee_id"],
        conversation_id=envelope.conversation_id,
        payload={
            "game_state": result.get("game_state"),
            "status": result.get("status")
        },
        match_id=match_id,
        league_id=envelope.league_id
    )
    
    logger.info("game_state_request_v2", match_id=match_id, player_id=player_id)
    
    return response.to_dict()


def send_game_invitation_v2(
    state: Dict[str, Any],
    player_endpoint: str,
    match_id: str,
    opponent_id: str,
    game_type: str,
    league_id: str,
    auth_token: str = None
) -> bool:
    """
    Send GAME_INVITATION to a player using league.v2 protocol.
    
    Args:
        state: Shared state dictionary
        player_endpoint: Player's endpoint URL
        match_id: Match identifier
        opponent_id: Opponent player ID
        game_type: Type of game
        league_id: League identifier
        auth_token: Authentication token (if available)
        
    Returns:
        True if invitation sent successfully, False otherwise
    """
    if not LEAGUE_V2_AVAILABLE:
        return False
    
    logger = state["logger"]
    referee_id = state["referee_id"]
    conversation_manager = state.get("conversation_manager")
    
    # Generate conversation ID
    if conversation_manager:
        conv_id = conversation_manager.generate_match_id(1, int(match_id.replace("R", "").replace("M", "")))
    else:
        conv_id = f"conv-match-{match_id}-001"
    
    # Create invitation envelope
    invitation = MessageEnvelope.create(
        message_type="GAME_INVITATION",
        sender=f"referee:{referee_id}",
        conversation_id=conv_id,
        payload={
            "opponent_id": opponent_id,
            "game_type": game_type,
            "rules": {
                "max_rounds": 3,
                "scoring": "best_of_3"
            }
        },
        match_id=match_id,
        league_id=league_id,
        auth_token=auth_token
    )
    
    # Send with retry
    @with_retry(policy=RetryPolicy(max_retries=3))
    def _send():
        try:
            response = requests.post(
                player_endpoint,
                json=invitation.to_dict(),
                timeout=10
            )
            if response.status_code == 408:
                raise RetryableError("Timeout", "E001")
            return response.status_code == 200
        except requests.exceptions.RequestException as e:
            logger.warning("invitation_send_failed", endpoint=player_endpoint, error=str(e))
            raise RetryableError("Connection failed", "E009")
    
    try:
        success = _send()
        logger.info("game_invitation_sent_v2", match_id=match_id, endpoint=player_endpoint)
        return success
    except Exception as e:
        logger.error("game_invitation_failed_v2", match_id=match_id, endpoint=player_endpoint, error=str(e))
        return False


def send_move_request_v2(
    state: Dict[str, Any],
    player_endpoint: str,
    player_id: str,
    match_id: str,
    game_state: Dict[str, Any],
    conversation_id: str,
    auth_token: str = None
) -> Optional[Dict[str, Any]]:
    """
    Send MOVE_REQUEST to a player using league.v2 protocol.
    
    Args:
        state: Shared state dictionary
        player_endpoint: Player's endpoint URL
        player_id: Player identifier
        match_id: Match identifier
        game_state: Current game state
        conversation_id: Conversation identifier
        auth_token: Authentication token
        
    Returns:
        Move from player or None if failed
    """
    if not LEAGUE_V2_AVAILABLE:
        return None
    
    logger = state["logger"]
    referee_id = state["referee_id"]
    
    # Create move request
    request = MessageEnvelope.create(
        message_type="MOVE_REQUEST",
        sender=f"referee:{referee_id}",
        conversation_id=conversation_id,
        payload={
            "game_state": game_state,
            "request_type": "your_turn",
            "deadline": generate_utc_timestamp()  # Add proper deadline calculation
        },
        match_id=match_id,
        auth_token=auth_token
    )
    
    # Send with retry
    @with_retry(policy=RetryPolicy(max_retries=3))
    def _send():
        try:
            response = requests.post(
                player_endpoint,
                json=request.to_dict(),
                timeout=10
            )
            if response.status_code == 408:
                raise RetryableError("Timeout", "E001")
            return response.json()
        except requests.exceptions.RequestException as e:
            raise RetryableError("Connection failed", "E009")
    
    try:
        response_data = _send()
        logger.info("move_request_sent_v2", match_id=match_id, player_id=player_id)
        # Extract move from response
        if "payload" in response_data:
            return response_data["payload"].get("move")
        return None
    except Exception as e:
        logger.error("move_request_failed_v2", match_id=match_id, player_id=player_id, error=str(e))
        return None


def send_game_state_update_v2(
    state: Dict[str, Any],
    player_endpoint: str,
    match_id: str,
    game_state: Dict[str, Any],
    conversation_id: str,
    league_id: str = None,
    auth_token: str = None
) -> bool:
    """
    Send GAME_STATE_UPDATE to a player using league.v2 protocol.
    
    Args:
        state: Shared state dictionary
        player_endpoint: Player's endpoint URL
        match_id: Match identifier
        game_state: Updated game state
        conversation_id: Conversation identifier
        league_id: League identifier
        auth_token: Authentication token
        
    Returns:
        True if update sent successfully
    """
    if not LEAGUE_V2_AVAILABLE:
        return False
    
    logger = state["logger"]
    referee_id = state["referee_id"]
    
    # Create state update
    update = MessageEnvelope.create(
        message_type="GAME_STATE_UPDATE",
        sender=f"referee:{referee_id}",
        conversation_id=conversation_id,
        payload={
            "game_state": game_state,
            "status": "in_progress"
        },
        match_id=match_id,
        league_id=league_id,
        auth_token=auth_token
    )
    
    try:
        response = requests.post(
            player_endpoint,
            json=update.to_dict(),
            timeout=5
        )
        logger.info("game_state_update_sent_v2", match_id=match_id)
        return response.status_code == 200
    except Exception as e:
        logger.warning("game_state_update_failed_v2", match_id=match_id, error=str(e))
        return False


def send_game_over_v2(
    state: Dict[str, Any],
    player_endpoints: List[str],
    match_id: str,
    winner_id: Optional[str],
    reason: str,
    final_state: Dict[str, Any],
    conversation_id: str,
    league_id: str = None
) -> bool:
    """
    Send GAME_OVER to all players using league.v2 protocol.
    
    Args:
        state: Shared state dictionary
        player_endpoints: List of player endpoint URLs
        match_id: Match identifier
        winner_id: Winner player ID (or None for draw)
        reason: Reason for game ending
        final_state: Final game state
        conversation_id: Conversation identifier
        league_id: League identifier
        
    Returns:
        True if sent to all players successfully
    """
    if not LEAGUE_V2_AVAILABLE:
        return False
    
    logger = state["logger"]
    referee_id = state["referee_id"]
    
    # Create game over message
    game_over_msg = MessageEnvelope.create(
        message_type="GAME_OVER",
        sender=f"referee:{referee_id}",
        conversation_id=conversation_id,
        payload={
            "winner_id": winner_id,
            "reason": reason,
            "final_state": final_state
        },
        match_id=match_id,
        league_id=league_id
    )
    
    success_count = 0
    for endpoint in player_endpoints:
        try:
            response = requests.post(
                endpoint,
                json=game_over_msg.to_dict(),
                timeout=5
            )
            if response.status_code == 200:
                success_count += 1
        except Exception as e:
            logger.warning("game_over_send_failed_v2", match_id=match_id, endpoint=endpoint, error=str(e))
    
    logger.info("game_over_sent_v2", match_id=match_id, success_count=success_count, total=len(player_endpoints))
    return success_count == len(player_endpoints)


def report_result_to_league_v2(
    state: Dict[str, Any],
    match_id: str,
    winner_id: Optional[str],
    game_state: Dict[str, Any],
    league_id: str,
    auth_token: str = None
) -> bool:
    """
    Report match result to League Manager using league.v2 protocol.
    
    Args:
        state: Shared state dictionary
        match_id: Match identifier
        winner_id: Winner player ID (or None for draw)
        game_state: Final game state
        league_id: League identifier
        auth_token: Authentication token
        
    Returns:
        True if reported successfully
    """
    if not LEAGUE_V2_AVAILABLE:
        return False
    
    logger = state["logger"]
    referee_id = state["referee_id"]
    config_loader = state["config_loader"]
    system_config = config_loader.load_system()
    conversation_manager = state.get("conversation_manager")
    
    lm_port = system_config.network.default_league_manager_port
    lm_endpoint = f"http://localhost:{lm_port}/mcp"
    
    # Generate conversation ID for result reporting
    if conversation_manager:
        conv_id = conversation_manager.generate_general_id()
    else:
        conv_id = f"conv-result-{match_id}"
    
    # Calculate scores
    scores = game_state.get("scores", {})
    score_values = list(scores.values())
    player1_score = score_values[0] if len(score_values) > 0 else 0
    player2_score = score_values[1] if len(score_values) > 1 else 0
    
    # Create result report
    report = MessageEnvelope.create(
        message_type="MATCH_RESULT_REPORT",
        sender=f"referee:{referee_id}",
        conversation_id=conv_id,
        payload={
            "winner_id": winner_id,
            "player1_score": player1_score,
            "player2_score": player2_score,
            "outcome": "WIN" if winner_id else "DRAW"
        },
        match_id=match_id,
        league_id=league_id,
        auth_token=auth_token
    )
    
    # Send with retry
    @with_retry(policy=RetryPolicy(max_retries=3))
    def _send():
        try:
            response = requests.post(
                lm_endpoint,
                json=report.to_dict(),
                timeout=10
            )
            if response.status_code == 408:
                raise RetryableError("Timeout", "E001")
            return response.status_code == 200
        except requests.exceptions.RequestException as e:
            raise RetryableError("Connection failed", "E009")
    
    try:
        success = _send()
        logger.info("result_reported_to_lm_v2", match_id=match_id, winner_id=winner_id)
        return success
    except Exception as e:
        logger.error("result_report_failed_v2", match_id=match_id, error=str(e))
        return False


# ============================================================================
# Match Orchestration - State Machine
# ============================================================================

def orchestrate_match_v2(state: Dict[str, Any], match_id: str, player1_id: str, player2_id: str, 
                         game_type: str, league_id: str) -> Dict[str, Any]:
    """
    Full match orchestration using league.v2 protocol.
    
    Flow:
    1. Send invitations to both players
    2. Wait for acceptances
    3. Loop through rounds:
       a. Send move requests (choice phase)
       b. Wait for both choices
       c. Send move requests (reveal phase)
       d. Wait for both reveals
       e. Resolve round, update state
       f. Send state updates to both players
    4. When game ends:
       a. Send GAME_OVER to both players
       b. Report result to league manager
       
    Args:
        state: Shared state dictionary
        match_id: Match identifier
        player1_id: First player ID
        player2_id: Second player ID
        game_type: Type of game
        league_id: League identifier
        
    Returns:
        Match result dictionary
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    config_loader = state["config_loader"]
    conversation_manager = state.get("conversation_manager")
    
    logger.info("match_orchestration_start_v2", match_id=match_id, player1=player1_id, player2=player2_id)
    
    # Get player configurations
    player1_config = config_loader.get_player_config(player1_id)
    player2_config = config_loader.get_player_config(player2_id)
    
    player1_endpoint = player1_config.default_endpoint
    player2_endpoint = player2_config.default_endpoint
    
    # Get player tokens (if available)
    token_manager = state.get("token_manager")
    player1_token = token_manager.get_token(f"player:{player1_id}") if token_manager else None
    player2_token = token_manager.get_token(f"player:{player2_id}") if token_manager else None
    
    # Initialize game
    if game_type == "even_odd":
        game = EvenOddGame()
    else:
        return {"success": False, "error": f"Unknown game type: {game_type}"}
    
    game_state = game.initialize_game([player1_id, player2_id])
    
    # Create match state
    match_state = {
        "match_id": match_id,
        "league_id": league_id,
        "game_type": game_type,
        "player1_id": player1_id,
        "player2_id": player2_id,
        "game": game,
        "game_state": game_state,
        "status": "waiting_for_players",
    }
    
    state["current_matches"][match_id] = match_state
    
    # Generate conversation ID for match
    if conversation_manager:
        conv_id = conversation_manager.generate_match_id(1, int(match_id.replace("R", "").replace("M", "")))
    else:
        conv_id = f"conv-match-{match_id}-001"
    
    # Step 1: Send invitations to both players
    logger.info("sending_game_invitations_v2", match_id=match_id)
    
    invite1_success = send_game_invitation_v2(
        state, player1_endpoint, match_id, player2_id, game_type, league_id, player1_token
    )
    invite2_success = send_game_invitation_v2(
        state, player2_endpoint, match_id, player1_id, game_type, league_id, player2_token
    )
    
    if not (invite1_success and invite2_success):
        logger.error("invitation_failed_v2", match_id=match_id)
        match_state["status"] = "cancelled"
        return {"success": False, "error": "Failed to send invitations"}
    
    # Step 2: Wait for acceptances (in practice, this would be handled by incoming messages)
    # For now, we'll proceed assuming acceptances
    match_state["status"] = "in_progress"
    logger.info("match_started_v2", match_id=match_id)
    
    # Step 3: Loop through game phases
    game_over = False
    winner_id = None
    reason = None
    
    while not game_over:
        current_phase = game_state.get("phase", "choice")
        logger.info("match_phase_v2", match_id=match_id, phase=current_phase, round=game_state.get("current_round"))
        
        # Request moves from both players based on phase
        player1_state = game.format_state_for_player(game_state, player1_id)
        player2_state = game.format_state_for_player(game_state, player2_id)
        
        # Note: In a real implementation, these would be async and handle timeouts
        # For now, this is a synchronous skeleton that shows the flow
        
        # The actual move collection would happen through handle_move_submission
        # when players respond. This orchestration function would be called
        # periodically or triggered by events.
        
        # Check if game is over
        game_over, winner_id, reason = game.check_game_over(game_state)
        
        if game_over:
            break
        
        # In practice, we'd wait here for moves and then continue
        # For now, break to avoid infinite loop - actual implementation
        # would be event-driven
        break
    
    # Step 4: When game ends, send GAME_OVER and report result
    if game_over:
        logger.info("match_complete_v2", match_id=match_id, winner=winner_id)
        
        # Send GAME_OVER to both players
        player_endpoints = [player1_endpoint, player2_endpoint]
        send_game_over_v2(
            state, player_endpoints, match_id, winner_id, reason,
            game_state, conv_id, league_id
        )
        
        # Report result to League Manager
        referee_token = token_manager.get_token(f"referee:{state['referee_id']}") if token_manager else None
        report_result_to_league_v2(
            state, match_id, winner_id, game_state, league_id, referee_token
        )
        
        # Update match state
        match_state["status"] = "completed"
        match_state["winner_id"] = winner_id
        
        # Save match result
        match_repo = state.get("match_repo")
        if match_repo:
            match_data = {
                "match_id": match_id,
                "league_id": league_id,
                "player1_id": player1_id,
                "player2_id": player2_id,
                "winner_id": winner_id,
                "reason": reason,
                "game_state": game_state,
            }
            match_repo.save_match(league_id, match_id, match_data)
        
        return {
            "success": True,
            "match_id": match_id,
            "winner_id": winner_id,
            "reason": reason
        }
    
    return {
        "success": True,
        "match_id": match_id,
        "status": "in_progress"
    }


def send_choose_parity_call(
    state: Dict[str, Any],
    player_endpoint: str,
    player_id: str,
    match_id: str,
    conversation_id: str,
    league_id: str = None,
    auth_token: str = None
) -> Optional[str]:
    """
    Send CHOOSE_PARITY_CALL to player for Even/Odd game.
    
    Message format from messages.pdf section 4.5.1
    
    Args:
        state: Shared state dictionary
        player_endpoint: Player's endpoint URL
        player_id: Player identifier
        match_id: Match identifier
        conversation_id: Conversation identifier
        league_id: League identifier
        auth_token: Authentication token
        
    Returns:
        Parity choice from player ("even" or "odd") or None if failed
    """
    if not LEAGUE_V2_AVAILABLE:
        return None
    
    logger = state["logger"]
    referee_id = state["referee_id"]
    
    # Create parity call
    request = MessageEnvelope.create(
        message_type="CHOOSE_PARITY_CALL",
        sender=f"referee:{referee_id}",
        conversation_id=conversation_id,
        payload={
            "action": "choose_parity",
            "available_choices": ["even", "odd"]
        },
        match_id=match_id,
        league_id=league_id,
        auth_token=auth_token
    )
    
    # Send and wait for CHOOSE_PARITY_RESPONSE
    try:
        response = requests.post(
            player_endpoint,
            json=request.to_dict(),
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            parity = data.get("payload", {}).get("parity_choice")
            logger.info("parity_call_success", player_id=player_id, parity=parity)
            return parity
    except Exception as e:
        logger.error("parity_call_failed", player_id=player_id, error=str(e))
    
    return None


def handle_choose_parity_response(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle CHOOSE_PARITY_RESPONSE from player.
    
    Message format from messages.pdf section 4.5.2
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Acknowledgment response
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    match_id = envelope.match_id
    
    # Extract player ID from sender
    sender_parts = envelope.sender.split(":")
    if len(sender_parts) != 2:
        raise LeagueError(
            ProtocolErrors.E013,
            context={"sender": envelope.sender}
        )
    
    player_id = sender_parts[1]
    
    # Extract parity choice
    parity_choice = envelope.payload.get("parity_choice")
    
    if not parity_choice:
        raise LeagueError(
            ProtocolErrors.E003,
            context={"missing_field": "parity_choice"}
        )
    
    # Validate parity choice
    if parity_choice not in ["even", "odd"]:
        raise LeagueError(
            ProtocolErrors.E004,
            context={"invalid_parity": parity_choice}
        )
    
    # Store parity choice in match state
    if match_id in state.get("parity_choices", {}):
        state["parity_choices"][match_id][player_id] = parity_choice
    else:
        if "parity_choices" not in state:
            state["parity_choices"] = {}
        state["parity_choices"][match_id] = {player_id: parity_choice}
    
    logger.info("parity_response_received", match_id=match_id, player_id=player_id, parity=parity_choice)
    
    # Send acknowledgment
    response = MessageEnvelope.create(
        message_type="CHOOSE_PARITY_ACKNOWLEDGMENT",
        sender=f"referee:{state['referee_id']}",
        conversation_id=envelope.conversation_id,
        payload={
            "status": "ACKNOWLEDGED",
            "parity_choice": parity_choice
        },
        match_id=match_id,
        league_id=envelope.league_id
    )
    
    return response.to_dict()


def handle_game_join_ack(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle GAME_JOIN_ACK from player (acknowledgment of game invitation).
    
    Message format from messages.pdf section 4.6
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Acknowledgment response
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    match_id = envelope.match_id
    
    # Extract player ID from sender
    sender_parts = envelope.sender.split(":")
    if len(sender_parts) != 2:
        raise LeagueError(
            ProtocolErrors.E013,
            context={"sender": envelope.sender}
        )
    
    player_id = sender_parts[1]
    
    # Track player join acknowledgment
    if "join_acks" not in state:
        state["join_acks"] = {}
    
    if match_id not in state["join_acks"]:
        state["join_acks"][match_id] = []
    
    state["join_acks"][match_id].append({
        "player_id": player_id,
        "timestamp": envelope.timestamp
    })
    
    logger.info("game_join_ack_received", match_id=match_id, player_id=player_id)
    
    # No response needed for ACK (it's already an acknowledgment)
    return {}


def send_game_join_ack(
    state: Dict[str, Any],
    player_endpoint: str,
    player_id: str,
    match_id: str,
    conversation_id: str,
    league_id: str = None
) -> bool:
    """
    Send GAME_JOIN_ACK to confirm player's game invitation response.
    
    This is sent by referee in response to GAME_INVITATION_RESPONSE.
    
    Args:
        state: Shared state dictionary
        player_endpoint: Player's endpoint URL
        player_id: Player identifier
        match_id: Match identifier
        conversation_id: Conversation identifier
        league_id: League identifier
        
    Returns:
        True if sent successfully
    """
    if not LEAGUE_V2_AVAILABLE:
        return False
    
    logger = state["logger"]
    referee_id = state["referee_id"]
    
    # Create ACK message
    ack = MessageEnvelope.create(
        message_type="GAME_JOIN_ACK",
        sender=f"referee:{referee_id}",
        conversation_id=conversation_id,
        payload={
            "status": "ACKNOWLEDGED",
            "match_id": match_id
        },
        match_id=match_id,
        league_id=league_id
    )
    
    try:
        response = requests.post(
            player_endpoint,
            json=ack.to_dict(),
            timeout=5
        )
        logger.info("game_join_ack_sent", player_id=player_id, match_id=match_id)
        return response.status_code == 200
    except Exception as e:
        logger.warning("game_join_ack_failed", player_id=player_id, error=str(e))
        return False

