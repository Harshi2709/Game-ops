from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import csv
import io

from ..models.database import get_db
from ..models.models import Match, RegionEnum, DeviceEnum, Season
from ..services.validation import ValidationService
from ..services.leaderboard import LeaderboardService
from ..services.anomaly_orchestrator import AnomalyOrchestrator
from ..logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["matches"])

# Global state (in production, this would be in a proper state management system)
EVENT_START_TIME = datetime.utcnow()


def get_current_season_id(db: Session) -> str:
    """Get the current active season ID"""
    active_season = db.query(Season).filter(Season.is_active == True).first()
    if active_season:
        return active_season.season_id
    
    # Create default season if none exists
    default_season = Season(
        season_id="season_1",
        name="Season 1",
        is_active=True
    )
    db.add(default_season)
    db.commit()
    return "season_1"


class MatchSubmission(BaseModel):
    player_id: str
    match_id: str
    region: str
    device: str
    ping: int
    score: int
    kills: int
    deaths: int
    match_duration_seconds: int
    disconnect_flag: Optional[bool] = False


@router.post("/submit-score")
def submit_score(submission: MatchSubmission, db: Session = Depends(get_db)):
    """Submit a single match result"""
    
    logger.info(f"Match submission: {submission.match_id} for player {submission.player_id}")
    
    # Check if match already exists
    existing = db.query(Match).filter(Match.match_id == submission.match_id).first()
    if existing:
        logger.warning(f"Duplicate match ID: {submission.match_id}")
        raise HTTPException(status_code=400, detail="Match ID already exists")
    
    # Get current season
    season_id = get_current_season_id(db)
    
    # Create match record
    match = Match(
        player_id=submission.player_id,
        match_id=submission.match_id,
        region=submission.region,
        device=submission.device,
        ping=submission.ping,
        score=submission.score,
        kills=submission.kills,
        deaths=submission.deaths,
        match_duration_seconds=submission.match_duration_seconds,
        disconnect_flag=submission.disconnect_flag,
        season_id=season_id
    )
    
    db.add(match)
    db.commit()
    db.refresh(match)
    
    # Run validation
    validator = ValidationService(db, EVENT_START_TIME)
    
    # Get anomaly score using new three-tier system
    anomaly_result = AnomalyOrchestrator.get_anomaly_score(db, match)
    
    tier, rules = validator.validate_match(match, anomaly_result.score)
    validation = validator.create_validation_record(
        match, tier, rules, 
        anomaly_result.score,
        anomaly_result.tier,
        anomaly_result.reason
    )
    
    logger.info(
        f"Match {match.match_id} validated - Tier: {tier.value}, "
        f"Anomaly Score: {anomaly_result.score if anomaly_result.score else 'N/A'}, "
        f"Detection Tier: {anomaly_result.tier}"
    )
    
    # Update leaderboard if cleared
    if tier.value == "cleared":
        leaderboard_service = LeaderboardService(db)
        leaderboard_service.update_player_stats(submission.player_id, season_id)
        leaderboard_service.compute_skill_tiers(season_id)
    
    return {
        "match_id": match.match_id,
        "validation_tier": tier.value,
        "rules_triggered": rules,
        "anomaly_score": anomaly_result.score,
        "anomaly_tier": anomaly_result.tier,
        "anomaly_reason": anomaly_result.reason,
        "season_id": season_id,
        "message": "Match submitted successfully"
    }


@router.post("/submit-batch")
async def submit_batch(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Submit multiple matches via CSV upload"""
    
    logger.info(f"Batch upload started - File: {file.filename}")
    
    content = await file.read()
    csv_file = io.StringIO(content.decode('utf-8'))
    reader = csv.DictReader(csv_file)
    
    results = []
    validator = ValidationService(db, EVENT_START_TIME)
    leaderboard_service = LeaderboardService(db)
    
    for row in reader:
        try:
            # Parse row
            match_id = row['match_id']
            
            # Check if already exists
            existing = db.query(Match).filter(Match.match_id == match_id).first()
            if existing:
                results.append({"match_id": match_id, "status": "skipped", "reason": "already exists"})
                continue
            
            # Create match
            match = Match(
                player_id=row['player_id'],
                match_id=match_id,
                region=row['region'],
                device=row['device'],
                ping=int(row['ping']),
                score=int(row['score']),
                kills=int(row['kills']),
                deaths=int(row['deaths']),
                match_duration_seconds=int(row['match_duration_seconds']),
                disconnect_flag=row.get('disconnect_flag', 'false').lower() == 'true'
            )
            
            db.add(match)
            db.commit()
            db.refresh(match)
            
            # Validate
            anomaly_score = None
            if validator.is_ml_phase_active():
                if not anomaly_detector.is_fitted:
                    anomaly_detector.fit(db)
                if anomaly_detector.is_fitted:
                    anomaly_score = anomaly_detector.score(match)
            
            tier, rules = validator.validate_match(match, anomaly_score)
            validator.create_validation_record(match, tier, rules, anomaly_score)
            
            # Update leaderboard
            if tier.value == "cleared":
                leaderboard_service.update_player_stats(match.player_id)
            
            results.append({
                "match_id": match_id,
                "status": "processed",
                "validation_tier": tier.value
            })
            
        except Exception as e:
            results.append({
                "match_id": row.get('match_id', 'unknown'),
                "status": "error",
                "reason": str(e)
            })
    
    # Recompute skill tiers after batch
    leaderboard_service.compute_skill_tiers()
    
    logger.info(
        f"Batch upload completed - Total: {len(results)}, "
        f"Processed: {sum(1 for r in results if r['status'] == 'processed')}"
    )
    
    return {
        "total_processed": len(results),
        "results": results
    }
