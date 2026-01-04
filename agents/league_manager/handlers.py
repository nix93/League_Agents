"""
League Manager Handlers - Business logic for league operations.

Supports both legacy JSON-RPC and league.v2 protocol with authentication.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List, TYPE_CHECKING

# Add SHARED to path if not already there
shared_path = Path(__file__).parent.parent.parent / "SHARED"
if str(shared_path) not in sys.path:
    sys.path.insert(0, str(shared_path))

# Import league.v2 protocol components
try:
    from league_sdk.protocol import MessageEnvelope, generate_utc_timestamp
    from league_sdk.auth import TokenManager
    from league_sdk.errors import ProtocolErrors, LeagueError, create_league_error
    from league_sdk.conversation import ConversationManager
    LEAGUE_V2_AVAILABLE = True
except ImportError:
    LEAGUE_V2_AVAILABLE = False
    # Define dummy types for type checking when imports fail
    if TYPE_CHECKING:
        from league_sdk.protocol import MessageEnvelope
        from league_sdk.errors import LeagueError


def register_player_handler(state: Dict[str, Any], player_id: str, league_id: str) -> Dict[str, Any]:
    """
    Handle player registration.
    
    Args:
        state: Shared state dictionary
        player_id: Player identifier
        league_id: League identifier
        
    Returns:
        Registration result
    """
    logger = state["logger"]
    config_loader = state["config_loader"]
    standings_repo = state["standings_repo"]
    
    # Check if player exists in config
    player_config = config_loader.get_player_config(player_id)
    if not player_config:
        logger.warning("player_registration_failed", player_id=player_id, reason="not_in_config")
        return {
            "success": False,
            "error": f"Player {player_id} not found in configuration"
        }
    
    # Check if already registered
    if player_id in state["registered_players"]:
        logger.info("player_already_registered", player_id=player_id)
        return {
            "success": True,
            "message": f"Player {player_id} already registered",
            "player_id": player_id
        }
    
    # Register player
    state["registered_players"].append(player_id)
    
    # Add to standings
    standings_repo.add_player_to_standings(league_id, player_id, player_config.display_name)
    
    logger.info("player_registered", player_id=player_id, league_id=league_id)
    
    return {
        "success": True,
        "message": f"Player {player_id} registered successfully",
        "player_id": player_id,
        "display_name": player_config.display_name
    }


def register_referee_handler(state: Dict[str, Any], referee_id: str) -> Dict[str, Any]:
    """
    Handle referee registration.
    
    Args:
        state: Shared state dictionary
        referee_id: Referee identifier
        
    Returns:
        Registration result
    """
    logger = state["logger"]
    config_loader = state["config_loader"]
    
    # Check if referee exists in config
    referee_config = config_loader.get_referee_config(referee_id)
    if not referee_config:
        logger.warning("referee_registration_failed", referee_id=referee_id, reason="not_in_config")
        return {
            "success": False,
            "error": f"Referee {referee_id} not found in configuration"
        }
    
    # Check if already registered
    if referee_id in state["registered_referees"]:
        logger.info("referee_already_registered", referee_id=referee_id)
        return {
            "success": True,
            "message": f"Referee {referee_id} already registered",
            "referee_id": referee_id
        }
    
    # Register referee
    state["registered_referees"].append(referee_id)
    
    logger.info("referee_registered", referee_id=referee_id)
    
    return {
        "success": True,
        "message": f"Referee {referee_id} registered successfully",
        "referee_id": referee_id,
        "display_name": referee_config.display_name
    }


def get_standings_handler(state: Dict[str, Any], league_id: str) -> Dict[str, Any]:
    """
    Get current league standings.
    
    Args:
        state: Shared state dictionary
        league_id: League identifier
        
    Returns:
        Current standings
    """
    logger = state["logger"]
    standings_repo = state["standings_repo"]
    
    standings = standings_repo.get_standings(league_id)
    
    logger.info("standings_retrieved", league_id=league_id)
    
    return standings


def report_match_result_handler(state: Dict[str, Any], match_id: str, 
                                 winner_id: str = None, player1_score: int = 0, 
                                 player2_score: int = 0, player1_id: str = None,
                                 player2_id: str = None, result_type: str = None) -> Dict[str, Any]:
    """
    Handle match result report from referee.
    
    Args:
        state: Shared state dictionary
        match_id: Match identifier
        winner_id: Winner player ID (None for draw)
        player1_score: Player 1 score
        player2_score: Player 2 score
        
    Returns:
        Result acknowledgment
    """
    logger = state["logger"]
    standings_repo = state["standings_repo"]
    league_id = state["league_id"]
    config_loader = state["config_loader"]
    
    # Find the match in state
    match = None
    for m in state["matches"]:
        if m["match_id"] == match_id:
            match = m
            break
    
    # If match not found in pre-registered list, check if player IDs were provided
    # This allows ad-hoc match reporting for testing/simulation purposes
    if not match:
        if player1_id and player2_id:
            # Ad-hoc match with player IDs provided
            logger.info("match_result_adhoc", match_id=match_id, 
                       player1_id=player1_id, player2_id=player2_id,
                       note="Match not pre-registered, using provided player IDs")
            # Use provided player IDs
        else:
            # No match record and no player IDs provided
            logger.warning("match_result_unknown_match", match_id=match_id,
                          reason="Match not in schedule and no player IDs provided")
            return {
                "success": False,
                "error": f"Match {match_id} not found in schedule and no player IDs provided"
            }
    else:
        # Use player IDs from match record
        player1_id = match["player1_id"]
        player2_id = match["player2_id"]
    
    # Update standings
    standings = standings_repo.get_standings(league_id)
    league_config = config_loader.load_league(league_id)
    scoring = league_config.scoring
    
    # Find player entries
    for entry in standings.get("standings", []):
        if entry["player_id"] == player1_id:
            entry["matches_played"] += 1
            if winner_id == player1_id:
                entry["wins"] += 1
                entry["points"] += scoring.win_points
            elif winner_id is None:
                entry["draws"] += 1
                entry["points"] += scoring.draw_points
            else:
                entry["losses"] += 1
                entry["points"] += scoring.loss_points
        
        elif entry["player_id"] == player2_id:
            entry["matches_played"] += 1
            if winner_id == player2_id:
                entry["wins"] += 1
                entry["points"] += scoring.win_points
            elif winner_id is None:
                entry["draws"] += 1
                entry["points"] += scoring.draw_points
            else:
                entry["losses"] += 1
                entry["points"] += scoring.loss_points
    
    # Sort standings by points, then wins, then draw difference (per spec Section 3.4.2)
    standings["standings"].sort(
        key=lambda x: (
            x["points"],                    # 1. Total points (descending)
            x["wins"],                      # 2. Number of wins (descending)
            x["draws"] - x["losses"]        # 3. Draw difference (descending)
        ),
        reverse=True
    )
    
    # Save updated standings
    standings_repo.update_standings(league_id, standings)
    
    # Mark match as completed (only if match was pre-registered)
    if match:
        match["status"] = "completed"
        match["winner_id"] = winner_id
    
    logger.info("match_result_processed", match_id=match_id, winner_id=winner_id, 
               player1_id=player1_id, player2_id=player2_id)
    
    # Broadcast standings update to all players
    if LEAGUE_V2_AVAILABLE:
        broadcast_standings_update(state, league_id)
    
    return {
        "success": True,
        "message": "Match result recorded",
        "match_id": match_id,
        "winner_id": winner_id
    }


def start_league_handler(state: Dict[str, Any], league_id: str) -> Dict[str, Any]:
    """
    Start the league and generate match schedule.
    
    Args:
        state: Shared state dictionary
        league_id: League identifier
        
    Returns:
        Schedule information
    """
    logger = state["logger"]
    
    players = state["registered_players"]
    referees = state["registered_referees"]
    
    if len(players) < 2:
        return {
            "success": False,
            "error": "Need at least 2 players to start league"
        }
    
    if len(referees) < 1:
        return {
            "success": False,
            "error": "Need at least 1 referee to start league"
        }
    
    # Generate round-robin schedule
    from scheduler import generate_round_robin_schedule
    matches = generate_round_robin_schedule(players, referees[0])
    
    state["matches"].extend(matches)
    
    logger.info("league_started", league_id=league_id, num_matches=len(matches))
    
    return {
        "success": True,
        "message": "League started",
        "num_matches": len(matches),
        "matches": matches
    }


# ============================================================================
# League.v2 Protocol Handlers
# ============================================================================

def handle_league_register_request(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle LEAGUE_REGISTER_REQUEST message (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Response envelope dictionary
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    token_manager = state.get("token_manager")
    conversation_manager = state.get("conversation_manager")
    
    # Extract player metadata from payload
    player_meta = envelope.payload.get("player_meta", {})
    display_name = player_meta.get("display_name")
    version = player_meta.get("version")
    protocol_version = player_meta.get("protocol_version", "league.v2")
    game_types = player_meta.get("game_types", [])
    
    # Extract player ID from sender (format: "player:P01")
    sender_parts = envelope.sender.split(":")
    if len(sender_parts) != 2 or sender_parts[0] != "player":
        raise LeagueError(
            ProtocolErrors.E013,
            context={"sender": envelope.sender}
        )
    
    player_id = sender_parts[1]
    league_id = envelope.league_id or state["league_id"]
    
    # Validate protocol version
    min_version = state.get("min_protocol_version", "league.v2")
    if protocol_version < min_version:
        raise LeagueError(
            ProtocolErrors.E018,
            context={
                "required_version": min_version,
                "provided_version": protocol_version
            }
        )
    
    # Use existing registration logic
    result = register_player_handler(state, player_id, league_id)
    
    if not result.get("success"):
        raise LeagueError(
            ProtocolErrors.E005,
            context={"player_id": player_id, "error": result.get("error")}
        )
    
    # Generate authentication token
    auth_token = None
    if token_manager:
        auth_token = token_manager.generate_token("player", player_id)
    
    # Create response
    response_payload = {
        "status": "ACCEPTED",
        "player_id": player_id,
        "display_name": result.get("display_name"),
        "league_id": league_id
    }
    
    if auth_token:
        response_payload["auth_token"] = auth_token
    
    response = MessageEnvelope.create(
        message_type="LEAGUE_REGISTER_RESPONSE",
        sender="league_manager",
        conversation_id=envelope.conversation_id,
        payload=response_payload,
        league_id=league_id
    )
    
    logger.info("league_register_v2_success", player_id=player_id, protocol_version=protocol_version)
    
    return response.to_dict()


def handle_referee_register_request(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle REFEREE_REGISTER_REQUEST message (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Response envelope dictionary
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    token_manager = state.get("token_manager")
    
    # Extract referee metadata from payload
    referee_meta = envelope.payload.get("referee_meta", {})
    display_name = referee_meta.get("display_name")
    version = referee_meta.get("version")
    protocol_version = referee_meta.get("protocol_version", "league.v2")
    game_types = referee_meta.get("game_types", [])
    
    # Extract referee ID from sender (format: "referee:REF01")
    sender_parts = envelope.sender.split(":")
    if len(sender_parts) != 2 or sender_parts[0] != "referee":
        raise LeagueError(
            ProtocolErrors.E013,
            context={"sender": envelope.sender}
        )
    
    referee_id = sender_parts[1]
    
    # Use existing registration logic
    result = register_referee_handler(state, referee_id)
    
    if not result.get("success"):
        raise LeagueError(
            ProtocolErrors.E006,
            context={"referee_id": referee_id, "error": result.get("error")}
        )
    
    # Generate authentication token
    auth_token = None
    if token_manager:
        auth_token = token_manager.generate_token("referee", referee_id)
    
    # Create response
    response_payload = {
        "status": "ACCEPTED",
        "referee_id": referee_id,
        "display_name": result.get("display_name")
    }
    
    if auth_token:
        response_payload["auth_token"] = auth_token
    
    response = MessageEnvelope.create(
        message_type="REFEREE_REGISTER_RESPONSE",
        sender="league_manager",
        conversation_id=envelope.conversation_id,
        payload=response_payload
    )
    
    logger.info("referee_register_v2_success", referee_id=referee_id, protocol_version=protocol_version)
    
    return response.to_dict()


def handle_standings_request(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle request for current standings (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Response envelope dictionary
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    league_id = envelope.league_id or state["league_id"]
    
    # Get standings
    standings = get_standings_handler(state, league_id)
    
    # Create response
    response = MessageEnvelope.create(
        message_type="STANDINGS_RESPONSE",
        sender="league_manager",
        conversation_id=envelope.conversation_id,
        payload=standings,
        league_id=league_id
    )
    
    logger.info("standings_request_v2", league_id=league_id)
    
    return response.to_dict()


def handle_match_result_report(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle MATCH_RESULT_REPORT message from referee (league.v2 protocol).
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Response envelope dictionary
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    
    # Extract match result data
    match_id = envelope.match_id
    payload = envelope.payload
    winner_id = payload.get("winner_id")
    player1_score = payload.get("player1_score", 0)
    player2_score = payload.get("player2_score", 0)
    outcome = payload.get("outcome")
    
    if not match_id:
        raise LeagueError(
            ProtocolErrors.E003,
            context={"missing_field": "match_id"}
        )
    
    # Process result
    result = report_match_result_handler(
        state,
        match_id,
        winner_id,
        player1_score,
        player2_score
    )
    
    if not result.get("success"):
        raise LeagueError(
            ProtocolErrors.E007,
            context={"match_id": match_id, "error": result.get("error")}
        )
    
    # Create response
    response = MessageEnvelope.create(
        message_type="MATCH_RESULT_ACKNOWLEDGMENT",
        sender="league_manager",
        conversation_id=envelope.conversation_id,
        payload={
            "status": "RECORDED",
            "match_id": match_id,
            "winner_id": winner_id
        },
        league_id=envelope.league_id,
        match_id=match_id
    )
    
    logger.info("match_result_report_v2", match_id=match_id, winner_id=winner_id)
    
    return response.to_dict()


def broadcast_round_announcement(state: Dict[str, Any], round_id: int, matches: List[Dict[str, Any]]) -> None:
    """
    Broadcast ROUND_ANNOUNCEMENT to all registered players.
    
    Message format from messages.pdf section 4.3.1
    
    Args:
        state: Shared state dictionary
        round_id: Round number
        matches: List of matches in this round
    """
    if not LEAGUE_V2_AVAILABLE:
        return
    
    logger = state["logger"]
    league_id = state["league_id"]
    config_loader = state["config_loader"]
    conversation_manager = state.get("conversation_manager")
    
    # Generate conversation ID
    if conversation_manager:
        conv_id = conversation_manager.generate_round_id(round_id)
    else:
        conv_id = f"conv-round-{round_id}-001"
    
    # Prepare matches payload
    matches_payload = []
    for match in matches:
        referee_config = config_loader.get_referee_config(match["referee_id"])
        referee_endpoint = referee_config.default_endpoint if referee_config else "http://localhost:8120/mcp"
        
        matches_payload.append({
            "match_id": match["match_id"],
            "game_type": match["game_type"],
            "player_A_id": match["player1_id"],
            "player_B_id": match["player2_id"],
            "referee_endpoint": referee_endpoint
        })
    
    # Create announcement message
    announcement = MessageEnvelope.create(
        message_type="ROUND_ANNOUNCEMENT",
        sender="league_manager",
        conversation_id=conv_id,
        payload={
            "matches": matches_payload
        },
        league_id=league_id,
        round_id=round_id
    )
    
    # Broadcast to all players
    import requests
    for player_id in state["registered_players"]:
        player_config = config_loader.get_player_config(player_id)
        if player_config:
            try:
                response = requests.post(
                    player_config.default_endpoint,
                    json=announcement.to_dict(),
                    timeout=5
                )
                logger.info("round_announcement_sent", player_id=player_id, round_id=round_id)
            except Exception as e:
                logger.warning("round_announcement_failed", player_id=player_id, error=str(e))


def broadcast_round_completed(state: Dict[str, Any], round_id: int, results: List[Dict[str, Any]]) -> None:
    """
    Broadcast ROUND_COMPLETED to all registered players.
    
    Message format from messages.pdf section 4.3.2
    
    Args:
        state: Shared state dictionary
        round_id: Round number that completed
        results: List of match results from this round
    """
    if not LEAGUE_V2_AVAILABLE:
        return
    
    logger = state["logger"]
    league_id = state["league_id"]
    config_loader = state["config_loader"]
    conversation_manager = state.get("conversation_manager")
    
    # Generate conversation ID
    if conversation_manager:
        conv_id = conversation_manager.generate_round_id(round_id)
    else:
        conv_id = f"conv-round-{round_id}-002"
    
    # Create completion message
    completion = MessageEnvelope.create(
        message_type="ROUND_COMPLETED",
        sender="league_manager",
        conversation_id=conv_id,
        payload={
            "results": results,
            "round_id": round_id
        },
        league_id=league_id,
        round_id=round_id
    )
    
    # Broadcast to all players
    import requests
    for player_id in state["registered_players"]:
        player_config = config_loader.get_player_config(player_id)
        if player_config:
            try:
                response = requests.post(
                    player_config.default_endpoint,
                    json=completion.to_dict(),
                    timeout=5
                )
                logger.info("round_completed_sent", player_id=player_id, round_id=round_id)
            except Exception as e:
                logger.warning("round_completed_failed", player_id=player_id, error=str(e))


def broadcast_league_completed(state: Dict[str, Any], final_standings: Dict[str, Any]) -> None:
    """
    Broadcast LEAGUE_COMPLETED to all agents (players and referees).
    
    Message format from messages.pdf section 4.4
    
    Args:
        state: Shared state dictionary
        final_standings: Final league standings
    """
    if not LEAGUE_V2_AVAILABLE:
        return
    
    logger = state["logger"]
    league_id = state["league_id"]
    config_loader = state["config_loader"]
    conversation_manager = state.get("conversation_manager")
    
    # Generate conversation ID
    if conversation_manager:
        conv_id = conversation_manager.generate_general_id()
    else:
        conv_id = f"conv-league-complete-001"
    
    # Create completion message
    completion = MessageEnvelope.create(
        message_type="LEAGUE_COMPLETED",
        sender="league_manager",
        conversation_id=conv_id,
        payload={
            "final_standings": final_standings,
            "status": "COMPLETED"
        },
        league_id=league_id
    )
    
    # Broadcast to all players
    import requests
    for player_id in state["registered_players"]:
        player_config = config_loader.get_player_config(player_id)
        if player_config:
            try:
                response = requests.post(
                    player_config.default_endpoint,
                    json=completion.to_dict(),
                    timeout=5
                )
                logger.info("league_completed_sent", player_id=player_id)
            except Exception as e:
                logger.warning("league_completed_failed", player_id=player_id, error=str(e))
    
    # Broadcast to all referees
    for referee_id in state["registered_referees"]:
        referee_config = config_loader.get_referee_config(referee_id)
        if referee_config:
            try:
                response = requests.post(
                    referee_config.default_endpoint,
                    json=completion.to_dict(),
                    timeout=5
                )
                logger.info("league_completed_sent", referee_id=referee_id)
            except Exception as e:
                logger.warning("league_completed_failed", referee_id=referee_id, error=str(e))


def broadcast_standings_update(state: Dict[str, Any], league_id: str) -> None:
    """
    Broadcast LEAGUE_STANDINGS_UPDATE to all players.
    
    Message format from messages.pdf section 4.8
    
    Args:
        state: Shared state dictionary
        league_id: League identifier
    """
    if not LEAGUE_V2_AVAILABLE:
        return
    
    logger = state["logger"]
    standings = get_standings_handler(state, league_id)
    config_loader = state["config_loader"]
    conversation_manager = state.get("conversation_manager")
    
    # Generate conversation ID
    if conversation_manager:
        conv_id = conversation_manager.generate_general_id()
    else:
        conv_id = f"conv-standings-update-{generate_utc_timestamp()}"
    
    # Create update message
    update = MessageEnvelope.create(
        message_type="LEAGUE_STANDINGS_UPDATE",
        sender="league_manager",
        conversation_id=conv_id,
        payload=standings,
        league_id=league_id
    )
    
    # Broadcast to all players
    import requests
    for player_id in state["registered_players"]:
        player_config = config_loader.get_player_config(player_id)
        if player_config:
            try:
                response = requests.post(
                    player_config.default_endpoint,
                    json=update.to_dict(),
                    timeout=5
                )
                logger.info("standings_update_sent", player_id=player_id)
            except Exception as e:
                logger.warning("standings_update_failed", player_id=player_id, error=str(e))


def handle_league_query(envelope: MessageEnvelope, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle LEAGUE_QUERY message (general query handler).
    
    Message format from messages.pdf section 4.9
    
    Args:
        envelope: Message envelope
        state: Shared state dictionary
        
    Returns:
        Response envelope dictionary (LEAGUE_QUERY_RESPONSE)
    """
    if not LEAGUE_V2_AVAILABLE:
        raise Exception("League.v2 protocol not available")
    
    logger = state["logger"]
    league_id = envelope.league_id or state["league_id"]
    
    # Extract query type from payload
    query_type = envelope.payload.get("query_type", "standings")
    
    # Handle different query types
    if query_type == "standings":
        result = get_standings_handler(state, league_id)
    else:
        raise LeagueError(
            ProtocolErrors.E003,
            context={"invalid_query_type": query_type}
        )
    
    # Create response
    response = MessageEnvelope.create(
        message_type="LEAGUE_QUERY_RESPONSE",
        sender="league_manager",
        conversation_id=envelope.conversation_id,
        payload={
            "query_type": query_type,
            "result": result
        },
        league_id=league_id
    )
    
    logger.info("league_query_v2", query_type=query_type, league_id=league_id)
    
    return response.to_dict()

