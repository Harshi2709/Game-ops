from typing import List, Dict
from collections import defaultdict
from sqlalchemy.orm import Session
from ..models.models import Player, Match


class MatchmakingService:
    """
    Matchmaking logic:
    1. Group by region
    2. Within region, group by skill tier
    3. Within tier, enforce ping tolerance (80ms, fallback 120ms)
    4. Device type as tiebreaker only
    5. Cross-region matching if <2 players available
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.ping_tolerance_first = 80
        self.ping_tolerance_fallback = 120
        self.min_players_per_group = 4
        self.min_players_cross_region = 2
    
    def get_active_players(self) -> List[Dict]:
        """
        Get all players who are eligible for matchmaking.
        For simplicity, we consider all players with validated matches.
        """
        players = self.db.query(Player).filter(
            Player.validated_matches > 0
        ).all()
        
        # Get their most recent match for device info
        player_data = []
        for player in players:
            latest_match = self.db.query(Match).filter(
                Match.player_id == player.player_id
            ).order_by(Match.submitted_at.desc()).first()
            
            if latest_match:
                player_data.append({
                    "player_id": player.player_id,
                    "region": player.region,
                    "skill_tier": player.skill_tier,
                    "ping": latest_match.ping,
                    "device": latest_match.device
                })
        
        return player_data
    
    def create_matchmaking_groups(self) -> List[Dict]:
        """
        Create matchmaking groups following the priority order.
        """
        players = self.get_active_players()
        groups = []
        used_players = set()
        
        # Group by region and skill tier
        region_tier_groups = defaultdict(list)
        for player in players:
            key = (player["region"], player["skill_tier"])
            region_tier_groups[key].append(player)
        
        # Process each region-tier group
        for (region, tier), player_list in region_tier_groups.items():
            if len(player_list) < 2:
                continue
            
            # Sort by ping for easier grouping
            player_list.sort(key=lambda p: p["ping"])
            
            # Try to create groups with first ping tolerance
            remaining = [p for p in player_list if p["player_id"] not in used_players]
            groups_created = self._create_ping_groups(
                remaining, self.ping_tolerance_first, region, tier
            )
            
            for group in groups_created:
                groups.append(group)
                for p in group["players"]:
                    used_players.add(p["player_id"])
            
            # For small groups, try fallback tolerance
            remaining = [p for p in player_list if p["player_id"] not in used_players]
            if len(remaining) >= 2:
                groups_created = self._create_ping_groups(
                    remaining, self.ping_tolerance_fallback, region, tier
                )
                
                for group in groups_created:
                    if len(group["players"]) >= 2:
                        groups.append(group)
                        for p in group["players"]:
                            used_players.add(p["player_id"])
        
        # Handle cross-region matching for remaining players
        remaining_players = [p for p in players if p["player_id"] not in used_players]
        if len(remaining_players) >= self.min_players_cross_region:
            # Group by skill tier only
            tier_groups = defaultdict(list)
            for player in remaining_players:
                tier_groups[player["skill_tier"]].append(player)
            
            for tier, player_list in tier_groups.items():
                if len(player_list) >= self.min_players_cross_region:
                    # Sort by ping
                    player_list.sort(key=lambda p: p["ping"])
                    
                    # Create cross-region groups
                    cross_groups = self._create_ping_groups(
                        player_list, self.ping_tolerance_fallback, "Cross-Region", tier
                    )
                    
                    for group in cross_groups:
                        if len(group["players"]) >= self.min_players_cross_region:
                            group["cross_region"] = True
                            group["connection_warning"] = "Cross-region match - expect higher latency"
                            groups.append(group)
        
        return groups
    
    def _create_ping_groups(self, players: List[Dict], ping_tolerance: int,
                           region: str, tier: str) -> List[Dict]:
        """Create groups within ping tolerance"""
        groups = []
        remaining = players.copy()
        
        while remaining:
            # Start a new group with the first player
            anchor = remaining.pop(0)
            group_players = [anchor]
            
            # Add players within ping tolerance
            to_remove = []
            for player in remaining:
                ping_diff = abs(player["ping"] - anchor["ping"])
                if ping_diff <= ping_tolerance:
                    group_players.append(player)
                    to_remove.append(player)
            
            # Remove added players
            for player in to_remove:
                remaining.remove(player)
            
            # Only create group if it meets minimum size (or 2+ for cross-region)
            if len(group_players) >= 2:
                pings = [p["ping"] for p in group_players]
                avg_ping = sum(pings) / len(pings)
                
                groups.append({
                    "region": region,
                    "skill_tier": tier,
                    "players": group_players,
                    "player_count": len(group_players),
                    "avg_ping": round(avg_ping, 1),
                    "ping_range": f"{min(pings)}-{max(pings)}",
                    "cross_region": False,
                    "connection_warning": None
                })
        
        return groups
    
    def get_matchmaking_summary(self) -> Dict:
        """Get summary of current matchmaking state"""
        groups = self.create_matchmaking_groups()
        
        total_players = sum(g["player_count"] for g in groups)
        cross_region_groups = sum(1 for g in groups if g.get("cross_region", False))
        
        return {
            "total_groups": len(groups),
            "total_players_matched": total_players,
            "cross_region_groups": cross_region_groups,
            "groups": groups
        }
