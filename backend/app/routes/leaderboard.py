from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..models.database import get_db
from ..services.leaderboard import LeaderboardService

router = APIRouter(prefix="/api/leaderboard", tags=["leaderboard"])


@router.get("/global")
def get_global_leaderboard(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    """Get global leaderboard with pagination"""
    service = LeaderboardService(db)
    return service.get_leaderboard(region=None, limit=limit, offset=offset)


@router.get("/region/{region}")
def get_region_leaderboard(
    region: str,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    """Get region-specific leaderboard with pagination"""
    service = LeaderboardService(db)
    return service.get_leaderboard(region=region, limit=limit, offset=offset)
