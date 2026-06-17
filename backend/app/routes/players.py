from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import json

from ..models.database import get_db
from ..models.models import Player, Match, MatchValidation

router = APIRouter(prefix="/api/players", tags=["players"])


@router.get("/{player_id}")
def get_player_profile(player_id: str, db: Session = Depends(get_db)):
    """Get player profile with match history and stats"""
    player = db.query(Player).filter(Player.player_id == player_id).first()
    
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    
    # Get match history
    matches = db.query(Match).filter(Match.player_id == player_id).order_by(
        Match.submitted_at.desc()
    ).limit(20).all()
    
    match_history = []
    for match in matches:
        validation = db.query(MatchValidation).filter(
            MatchValidation.match_id == match.match_id
        ).first()
        
        match_history.append({
            "match_id": match.match_id,
            "score": match.score,
            "kills": match.kills,
            "deaths": match.deaths,
            "duration": match.match_duration_seconds,
            "ping": match.ping,
            "region": match.region,
            "device": match.device,
            "submitted_at": match.submitted_at.isoformat(),
            "validation_tier": validation.validation_tier.value if validation else None,
            "review_status": validation.review_status.value if validation else None
        })
    
    # Get flag history
    flagged_validations = db.query(MatchValidation).filter(
        MatchValidation.player_id == player_id,
        MatchValidation.validation_tier.in_(["flagged", "auto_reject"])
    ).all()
    
    flag_history = []
    for validation in flagged_validations:
        flag_history.append({
            "match_id": validation.match_id,
            "validation_tier": validation.validation_tier.value,
            "rules_triggered": json.loads(validation.rules_triggered),
            "anomaly_score": validation.anomaly_score,
            "review_status": validation.review_status.value,
            "flagged_at": validation.flagged_at.isoformat()
        })
    
    return {
        "player_id": player.player_id,
        "highest_validated_score": player.highest_validated_score,
        "skill_tier": player.skill_tier,
        "region": player.region,
        "global_rank": player.current_leaderboard_rank_global,
        "region_rank": player.current_leaderboard_rank_region,
        "stats": {
            "total_matches": player.total_matches,
            "validated_matches": player.validated_matches,
            "flagged_matches": player.flagged_matches
        },
        "best_match": {
            "match_id": player.best_match_id,
            "score": player.highest_validated_score,
            "kills": player.best_match_kills,
            "deaths": player.best_match_deaths,
            "ping": player.best_match_ping,
            "submitted_at": player.best_match_submitted_at.isoformat() if player.best_match_submitted_at else None
        } if player.best_match_id else None,
        "match_history": match_history,
        "flag_history": flag_history
    }
