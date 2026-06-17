from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
from typing import List

from ..models.database import get_db
from ..models.models import Season
from ..services.anomaly_orchestrator import AnomalyOrchestrator
from ..logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/seasons", tags=["seasons"])


class SeasonResponse(BaseModel):
    id: int
    season_id: str
    name: str
    start_date: str
    end_date: str | None
    is_active: bool


class NewSeasonRequest(BaseModel):
    name: str


@router.get("", response_model=List[SeasonResponse])
def get_seasons(db: Session = Depends(get_db)):
    """Get all seasons"""
    seasons = db.query(Season).order_by(Season.start_date.desc()).all()
    
    return [
        SeasonResponse(
            id=s.id,
            season_id=s.season_id,
            name=s.name,
            start_date=s.start_date.isoformat(),
            end_date=s.end_date.isoformat() if s.end_date else None,
            is_active=s.is_active
        )
        for s in seasons
    ]


@router.get("/current")
def get_current_season(db: Session = Depends(get_db)):
    """Get the currently active season"""
    season = db.query(Season).filter(Season.is_active == True).first()
    
    if not season:
        raise HTTPException(status_code=404, detail="No active season found")
    
    return SeasonResponse(
        id=season.id,
        season_id=season.season_id,
        name=season.name,
        start_date=season.start_date.isoformat(),
        end_date=season.end_date.isoformat() if season.end_date else None,
        is_active=season.is_active
    )


@router.post("/new")
def create_new_season(request: NewSeasonRequest, db: Session = Depends(get_db)):
    """
    End the current season and start a new one.
    This resets the leaderboard for the new season.
    """
    logger.info(f"Creating new season: {request.name}")
    
    # End current active season
    current_season = db.query(Season).filter(Season.is_active == True).first()
    if current_season:
        current_season.is_active = False
        current_season.end_date = datetime.utcnow()
        logger.info(f"Ended season {current_season.season_id}")
    
    # Determine next season ID
    all_seasons = db.query(Season).all()
    next_season_num = len(all_seasons) + 1
    new_season_id = f"season_{next_season_num}"
    
    # Create new season
    new_season = Season(
        season_id=new_season_id,
        name=request.name,
        start_date=datetime.utcnow(),
        is_active=True
    )
    db.add(new_season)
    db.commit()
    db.refresh(new_season)
    
    # Reset global anomaly detector (new population for new season)
    AnomalyOrchestrator.reset_global_detector()
    
    logger.info(f"Created new season {new_season_id}")
    
    return {
        "message": "New season created successfully",
        "season": SeasonResponse(
            id=new_season.id,
            season_id=new_season.season_id,
            name=new_season.name,
            start_date=new_season.start_date.isoformat(),
            end_date=None,
            is_active=True
        )
    }
