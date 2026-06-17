from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime

from ..models.database import get_db
from ..models.models import Match, MatchValidation, Player, ValidationTier
from ..routes.matches import EVENT_START_TIME
from ..services.validation import ValidationService

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/event")
def get_event_stats(db: Session = Depends(get_db)):
    """Get event-level statistics"""
    
    # Total matches
    total_matches = db.query(Match).count()
    
    # Total unique players
    total_players = db.query(Player).count()
    
    # Flagged count
    flagged_count = db.query(MatchValidation).filter(
        MatchValidation.validation_tier == ValidationTier.FLAGGED
    ).count()
    
    # Auto-rejected count
    rejected_count = db.query(MatchValidation).filter(
        MatchValidation.validation_tier == ValidationTier.AUTO_REJECT
    ).count()
    
    # Cleared count
    cleared_count = db.query(MatchValidation).filter(
        MatchValidation.validation_tier == ValidationTier.CLEARED
    ).count()
    
    # Time since event start
    elapsed = datetime.utcnow() - EVENT_START_TIME
    elapsed_minutes = int(elapsed.total_seconds() / 60)
    
    # Check if ML phase is active
    validator = ValidationService(db, EVENT_START_TIME)
    ml_phase_active = validator.is_ml_phase_active()
    
    # Region breakdown
    from sqlalchemy import func
    region_stats = db.query(
        Match.region,
        func.count(Match.id).label('count')
    ).group_by(Match.region).all()
    
    region_breakdown = {stat.region: stat.count for stat in region_stats}
    
    return {
        "event_start_time": EVENT_START_TIME.isoformat(),
        "elapsed_minutes": elapsed_minutes,
        "ml_phase_active": ml_phase_active,
        "total_matches": total_matches,
        "total_players": total_players,
        "validation_breakdown": {
            "cleared": cleared_count,
            "flagged": flagged_count,
            "auto_rejected": rejected_count
        },
        "region_breakdown": region_breakdown
    }
