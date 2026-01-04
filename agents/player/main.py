"""
Player Agent - Main entry point.

The Player agent represents a participant in the league,
responding to match invitations and making moves during games.
"""

import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "SHARED"))

from league_sdk.mcp_server import MCPServer
from league_sdk.config_loader import ConfigLoader
from league_sdk.logger import StructuredLogger
from league_sdk.repositories import PlayerHistoryRepository
from league_sdk.auth import TokenManager
from league_sdk.conversation import ConversationManager
from handlers import (
    invite_to_match_handler,
    request_move_handler,
    handle_game_invitation,
    handle_move_request,
    handle_game_state_update,
    handle_game_over,
    handle_move_result,
    handle_round_announcement,
    handle_round_completed,
    handle_league_completed,
    handle_standings_update,
    handle_choose_parity_call,
    handle_game_join_ack,
)
from strategy_even_odd import (
    EvenOddStrategy,
    SmartEvenOddStrategy,
    AggressiveEvenOddStrategy,
    DefensiveEvenOddStrategy,
)


def main():
    """Initialize and run the Player agent."""
    
    parser = argparse.ArgumentParser(description="Player Agent")
    parser.add_argument("--player-id", default="P01", help="Player ID")
    parser.add_argument("--port", type=int, default=8101, help="Port number")
    args = parser.parse_args()
    
    player_id = args.player_id
    port = args.port
    
    # Determine paths
    base_path = Path(__file__).parent.parent.parent
    config_path = base_path / "SHARED" / "config"
    data_path = base_path / "SHARED" / "data"
    logs_path = base_path / "SHARED" / "logs"
    
    # Load configuration
    config_loader = ConfigLoader(config_path)
    system_config = config_loader.load_system()
    player_config = config_loader.get_player_config(player_id)
    
    if not player_config:
        print(f"Error: Player {player_id} not found in configuration")
        sys.exit(1)
    
    # Setup logger
    logger = StructuredLogger(
        logs_path / "agents" / f"player_{player_id}.log.jsonl",
        player_id
    )
    
    logger.info("initializing", version="1.0.0", player_id=player_id)
    
    # Load strategy based on player configuration
    strategy_name = player_config.strategy if hasattr(player_config, 'strategy') else 'random'
    
    if strategy_name == 'smart':
        strategy = SmartEvenOddStrategy()
    elif strategy_name == 'aggressive':
        strategy = AggressiveEvenOddStrategy()
    elif strategy_name == 'defensive':
        strategy = DefensiveEvenOddStrategy()
    else:
        strategy = EvenOddStrategy()  # Default to random
    
    logger.info("strategy_loaded", strategy=strategy.name, player_id=player_id)
    
    # Initialize repositories
    history_repo = PlayerHistoryRepository(data_path)
    
    # Shared state
    state = {
        "player_id": player_id,
        "player_config": player_config,
        "strategy": strategy,  # Store strategy instance
        "active_matches": {},  # match_id -> match_info
        "config_loader": config_loader,
        "history_repo": history_repo,
        "logger": logger,
        "system_config": system_config,
        "auth_token": None,  # Store after registration
        "token_manager": TokenManager(ttl_hours=24),
        "conversation_manager": ConversationManager(),
    }
    
    # Create MCP server
    server = MCPServer(f"Player-{player_id}", port, logger)
    
    # Register tools
    server.register_tool(
        "invite_to_match",
        lambda **kwargs: invite_to_match_handler(state, **kwargs),
        "Accept an invitation to a match",
        {
            "type": "object",
            "properties": {
                "match_id": {"type": "string"},
                "opponent_id": {"type": "string"},
            },
            "required": ["match_id", "opponent_id"]
        }
    )
    
    server.register_tool(
        "request_move",
        lambda **kwargs: request_move_handler(state, **kwargs),
        "Request player to make a move",
        {
            "type": "object",
            "properties": {
                "match_id": {"type": "string"},
                "game_state": {"type": "object"},
            },
            "required": ["match_id", "game_state"]
        }
    )
    
    # Register league.v2 protocol handlers
    server.register_message_handler(
        "GAME_INVITATION",
        lambda envelope: handle_game_invitation(envelope, state)
    )
    
    server.register_message_handler(
        "MOVE_REQUEST",
        lambda envelope: handle_move_request(envelope, state)
    )
    
    server.register_message_handler(
        "GAME_STATE_UPDATE",
        lambda envelope: handle_game_state_update(envelope, state)
    )
    
    server.register_message_handler(
        "GAME_OVER",
        lambda envelope: handle_game_over(envelope, state)
    )
    
    server.register_message_handler(
        "MOVE_RESULT",
        lambda envelope: handle_move_result(envelope, state)
    )
    
    # Register broadcast message handlers
    server.register_message_handler(
        "ROUND_ANNOUNCEMENT",
        lambda envelope: handle_round_announcement(envelope, state)
    )
    
    server.register_message_handler(
        "ROUND_COMPLETED",
        lambda envelope: handle_round_completed(envelope, state)
    )
    
    server.register_message_handler(
        "LEAGUE_COMPLETED",
        lambda envelope: handle_league_completed(envelope, state)
    )
    
    server.register_message_handler(
        "LEAGUE_STANDINGS_UPDATE",
        lambda envelope: handle_standings_update(envelope, state)
    )
    
    server.register_message_handler(
        "CHOOSE_PARITY_CALL",
        lambda envelope: handle_choose_parity_call(envelope, state)
    )
    
    server.register_message_handler(
        "GAME_JOIN_ACK",
        lambda envelope: handle_game_join_ack(envelope, state)
    )
    
    logger.info("player_ready", port=port, player_id=player_id)
    print(f"Player {player_id} starting on http://localhost:{port}/mcp")
    
    # Start server
    server.run()


if __name__ == "__main__":
    main()

