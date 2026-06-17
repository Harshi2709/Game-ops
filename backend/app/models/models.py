from sqlalchemy import Column, String, Integer, Float, DateTime, Enum as SQLEnum, Text, Boolean
from sqlalchemy.sql import func
from .database import Base
import enum


class RegionEnum(str, enum.Enum):
    INDIA = "India"
    SEA = "SEA"
    EUROPE = "Europe"
    NA = "NA"
    LATAM = "LATAM"
    ME = "ME"


class DeviceEnum(str, enum.Enum):
    ANDROID = "Android"
    IOS = "iOS"
    PC = "PC"
    CONSOLE = "Console"


class ValidationTier(str, enum.Enum):
    AUTO_REJECT = "auto_reject"
    FLAGGED = "flagged"
    CLEARED = "cleared"


class ReviewStatus(str, enum.Enum):
    PENDING = "pending"
    CLEARED = "cleared"
    CONFIRMED_CHEAT = "confirmed_cheat"
    ESCALATED = "escalated"


class SkillTier(str, enum.Enum):
    BRONZE = "Bronze"
    SILVER = "Silver"
    GOLD = "Gold"
    ELITE = "Elite"
    UNRANKED = "Unranked"


class Match(Base):
    __tablename__ = "matches"
    
    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(String, nullable=False, index=True)
    match_id = Column(String, nullable=False, unique=True, index=True)
    region = Column(String, nullable=False)
    device = Column(String, nullable=False)
    ping = Column(Integer, nullable=False)
    score = Column(Integer, nullable=False)
    kills = Column(Integer, nullable=False)
    deaths = Column(Integer, nullable=False)
    match_duration_seconds = Column(Integer, nullable=False)
    submitted_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    disconnect_flag = Column(Boolean, default=False)
    season_id = Column(String, nullable=False, default="season_1", index=True)


class MatchValidation(Base):
    __tablename__ = "match_validation"
    
    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(String, nullable=False, unique=True, index=True)
    player_id = Column(String, nullable=False, index=True)
    validation_tier = Column(SQLEnum(ValidationTier), nullable=False, index=True)
    rules_triggered = Column(Text, nullable=False)  # JSON string of triggered rules
    anomaly_score = Column(Float, nullable=True)
    anomaly_tier = Column(String, nullable=True)  # new_player_population, established_player_baseline, insufficient_data
    anomaly_reason = Column(Text, nullable=True)  # Human-readable explanation
    review_status = Column(SQLEnum(ReviewStatus), nullable=False, default=ReviewStatus.PENDING, index=True)
    flagged_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by = Column(String, nullable=True)


class Player(Base):
    __tablename__ = "players"
    
    player_id = Column(String, primary_key=True, index=True)
    highest_validated_score = Column(Integer, default=0)
    skill_tier = Column(SQLEnum(SkillTier), default=SkillTier.UNRANKED)
    region = Column(String, nullable=True)
    current_leaderboard_rank_global = Column(Integer, nullable=True)
    current_leaderboard_rank_region = Column(Integer, nullable=True)
    total_matches = Column(Integer, default=0)
    validated_matches = Column(Integer, default=0)
    flagged_matches = Column(Integer, default=0)
    best_match_id = Column(String, nullable=True)
    best_match_kills = Column(Integer, default=0)
    best_match_deaths = Column(Integer, default=0)
    best_match_ping = Column(Integer, nullable=True)
    best_match_submitted_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class LeaderboardSnapshot(Base):
    __tablename__ = "leaderboard_snapshot"
    
    id = Column(Integer, primary_key=True, index=True)
    snapshot_type = Column(String, nullable=False)  # 'global' or region name
    player_id = Column(String, nullable=False)
    rank = Column(Integer, nullable=False)
    score = Column(Integer, nullable=False)
    kills = Column(Integer, nullable=False)
    deaths = Column(Integer, nullable=False)
    ping = Column(Integer, nullable=False)
    submitted_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Season(Base):
    __tablename__ = "seasons"
    
    id = Column(Integer, primary_key=True, index=True)
    season_id = Column(String, nullable=False, unique=True, index=True)
    name = Column(String, nullable=False)
    start_date = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True, index=True)
