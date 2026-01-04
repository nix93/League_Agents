"""
Referee Agent - Main entry point.

The Referee manages individual matches, validates moves,
enforces game rules, and reports results to the League Manager.
"""

import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "SHARED"))

from league_sdk.mcp_server import MCPServer
from league_sdk.config_loader import ConfigLoader
from league_sdk.logger import StructuredLogger
from league_sdk.repositories import MatchRepository
from league_sdk.auth import TokenManager
from league_sdk.conversation import ConversationManager
from handlers import (
    start_match_handler,
    submit_move_handler,
    get_game_state_handler,
    handle_game_invitation_response,
    handle_move_submission,
    handle_game_state_request,
    handle_choose_parity_response,
    handle_game_join_ack,
    orchestrate_match_v2,
)


def main():
    """Initialize and run the Referee agent."""
    
    parser = argparse.ArgumentParser(description="Referee Agent")
    parser.add_argument("--referee-id", default="REF01", help="Referee ID")
    parser.add_argument("--port", type=int, default=8120, help="Port number")
    args = parser.parse_args()
    
    referee_id = args.referee_id
    port = args.port
    
    # Determine paths
    base_path = Path(__file__).parent.parent.parent
    config_path = base_path / "SHARED" / "config"
    data_path = base_path / "SHARED" / "data"
    logs_path = base_path / "SHARED" / "logs"
    
    # Load configuration
    config_loader = ConfigLoader(config_path)
    system_config = config_loader.load_system()
    referee_config = config_loader.get_referee_config(referee_id)
    
    if not referee_config:
        print(f"Error: Referee {referee_id} not found in configuration")
        sys.exit(1)
    
    # Setup logger
    logger = StructuredLogger(
        logs_path / "agents" / f"referee_{referee_id}.log.jsonl",
        referee_id
    )
    
    logger.info("initializing", version="1.0.0", referee_id=referee_id)
    
    # Initialize repositories
    match_repo = MatchRepository(data_path)
    
    # Shared state
    state = {
        "referee_id": referee_id,
        "referee_config": referee_config,
        "current_matches": {},  # match_id -> match_state
        "match_acceptances": {},  # Track player acceptances for v2
        "config_loader": config_loader,
        "match_repo": match_repo,
        "logger": logger,
        "system_config": system_config,
        "token_manager": TokenManager(ttl_hours=24),
        "conversation_manager": ConversationManager(),
    }
    
    # Create MCP server
    server = MCPServer(f"Referee-{referee_id}", port, logger)
    
    # Register tools
    server.register_tool(
        "start_match",
        lambda **kwargs: start_match_handler(
            state, 
            kwargs['match_id'], 
            kwargs['player1_id'], 
            kwargs['player2_id'], 
            kwargs['game_type'], 
            kwargs['league_id']
        ),
        "Start a new match between two players",
        {
            "type": "object",
            "properties": {
                "match_id": {"type": "string"},
                "player1_id": {"type": "string"},
                "player2_id": {"type": "string"},
                "game_type": {"type": "string"},
                "league_id": {"type": "string"},
            },
            "required": ["match_id", "player1_id", "player2_id", "game_type", "league_id"]
        }
    )
    
    server.register_tool(
        "submit_move",
        lambda **kwargs: submit_move_handler(
            state, kwargs['match_id'], kwargs['player_id'], kwargs['move']
        ),
        "Submit a move for a player in a match",
        {
            "type": "object",
            "properties": {
                "match_id": {"type": "string"},
                "player_id": {"type": "string"},
                "move": {"type": "object"},
            },
            "required": ["match_id", "player_id", "move"]
        }
    )
    
    server.register_tool(
        "get_game_state",
        lambda **kwargs: get_game_state_handler(
            state, kwargs['match_id'], kwargs.get('player_id')
        ),
        "Get current game state for a match",
        {
            "type": "object",
            "properties": {
                "match_id": {"type": "string"},
                "player_id": {"type": "string"},
            },
            "required": ["match_id"]
        }
    )
    
    # Register league.v2 protocol handlers
    server.register_message_handler(
        "GAME_INVITATION_RESPONSE",
        lambda envelope: handle_game_invitation_response(envelope, state)
    )
    
    server.register_message_handler(
        "MOVE_SUBMISSION",
        lambda envelope: handle_move_submission(envelope, state)
    )
    
    server.register_message_handler(
        "GAME_STATE_REQUEST",
        lambda envelope: handle_game_state_request(envelope, state)
    )
    
    server.register_message_handler(
        "CHOOSE_PARITY_RESPONSE",
        lambda envelope: handle_choose_parity_response(envelope, state)
    )
    
    server.register_message_handler(
        "GAME_JOIN_ACK",
        lambda envelope: handle_game_join_ack(envelope, state)
    )
    
    # Register v2 match orchestration tool
    server.register_tool(
        "start_match_v2",
        lambda **kwargs: orchestrate_match_v2(
            state, 
            kwargs['match_id'], 
            kwargs['player1_id'], 
            kwargs['player2_id'], 
            kwargs['game_type'], 
            kwargs['league_id']
        ),
        "Start and orchestrate a new match using league.v2 protocol",
        {
            "type": "object",
            "properties": {
                "match_id": {"type": "string"},
                "player1_id": {"type": "string"},
                "player2_id": {"type": "string"},
                "game_type": {"type": "string"},
                "league_id": {"type": "string"},
            },
            "required": ["match_id", "player1_id", "player2_id", "game_type", "league_id"]
        }
    )
    
    logger.info("referee_ready", port=port, referee_id=referee_id)
    print(f"Referee {referee_id} starting on http://localhost:{port}/mcp")
    
    # Start server
    server.run()


if __name__ == "__main__":
    main()

