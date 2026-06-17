from typing import List, Dict, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from ..models.models import Match, MatchValidation, Player, ValidationTier, ReviewStatus
from ..logger import get_logger

logger = get_logger(__name__)


class LeaderboardService:
    """
    Manages leaderboard computation and ranking.
    
    Ranking logic:
    - Highest validated score
    - Tie-breaking: higher kills -> lower deaths -> lower ping -> earlier timestamp
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.last_updated = None
    
    def update_player_stats(self, player_id: str, season_id: str = "season_1"):
        """Update a player's aggregate stats after new match validation"""
        logger.debug(f"Updating stats for player {player_id} in season {season_id}")
        player = self.db.query(Player).filter(Player.player_id == player_id).first()
        
        if not player:
            player = Player(player_id=player_id)
            self.db.add(player)
        
        # Get all matches for this player in this season
        total_matches = self.db.query(Match).filter(
            Match.player_id == player_id,
            Match.season_id == season_id
        ).count()
        
        # Get validated matches
        validated_matches = self.db.query(MatchValidation).filter(
            MatchValidation.player_id == player_id,
            MatchValidation.validation_tier == ValidationTier.CLEARED
        ).count()
        
        # Get flagged matches
        flagged_matches = self.db.query(MatchValidation).filter(
            MatchValidation.player_id == player_id,
            MatchValidation.validation_tier == ValidationTier.FLAGGED
        ).count()
        
        # Find highest validated score in this season
        best_validation = self.db.query(MatchValidation).join(
            Match, MatchValidation.match_id == Match.match_id
        ).filter(
            MatchValidation.player_id == player_id,
            MatchValidation.validation_tier == ValidationTier.CLEARED,
            Match.season_id == season_id
        ).all()
        
        if best_validation:
            best_match_ids = [v.match_id for v in best_validation]
            best_match = self.db.query(Match).filter(
                Match.match_id.in_(best_match_ids)
            ).order_by(
                Match.score.desc(),
                Match.kills.desc(),
                Match.deaths.asc(),
                Match.ping.asc(),
                Match.submitted_at.asc()
            ).first()
            
            if best_match:
                player.highest_validated_score = best_match.score
                player.best_match_id = best_match.match_id
                player.best_match_kills = best_match.kills
                player.best_match_deaths = best_match.deaths
                player.best_match_ping = best_match.ping
                player.best_match_submitted_at = best_match.submitted_at
                player.region = best_match.region
        
        player.total_matches = total_matches
        player.validated_matches = validated_matches
        player.flagged_matches = flagged_matches
        
        self.db.commit()
        self.db.refresh(player)
        
        return player
    
    def compute_skill_tiers(self, season_id: str = "season_1"):
        """
        Compute skill tiers based on percentile ranks for a specific season.
        Bronze: bottom 40%
        Silver: 40-70%
        Gold: 70-90%
        Elite: top 10%
        """
        logger.info(f"Computing skill tiers for all players in season {season_id}")
        # Get all players with validated matches in this season
        players = self.db.query(Player).join(
            Match, Player.player_id == Match.player_id
        ).filter(
            Player.validated_matches > 0,
            Match.season_id == season_id
        ).distinct().order_by(Player.highest_validated_score.asc()).all()
        
        total = len(players)
        if total == 0:
            return
        
        for idx, player in enumerate(players):
            percentile = (idx + 1) / total
            
            if percentile <= 0.40:
                player.skill_tier = "Bronze"
            elif percentile <= 0.70:
                player.skill_tier = "Silver"
            elif percentile <= 0.90:
                player.skill_tier = "Gold"
            else:
                player.skill_tier = "Elite"
        
        self.db.commit()
    
    def get_leaderboard(self, region: Optional[str] = None, 
                       limit: int = 100, offset: int = 0, season_id: str = "season_1") -> Dict:
        """
        Get leaderboard with proper ranking and tie-breaking for a specific season.
        
        Returns dict with:
        - leaderboard: list of ranked players
        - last_updated: timestamp
        - total_players: total count
        - season_id: current season
        """
        logger.info(f"Fetching leaderboard - Season: {season_id}, Region: {region or 'global'}, Limit: {limit}, Offset: {offset}")
        
        # Join with Match to filter by season
        query = self.db.query(Player).join(
            Match, Player.best_match_id == Match.match_id
        ).filter(
            Player.validated_matches > 0,
            Match.season_id == season_id
        )
        
        if region:
            query = query.filter(Player.region == region)
        
        # Order by tie-breaking rules
        query = query.order_by(
            Player.highest_validated_score.desc(),
            Player.best_match_kills.desc(),
            Player.best_match_deaths.asc(),
            Player.best_match_ping.asc(),
            Player.best_match_submitted_at.asc()
        )
        
        total_players = query.count()
        players = query.limit(limit).offset(offset).all()
        
        # Assign ranks
        leaderboard = []
        for idx, player in enumerate(players, start=offset + 1):
            leaderboard.append({
                "rank": idx,
                "player_id": player.player_id,
                "score": player.highest_validated_score,
                "kills": player.best_match_kills,
                "deaths": player.best_match_deaths,
                "ping": player.best_match_ping,
                "region": player.region,
                "skill_tier": player.skill_tier,
                "submitted_at": player.best_match_submitted_at.isoformat() if player.best_match_submitted_at else None
            })
            
            # Update player's rank in database
            if region:
                player.current_leaderboard_rank_region = idx
            else:
                player.current_leaderboard_rank_global = idx
        
        self.db.commit()
        self.last_updated = datetime.utcnow()
        
        return {
            "leaderboard": leaderboard,
            "last_updated": self.last_updated.isoformat(),
            "total_players": total_players,
            "region": region or "global",
            "season_id": season_id
        }
    
    def handle_flag_cleared(self, player_id: str):
        """
        When a flagged match is cleared, recalculate player's best score
        and update leaderboard position.
        """
        self.update_player_stats(player_id)
        self.compute_skill_tiers()
    
    def handle_flag_confirmed(self, player_id: str, match_id: str):
        """
        When a flagged match is confirmed as cheat, ensure it doesn't count
        and the next-highest valid score is used.
        """
        player = self.db.query(Player).filter(Player.player_id == player_id).first()
        
        if player and player.best_match_id == match_id:
            # This was the player's best match, find next best
            self.update_player_stats(player_id)
        
        self.compute_skill_tiers()
