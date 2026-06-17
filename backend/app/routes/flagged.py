from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
import json

from ..models.database import get_db
from ..services.validation import ValidationService
from ..services.leaderboard import LeaderboardService
from ..routes.matches import EVENT_START_TIME

router = APIRouter(prefix="/api/flagged-players", tags=["flagged"])


class ReviewDecision(BaseModel):
    decision: str  # 'cleared' or 'confirmed_cheat'
    reviewer: str = "admin"


@router.get("")
def get_flagged_players(db: Session = Depends(get_db)):
    """Get review queue ordered by phase-based logic"""
    validator = ValidationService(db, EVENT_START_TIME)
    ml_phase = validator.is_ml_phase_active()
    
    flagged = validator.get_review_queue(ml_phase)
    
    results = []
    for validation in flagged:
        # Get the match details
        from ..models.models import Match
        match = db.query(Match).filter(Match.match_id == validation.match_id).first()
        
        results.append({
            "match_id": validation.match_id,
            "player_id": validation.player_id,
            "validation_tier": validation.validation_tier.value,
            "rules_triggered": json.loads(validation.rules_triggered),
            "anomaly_score": validation.anomaly_score,
            "anomaly_tier": validation.anomaly_tier,
            "anomaly_reason": validation.anomaly_reason,
            "review_status": validation.review_status.value,
            "flagged_at": validation.flagged_at.isoformat(),
            "match_details": {
                "score": match.score,
                "kills": match.kills,
                "deaths": match.deaths,
                "duration": match.match_duration_seconds,
                "ping": match.ping,
                "region": match.region
            } if match else None
        })
    
    return {
        "ml_phase_active": ml_phase,
        "total_flagged": len(results),
        "flagged_players": results
    }


@router.post("/{match_id}/review")
def review_flagged_match(
    match_id: str,
    decision: ReviewDecision,
    db: Session = Depends(get_db)
):
    """Review a flagged match"""
    validator = ValidationService(db, EVENT_START_TIME)
    
    if decision.decision not in ["cleared", "confirmed_cheat"]:
        raise HTTPException(status_code=400, detail="Invalid decision. Must be 'cleared' or 'confirmed_cheat'")
    
    success = validator.review_flagged_match(match_id, decision.decision, decision.reviewer)
    
    if not success:
        raise HTTPException(status_code=404, detail="Match not found or not flagged")
    
    # Update leaderboard if decision affects rankings
    from ..models.models import MatchValidation
    validation = db.query(MatchValidation).filter(
        MatchValidation.match_id == match_id
    ).first()
    
    if validation:
        leaderboard_service = LeaderboardService(db)
        
        if decision.decision == "cleared":
            leaderboard_service.handle_flag_cleared(validation.player_id)
        else:
            leaderboard_service.handle_flag_confirmed(validation.player_id, match_id)
    
    return {
        "match_id": match_id,
        "decision": decision.decision,
        "message": "Review completed successfully"
    }
