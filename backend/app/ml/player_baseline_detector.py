"""
Per-player baseline anomaly detector (Tier B).
Compares a player's match against their own historical statistics.
"""
import numpy as np
from typing import Optional, Tuple
from sqlalchemy.orm import Session
from ..models.models import Match, MatchValidation, ValidationTier
from ..logger import get_logger

logger = get_logger(__name__)

# Small epsilon to prevent division by zero
EPSILON = 1e-8


class PlayerBaselineAnomalyDetector:
    """
    Detects anomalies by comparing a match to a player's own historical baseline.
    Requires at least 3 prior cleared matches to build a baseline.
    """
    
    @staticmethod
    def extract_features(match: Match) -> np.ndarray:
        """
        Extract 5 features with log1p transform for kd_ratio and score_per_kill.
        
        Features:
        1. score_per_second
        2. kills_per_second
        3. kd_ratio (log1p transformed to handle 0-death matches)
        4. score_per_kill (log1p transformed)
        5. deaths_per_minute
        """
        duration_seconds = match.match_duration_seconds
        duration_minutes = duration_seconds / 60.0 if duration_seconds > 0 else 1.0
        
        # Raw calculations
        score_per_second = match.score / duration_seconds if duration_seconds > 0 else 0
        kills_per_second = match.kills / duration_seconds if duration_seconds > 0 else 0
        
        # KD ratio with log1p transform (handles 0 deaths gracefully)
        raw_kd = match.kills / match.deaths if match.deaths > 0 else match.kills
        kd_ratio = np.log1p(raw_kd)  # log(1 + x) prevents log(0) issues
        
        # Score per kill with log1p transform
        raw_spk = match.score / match.kills if match.kills > 0 else 0
        score_per_kill = np.log1p(raw_spk)
        
        deaths_per_minute = match.deaths / duration_minutes if duration_minutes > 0 else 0
        
        return np.array([
            score_per_second,
            kills_per_second,
            kd_ratio,
            score_per_kill,
            deaths_per_minute
        ])
    
    @staticmethod
    def build_player_baseline(db: Session, player_id: str) -> Optional[Tuple[np.ndarray, np.ndarray]]:
        """
        Build a player's personal baseline from their own cleared matches.
        
        Returns:
            (feature_means, feature_stds) if >= 3 cleared matches exist, else None
        """
        # Get player's cleared validations
        cleared_validations = db.query(MatchValidation).filter(
            MatchValidation.player_id == player_id,
            MatchValidation.validation_tier == ValidationTier.CLEARED
        ).all()
        
        if len(cleared_validations) < 3:
            logger.debug(f"Player {player_id} has only {len(cleared_validations)} cleared matches, need 3+ for baseline")
            return None
        
        # Get corresponding matches
        match_ids = [v.match_id for v in cleared_validations]
        matches = db.query(Match).filter(Match.match_id.in_(match_ids)).all()
        
        if len(matches) < 3:
            logger.warning(f"Found {len(matches)} matches for player {player_id} despite having validations")
            return None
        
        # Extract features from each historical match
        features = np.array([PlayerBaselineAnomalyDetector.extract_features(m) for m in matches])
        
        # Calculate mean and std
        feature_means = features.mean(axis=0)
        feature_stds = features.std(axis=0)
        
        # Guard against zero variance (e.g., player always has same stats)
        feature_stds = np.maximum(feature_stds, EPSILON)
        
        logger.info(f"Built baseline for player {player_id} from {len(matches)} cleared matches")
        return feature_means, feature_stds
    
    @staticmethod
    def score(match: Match, baseline: Optional[Tuple[np.ndarray, np.ndarray]]) -> Optional[Tuple[float, str]]:
        """
        Score a match against a player's personal baseline.
        
        Args:
            match: The match to score
            baseline: (feature_means, feature_stds) from build_player_baseline
        
        Returns:
            (anomaly_score, reason) if baseline exists, else (None, "")
            
        The anomaly_score is 0-1, where higher = more anomalous.
        The reason explains which feature was most anomalous.
        """
        if baseline is None:
            return None, ""
        
        feature_means, feature_stds = baseline
        
        # Extract features from new match
        features = PlayerBaselineAnomalyDetector.extract_features(match)
        
        # Calculate deviation (in standard deviations) for each feature
        deviations = np.abs((features - feature_means) / (feature_stds + EPSILON))
        
        # Find the maximum deviation (most anomalous feature)
        max_deviation_idx = np.argmax(deviations)
        max_deviation = deviations[max_deviation_idx]
        
        # Feature names for explanation
        feature_names = [
            "score-per-second",
            "kills-per-second",
            "K/D ratio",
            "score-per-kill",
            "deaths-per-minute"
        ]
        
        # Generate reason string
        feature_name = feature_names[max_deviation_idx]
        actual_value = features[max_deviation_idx]
        baseline_value = feature_means[max_deviation_idx]
        
        # For log-transformed features, show as multiplier
        if max_deviation_idx in [2, 3]:  # kd_ratio or score_per_kill
            # Convert back from log space to show ratio
            ratio = np.exp(actual_value) / (np.exp(baseline_value) + EPSILON)
            reason = f"{feature_name} {ratio:.1f}x your own historical average"
        else:
            reason = f"{feature_name} {max_deviation:.1f} standard deviations above your own baseline"
        
        # Convert max deviation to 0-1 anomaly score
        # Similar formula to original: higher deviation = higher score
        # deviation of 3 -> ~0.5, deviation of 6 -> ~0.8
        anomaly_score = 1 - np.exp(-max_deviation / 4)
        anomaly_score = float(np.clip(anomaly_score, 0, 1))
        
        logger.debug(f"Player baseline score for {match.match_id}: {anomaly_score:.3f} (max deviation: {max_deviation:.2f} in {feature_name})")
        
        return anomaly_score, reason
