"""
League Manager Agent - Main entry point.

The League Manager coordinates player/referee registration,
creates match schedules, and maintains league standings.
"""

import sys
from pathlib import Path

# Add SDK to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "SHARED"))

from league_sdk.mcp_server import MCPServer
from league_sdk.config_loader import ConfigLoader
from league_sdk.logger import StructuredLogger
from league_sdk.repositories import StandingsRepository, RoundsRepository
from league_sdk.auth import TokenManager
from league_sdk.conversation import ConversationManager
from handlers import (
    register_player_handler,
    register_referee_handler,
    report_match_result_handler,
    get_standings_handler,
    start_league_handler,
    # League.v2 handlers
    handle_league_register_request,
    handle_referee_register_request,
    handle_standings_request,
    handle_match_result_report,
    handle_league_query,
)


def main():
    """Initialize and run the League Manager agent."""
    
    # Determine paths
    base_path = Path(__file__).parent.parent.parent
    config_path = base_path / "SHARED" / "config"
    data_path = base_path / "SHARED" / "data"
    logs_path = base_path / "SHARED" / "logs"
    
    # Load configuration
    config_loader = ConfigLoader(config_path)
    system_config = config_loader.load_system()
    
    # Setup logger
    logger = StructuredLogger(
        logs_path / "agents" / "league_manager.log.jsonl",
        "league_manager"
    )
    
    logger.info("initializing", version="1.0.0")
    
    # Initialize repositories
    standings_repo = StandingsRepository(data_path)
    rounds_repo = RoundsRepository(data_path)
    
    # Initialize league.v2 components
    token_manager = TokenManager(ttl_hours=system_config.security.token_ttl_hours)
    conversation_manager = ConversationManager()
    
    # Shared state (in production, use database)
    state = {
        "registered_players": [],
        "registered_referees": [],
        "matches": [],
        "league_id": system_config.default_league_id,
        "config_loader": config_loader,
        "standings_repo": standings_repo,
        "rounds_repo": rounds_repo,
        "logger": logger,
        "token_manager": token_manager,
        "conversation_manager": conversation_manager,
        "min_protocol_version": "league.v2",  # From genetic code.pdf spec
    }
    
    # Create MCP server with league.v2 support
    port = system_config.network.default_league_manager_port
    server = MCPServer("LeagueManager", port, logger)
    
    # Register league.v2 message handlers
    server.register_message_handler("LEAGUE_REGISTER_REQUEST", lambda env: handle_league_register_request(env, state))
    server.register_message_handler("REFEREE_REGISTER_REQUEST", lambda env: handle_referee_register_request(env, state))
    server.register_message_handler("STANDINGS_REQUEST", lambda env: handle_standings_request(env, state))
    server.register_message_handler("MATCH_RESULT_REPORT", lambda env: handle_match_result_report(env, state))
    server.register_message_handler("LEAGUE_QUERY", lambda env: handle_league_query(env, state))
    
    # Register tools
    server.register_tool(
        "register_player",
        lambda **kwargs: register_player_handler(state, **kwargs),
        "Register a player to the league",
        {
            "type": "object",
            "properties": {
                "player_id": {"type": "string", "description": "Player identifier"},
                "league_id": {"type": "string", "description": "League identifier"},
            },
            "required": ["player_id", "league_id"]
        }
    )
    
    server.register_tool(
        "register_referee",
        lambda **kwargs: register_referee_handler(state, **kwargs),
        "Register a referee to the league",
        {
            "type": "object",
            "properties": {
                "referee_id": {"type": "string", "description": "Referee identifier"},
            },
            "required": ["referee_id"]
        }
    )
    
    server.register_tool(
        "report_match_result",
        lambda **kwargs: report_match_result_handler(state, **kwargs),
        "Report a match result from a referee",
        {
            "type": "object",
            "properties": {
                "match_id": {"type": "string", "description": "Match identifier"},
                "winner_id": {"type": "string", "description": "Winner player ID or null for draw"},
                "player1_id": {"type": "string", "description": "Player 1 ID (for ad-hoc matches)"},
                "player2_id": {"type": "string", "description": "Player 2 ID (for ad-hoc matches)"},
                "player1_score": {"type": "integer", "description": "Player 1 score"},
                "player2_score": {"type": "integer", "description": "Player 2 score"},
                "result_type": {"type": "string", "description": "Result type (win/draw)"}
            },
            "required": ["match_id"]
        }
    )
    
    server.register_tool(
        "get_standings",
        lambda **kwargs: get_standings_handler(state, **kwargs),
        "Get current league standings",
        {
            "type": "object",
            "properties": {
                "league_id": {"type": "string", "description": "League identifier"},
            },
            "required": ["league_id"]
        }
    )
    
    server.register_tool(
        "start_league",
        lambda **kwargs: start_league_handler(state, **kwargs),
        "Start the league and generate match schedule",
        {
            "type": "object",
            "properties": {
                "league_id": {"type": "string", "description": "League identifier"},
            },
            "required": ["league_id"]
        }
    )
    
    logger.info("league_manager_ready", port=port)
    print(f"League Manager starting on http://localhost:{port}/mcp")
    
    # Start server
    server.run()


if __name__ == "__main__":
    main()

