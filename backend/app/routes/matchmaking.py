from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..models.database import get_db
from ..services.matchmaking import MatchmakingService

router = APIRouter(prefix="/api/matchmaking", tags=["matchmaking"])


@router.get("/groups")
def get_matchmaking_groups(db: Session = Depends(get_db)):
    """Get current suggested matchmaking groups"""
    service = MatchmakingService(db)
    return service.get_matchmaking_summary()
