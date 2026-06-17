"""
Anomaly detection orchestrator implementing three-tier per-player logic.

Tier A (New player, 0-2 cleared matches): Global Isolation Forest
Tier B (Established player, 3+ cleared matches): Personal baseline
Tier C (Insufficient global data): Rule-based only
"""
from typing import Optional
from dataclasses import dataclass
from sqlalchemy.orm import Session

from ..models.models import Match, MatchValidation, ValidationTier
from ..ml.player_baseline_detector import PlayerBaselineAnomalyDetector
from ..ml.global_isolation_forest import GlobalPopulationDetector
from ..logger import get_logger

logger = get_logger(__name__)

# Singleton instance of global detector (reused across requests)
_global_detector = GlobalPopulationDetector()


@dataclass
class AnomalyResult:
    """
    Result from anomaly detection with explainability.
    
    Attributes:
        score: Anomaly score 0-1 (None if no ML signal available)
        tier: Which detection tier was used
        reason: Human-readable explanation of the anomaly
    """
    score: Optional[float]
    tier: str
    reason: str


class AnomalyOrchestrator:
    """
    Orchestrates the three-tier anomaly detection system.
    Routes matches to the appropriate detector based on player history.
    """
    
    @staticmethod
    def get_anomaly_score(db: Session, match: Match) -> AnomalyResult:
        """
        Get anomaly score for a match using appropriate tier.
        
        Tier selection:
        - Tier A (new player, 0-2 cleared): Global Isolation Forest
        - Tier B (established, 3+ cleared): Personal baseline
        - Tier C (insufficient data): No ML signal (None)
        
        Args:
            db: Database session
            match: The match to score
            
        Returns:
            AnomalyResult with score, tier, and reason
        """
        player_id = match.player_id
        
        # Count player's prior cleared matches
        prior_cleared_count = db.query(MatchValidation).filter(
            MatchValidation.player_id == player_id,
            MatchValidation.validation_tier == ValidationTier.CLEARED
        ).count()
        
        logger.debug(f"Player {player_id} has {prior_cleared_count} prior cleared matches")
        
        # Tier B: Established player (3+ cleared matches)
        if prior_cleared_count >= 3:
            return AnomalyOrchestrator._tier_b_personal_baseline(db, match, player_id)
        
        # Tier A: New player (0-2 cleared matches)
        else:
            return AnomalyOrchestrator._tier_a_population(db, match, player_id)
    
    @staticmethod
    def _tier_b_personal_baseline(db: Session, match: Match, player_id: str) -> AnomalyResult:
        """
        Tier B: Compare match against player's own historical baseline.
        """
        logger.info(f"Tier B: Using personal baseline for player {player_id}")
        
        # Build player's personal baseline
        baseline = PlayerBaselineAnomalyDetector.build_player_baseline(db, player_id)
        
        if baseline is None:
            # Shouldn't happen (we checked count >= 3), but handle gracefully
            logger.warning(f"Failed to build baseline for player {player_id} despite having 3+ cleared matches")
            return AnomalyResult(
                score=None,
                tier="established_player_baseline",
                reason="insufficient personal history"
            )
        
        # Score against personal baseline
        score, reason = PlayerBaselineAnomalyDetector.score(match, baseline)
        
        return AnomalyResult(
            score=score,
            tier="established_player_baseline",
            reason=reason if reason else "within normal range for your play style"
        )
    
    @staticmethod
    def _tier_a_population(db: Session, match: Match, player_id: str) -> AnomalyResult:
        """
        Tier A: Compare match against global population using Isolation Forest.
        Falls back to Tier C if insufficient global data.
        """
        logger.info(f"Tier A: Using population detector for new player {player_id}")
        
        # Check global cleared match count
        global_cleared_count = db.query(MatchValidation).filter(
            MatchValidation.validation_tier == ValidationTier.CLEARED
        ).count()
        
        # Tier C: Insufficient global data
        if global_cleared_count < 10:
            logger.info(f"Tier C: Only {global_cleared_count} cleared matches globally, rule-based only")
            return AnomalyResult(
                score=None,
                tier="insufficient_data",
                reason="not enough event data yet for statistical comparison"
            )
        
        # Ensure Isolation Forest is fitted
        global _global_detector
        
        if not _global_detector.is_fitted:
            success = _global_detector.fit(db)
            if not success:
                logger.warning("Failed to fit Isolation Forest despite sufficient data")
                return AnomalyResult(
                    score=None,
                    tier="insufficient_data",
                    reason="population model unavailable"
                )
        else:
            # Check if we should refit (periodic update)
            _global_detector.refit(db)
        
        # Score using Isolation Forest
        score, reason = _global_detector.score(match)
        
        return AnomalyResult(
            score=score,
            tier="new_player_population",
            reason=reason if reason else "within normal range for new players"
        )
    
    @staticmethod
    def reset_global_detector():
        """
        Reset the global detector (e.g., when starting a new season).
        Forces a refit on next use.
        """
        global _global_detector
        _global_detector = GlobalPopulationDetector()
        logger.info("Global Isolation Forest detector reset")
