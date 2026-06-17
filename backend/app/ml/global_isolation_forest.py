"""
Global population anomaly detector using Isolation Forest (Tier A).
Used only for new players with < 3 cleared matches.
"""
import numpy as np
from typing import Optional, Tuple
from sklearn.ensemble import IsolationForest
from sqlalchemy.orm import Session
from ..models.models import Match, MatchValidation, ValidationTier
from ..ml.player_baseline_detector import PlayerBaselineAnomalyDetector
from ..logger import get_logger

logger = get_logger(__name__)

# Minimum cleared matches needed to fit Isolation Forest
MIN_POPULATION_SIZE = 10


class GlobalPopulationDetector:
    """
    Isolation Forest-based anomaly detector trained on the global population.
    Used ONLY for new players (Tier A) who don't have personal baselines yet.
    """
    
    def __init__(self):
        self.model = IsolationForest(
            contamination=0.1,  # Expect ~10% anomalies
            random_state=42,
            n_estimators=100
        )
        self.is_fitted = False
        self.last_fit_count = 0
        self.refit_interval = 20  # Refit every 20 new cleared matches
        
        # Store population statistics for explanation
        self.population_means = None
        self.population_stds = None
    
    def should_refit(self, db: Session) -> bool:
        """Check if model should be refit based on new data"""
        current_count = db.query(MatchValidation).filter(
            MatchValidation.validation_tier == ValidationTier.CLEARED
        ).count()
        
        return (current_count - self.last_fit_count) >= self.refit_interval
    
    def fit(self, db: Session) -> bool:
        """
        Fit Isolation Forest on all currently cleared matches.
        
        Returns:
            True if successful, False if insufficient data (< 10 matches)
        """
        # Get all cleared validations
        cleared_validations = db.query(MatchValidation).filter(
            MatchValidation.validation_tier == ValidationTier.CLEARED
        ).all()
        
        if len(cleared_validations) < MIN_POPULATION_SIZE:
            logger.warning(f"Insufficient global data for Isolation Forest: {len(cleared_validations)} matches (need {MIN_POPULATION_SIZE}+)")
            return False
        
        # Get corresponding matches
        match_ids = [v.match_id for v in cleared_validations]
        matches = db.query(Match).filter(Match.match_id.in_(match_ids)).all()
        
        if len(matches) < MIN_POPULATION_SIZE:
            logger.warning(f"Found {len(matches)} matches despite having validations")
            return False
        
        # Extract features using same method as player baseline
        features = np.array([PlayerBaselineAnomalyDetector.extract_features(m) for m in matches])
        
        # Fit Isolation Forest
        try:
            self.model.fit(features)
            self.is_fitted = True
            self.last_fit_count = len(cleared_validations)
            
            # Store population statistics for explanation
            self.population_means = features.mean(axis=0)
            self.population_stds = features.std(axis=0)
            
            logger.info(f"Isolation Forest fitted on {len(matches)} cleared matches")
            return True
            
        except Exception as e:
            logger.error(f"Failed to fit Isolation Forest: {e}", exc_info=True)
            return False
    
    def refit(self, db: Session) -> bool:
        """
        Refit the model if enough new data has accumulated.
        Called periodically to keep model up-to-date with growing population.
        """
        if self.should_refit(db):
            logger.info("Refitting Isolation Forest due to new data")
            return self.fit(db)
        return False
    
    def score(self, match: Match) -> Optional[Tuple[float, str]]:
        """
        Score a match using Isolation Forest.
        
        Returns:
            (anomaly_score, reason) if model is fitted, else (None, "")
            
        The anomaly_score is 0-1, where higher = more anomalous.
        The reason approximates which feature drove the anomaly.
        """
        if not self.is_fitted:
            logger.debug("Isolation Forest not fitted yet")
            return None, ""
        
        # Extract features
        features = PlayerBaselineAnomalyDetector.extract_features(match).reshape(1, -1)
        
        try:
            # Get anomaly score from Isolation Forest
            # decision_function returns negative for anomalies, positive for inliers
            # Range is roughly -0.5 to 0.5, with -0.5 being most anomalous
            decision_score = self.model.decision_function(features)[0]
            
            # Convert to 0-1 scale (sigmoid-like transformation)
            # More negative = more anomalous = higher score
            anomaly_score = 1 / (1 + np.exp(2 * decision_score))  # Sigmoid
            anomaly_score = float(np.clip(anomaly_score, 0, 1))
            
            # Generate explanation by finding most deviant feature vs population
            # This is an approximation/heuristic, not IForest's literal reasoning
            feature_names = [
                "score-per-second",
                "kills-per-second",
                "K/D ratio",
                "score-per-kill",
                "deaths-per-minute"
            ]
            
            # Calculate z-scores against population
            if self.population_means is not None and self.population_stds is not None:
                z_scores = np.abs((features[0] - self.population_means) / (self.population_stds + 1e-8))
                max_z_idx = np.argmax(z_scores)
                max_z_score = z_scores[max_z_idx]
                
                feature_name = feature_names[max_z_idx]
                
                # Determine if above or below typical range
                if features[0][max_z_idx] > self.population_means[max_z_idx]:
                    direction = "far above"
                else:
                    direction = "far below"
                
                reason = f"{feature_name} {direction} typical range for new players this event"
            else:
                reason = "statistically unusual compared to population baseline"
            
            logger.debug(f"Isolation Forest score for {match.match_id}: {anomaly_score:.3f}")
            
            return anomaly_score, reason
            
        except Exception as e:
            logger.error(f"Failed to score match with Isolation Forest: {e}", exc_info=True)
            return None, ""
