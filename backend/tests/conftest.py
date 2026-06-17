"""
Shared test fixtures for all test modules.
"""
import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.models.database import Base
from app.models.models import Match, MatchValidation, Player, ValidationTier, ReviewStatus
from app.services.validation import ValidationService
from app.services.leaderboard import LeaderboardService
from app.services.matchmaking import MatchmakingService
from app.ml.anomaly_detector import AnomalyDetector

# Test database
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture
def engine():
    """Create test database engine"""
    engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db(engine):
    """Create test database session"""
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()
    yield db
    db.close()


@pytest.fixture
def event_start_recent():
    """Event started 30 minutes ago (rule-based phase)"""
    return datetime.utcnow() - timedelta(minutes=30)


@pytest.fixture
def event_start_old():
    """Event started 120 minutes ago (ML phase)"""
    return datetime.utcnow() - timedelta(minutes=120)


@pytest.fixture
def validator_rule_phase(db, event_start_recent):
    """ValidationService in rule-based phase"""
    return ValidationService(db, event_start_recent)


@pytest.fixture
def validator_ml_phase(db, event_start_old):
    """ValidationService in ML phase"""
    return ValidationService(db, event_start_old)


@pytest.fixture
def leaderboard_service(db):
    """LeaderboardService instance"""
    return LeaderboardService(db)


@pytest.fixture
def matchmaking_service(db):
    """MatchmakingService instance"""
    return MatchmakingService(db)


@pytest.fixture
def anomaly_detector():
    """AnomalyDetector instance"""
    return AnomalyDetector()


def create_test_match(
    player_id="P001",
    match_id="M001",
    region="India",
    device="PC",
    ping=50,
    score=3000,
    kills=20,
    deaths=5,
    duration=400,
    disconnect=False
):
    """Helper to create a test match"""
    return Match(
        player_id=player_id,
        match_id=match_id,
        region=region,
        device=device,
        ping=ping,
        score=score,
        kills=kills,
        deaths=deaths,
        match_duration_seconds=duration,
        disconnect_flag=disconnect
    )


def create_validated_match(
    db,
    player_id="P001",
    match_id="M001",
    score=3000,
    kills=20,
    deaths=5,
    ping=50,
    region="India",
    submitted_at=None
):
    """Helper to create a validated match with database records"""
    if submitted_at is None:
        submitted_at = datetime.utcnow()
    
    match = Match(
        player_id=player_id,
        match_id=match_id,
        region=region,
        device="PC",
        ping=ping,
        score=score,
        kills=kills,
        deaths=deaths,
        match_duration_seconds=400,
        submitted_at=submitted_at
    )
    db.add(match)
    
    validation = MatchValidation(
        match_id=match_id,
        player_id=player_id,
        validation_tier=ValidationTier.CLEARED,
        rules_triggered='["all_checks_passed"]',
        review_status=ReviewStatus.CLEARED
    )
    db.add(validation)
    db.commit()
    
    return match, validation


# Export helper functions
pytest.create_test_match = create_test_match
pytest.create_validated_match = create_validated_match
