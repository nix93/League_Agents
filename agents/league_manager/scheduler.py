"""
Round-robin scheduler for league matches.
"""

from typing import List, Dict, Any
import math


def generate_round_robin_schedule(player_ids: List[str], referee_id: str, game_type: str = "even_odd") -> List[Dict[str, Any]]:
    """
    Generate a round-robin tournament schedule.
    
    In a round-robin, every player plays against every other player exactly once.
    
    Args:
        player_ids: List of player identifiers
        referee_id: Referee to assign matches to
        game_type: Type of game to play
        
    Returns:
        List of match dictionaries
    """
    matches = []
    match_counter = 1
    round_counter = 1
    
    # Calculate number of matches per round (rough estimate)
    num_players = len(player_ids)
    matches_per_round = max(1, num_players // 2)
    
    # Generate all pairings
    pairing_idx = 0
    for i in range(len(player_ids)):
        for j in range(i + 1, len(player_ids)):
            # Determine which round this match belongs to
            current_round = (pairing_idx // matches_per_round) + 1
            
            match = {
                "match_id": f"R{current_round}M{match_counter}",
                "round_id": current_round,
                "player1_id": player_ids[i],
                "player2_id": player_ids[j],
                "referee_id": referee_id,
                "game_type": game_type,
                "status": "scheduled",
                "winner_id": None,
            }
            matches.append(match)
            match_counter += 1
            pairing_idx += 1
    
    return matches


def get_next_match(matches: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Get the next scheduled match.
    
    Args:
        matches: List of all matches
        
    Returns:
        Next match or None
    """
    for match in matches:
        if match["status"] == "scheduled":
            return match
    return None

