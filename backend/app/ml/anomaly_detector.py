import numpy as np
from typing import Dict, List
from sklearn.preprocessing import StandardScaler
from sqlalchemy.orm import Session
from ..models.models import Match, MatchValidation, ValidationTier
from ..logger import get_logger

logger = get_logger(__name__)


class AnomalyDetector:
    def __init__(self):
        self.scaler = StandardScaler()
        self.is_fitted = False
        self.feature_means = None
        self.feature_stds = None
    
    def extract_features(self, match: Match) -> np.ndarray:
        duration_seconds = match.match_duration_seconds
        duration_minutes = duration_seconds / 60.0
        
        # Calculate features
        score_per_second = match.score / duration_seconds if duration_seconds > 0 else 0
        kills_per_second = match.kills / duration_seconds if duration_seconds > 0 else 0
        kd_ratio = match.kills / match.deaths if match.deaths > 0 else match.kills
        score_per_kill = match.score / match.kills if match.kills > 0 else 0
        deaths_per_minute = match.deaths / duration_minutes if duration_minutes > 0 else 0
        
        return np.array([
            score_per_second,
            kills_per_second,
            kd_ratio,
            score_per_kill,
            deaths_per_minute
        ])
    
    def fit(self, db: Session):
        
        logger.info("Fitting anomaly detection model on cleared matches")
        # Get all cleared matches
        cleared_validations = db.query(MatchValidation).filter(
            MatchValidation.validation_tier == ValidationTier.CLEARED
        ).all()
        
        if len(cleared_validations) < 10:
            # Not enough data to fit
            logger.warning(f"Insufficient data for ML model: {len(cleared_validations)} cleared matches (need 10+)")
            return False
        
        # Get the corresponding matches
        match_ids = [v.match_id for v in cleared_validations]
        matches = db.query(Match).filter(Match.match_id.in_(match_ids)).all()
        
        if len(matches) < 10:
            logger.warning(f"Insufficient matches found: {len(matches)} (need 10+)")
            return False
        
        # Extract features
        features = np.array([self.extract_features(m) for m in matches])
        
        # Fit scaler
        self.scaler.fit(features)
        self.is_fitted = True
        
        # Store means and stds for z-score calculation
        self.feature_means = features.mean(axis=0)
        self.feature_stds = features.std(axis=0)
        
        logger.info(f"Anomaly detection model fitted successfully on {len(matches)} cleared matches")
        return True
    
    def score(self, match: Match) -> float:
        """
        Score a match for anomaly.
        Returns a value between 0 and 1, where higher = more anomalous.
        """
        if not self.is_fitted:
            logger.debug("ML model not fitted yet, returning None")
            return None
        
        # Extract features
        features = self.extract_features(match).reshape(1, -1)
        
        # Calculate z-scores for each feature
        z_scores = np.abs((features - self.feature_means) / (self.feature_stds + 1e-8))
        
        # Aggregate z-scores: use max z-score across features
        max_z_score = np.max(z_scores)
        
        # Convert to 0-1 scale using sigmoid-like function
        # Z-score of 3 -> ~0.5, Z-score of 6 -> ~0.8, Z-score of 10 -> ~0.95
        anomaly_score = 1 - np.exp(-max_z_score / 4)
        
        logger.debug(f"Match {match.match_id} anomaly score: {anomaly_score:.3f} (max z-score: {max_z_score:.2f})")
        return float(np.clip(anomaly_score, 0, 1))
    
    def score_batch(self, matches: List[Match]) -> List[float]:
        """Score multiple matches"""
        return [self.score(m) for m in matches]
