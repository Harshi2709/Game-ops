from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import json
from sqlalchemy.orm import Session
from ..models.models import Match, MatchValidation, ValidationTier, ReviewStatus
from ..logger import get_logger

logger = get_logger(__name__)


# Constants
VALID_DURATION_MIN = 180
VALID_DURATION_MAX = 900
MAX_KILL_RATE = 1 / 2.5  # 1 kill per 2.5 seconds
COLD_START_SCORE_RATE = 15  # points per second
ML_ACTIVATION_MINUTES = 90
PING_TOLERANCE_FIRST = 80
PING_TOLERANCE_FALLBACK = 120


class ValidationService:
    def __init__(self, db: Session, event_start_time: datetime):
        self.db = db
        self.event_start_time = event_start_time
    
    def is_ml_phase_active(self) -> bool:
        """Check if 90 minutes have passed since event start"""
        elapsed = datetime.utcnow() - self.event_start_time
        is_active = elapsed >= timedelta(minutes=ML_ACTIVATION_MINUTES)
        logger.debug(f"ML phase active check: {is_active} (elapsed: {elapsed.total_seconds()/60:.1f} min)")
        return is_active
    
    def validate_match(self, match: Match, anomaly_score: float = None) -> Tuple[ValidationTier, List[str]]:
        """
        Validate a match submission according to the two-tier detection system.
        Returns (validation_tier, rules_triggered)
        """
        logger.info(f"Validating match {match.match_id} for player {match.player_id}")
        rules_triggered = []
        
        # Check required fields
        if not all([match.player_id, match.match_id, match.score is not None, 
                   match.kills is not None, match.deaths is not None, 
                   match.match_duration_seconds, match.ping is not None]):
            rules_triggered.append("missing_required_fields")
            return ValidationTier.AUTO_REJECT, rules_triggered
        
        # Calculate rates
        duration_seconds = match.match_duration_seconds
        kill_rate = match.kills / duration_seconds if duration_seconds > 0 else float('inf')
        score_rate = match.score / duration_seconds if duration_seconds > 0 else float('inf')
        kd_ratio = match.kills / match.deaths if match.deaths > 0 else match.kills
        
        # TIER 1 AUTO-REJECT CHECKS
        
        # 1. Hard kill-rate ceiling (checked FIRST, independent gate)
        if kill_rate > MAX_KILL_RATE:
            rules_triggered.append(f"kill_rate_exceeds_physics_ceiling: {kill_rate:.2f} > {MAX_KILL_RATE:.2f}")
            logger.warning(f"Match {match.match_id} AUTO-REJECTED: Physics ceiling exceeded")
            return ValidationTier.AUTO_REJECT, rules_triggered
        
        # Coherence checks for Tier 1/2
        coherence_failures = []
        
        # Kill rate check (for coherence, not hard ceiling)
        if kill_rate > 0.3:  # abnormal but not physically impossible
            coherence_failures.append(f"abnormal_kill_rate: {kill_rate:.2f}")
        
        # Score rate check (use cold-start ceiling before ML phase)
        if not self.is_ml_phase_active():
            if score_rate > COLD_START_SCORE_RATE:
                coherence_failures.append(f"score_rate_exceeds_cold_start: {score_rate:.2f} > {COLD_START_SCORE_RATE}")
        else:
            # In ML phase, use statistical detection (handled by anomaly score)
            if score_rate > 20:  # still flag extreme outliers
                coherence_failures.append(f"extreme_score_rate: {score_rate:.2f}")
        
        # KD ratio check
        if kd_ratio > 10:
            coherence_failures.append(f"abnormal_kd_ratio: {kd_ratio:.2f}")
        
        # 2. All three coherence checks fail simultaneously
        if len(coherence_failures) >= 3:
            rules_triggered.extend(coherence_failures)
            rules_triggered.append("all_three_coherence_checks_failed")
            logger.warning(f"Match {match.match_id} AUTO-REJECTED: All coherence checks failed")
            return ValidationTier.AUTO_REJECT, rules_triggered
        
        # TIER 2 FLAGGED CHECKS
        
        # Two or more coherence checks fail
        if len(coherence_failures) >= 2:
            rules_triggered.extend(coherence_failures)
            rules_triggered.append("two_or_more_coherence_checks_failed")
            logger.warning(f"Match {match.match_id} FLAGGED: Two or more coherence checks failed")
            return ValidationTier.FLAGGED, rules_triggered
        
        # Duration checks
        if duration_seconds < VALID_DURATION_MIN:
            if match.disconnect_flag:
                rules_triggered.append(f"short_duration_with_disconnect: {duration_seconds}s < {VALID_DURATION_MIN}s")
            else:
                rules_triggered.append(f"short_duration_no_disconnect: {duration_seconds}s < {VALID_DURATION_MIN}s")
            return ValidationTier.FLAGGED, rules_triggered
        
        # Region validation
        valid_regions = ["India", "SEA", "Europe", "NA", "LATAM", "ME"]
        if match.region not in valid_regions:
            rules_triggered.append(f"unrecognized_region: {match.region}")
            return ValidationTier.FLAGGED, rules_triggered
        
        # If ML phase is active and anomaly score is provided, include it in rules
        if self.is_ml_phase_active() and anomaly_score is not None:
            if anomaly_score > 0.7:  # High anomaly score flags for review
                rules_triggered.append(f"high_anomaly_score: {anomaly_score:.3f}")
                return ValidationTier.FLAGGED, rules_triggered
        
        # Passed all checks
        if not rules_triggered:
            rules_triggered.append("all_checks_passed")
        
        logger.info(f"Match {match.match_id} CLEARED: All validation checks passed")
        return ValidationTier.CLEARED, rules_triggered
    
    def create_validation_record(self, match: Match, tier: ValidationTier, 
                                rules: List[str], anomaly_score: float = None,
                                anomaly_tier: str = None, anomaly_reason: str = None) -> MatchValidation:
        """Create a validation record in the database"""
        validation = MatchValidation(
            match_id=match.match_id,
            player_id=match.player_id,
            validation_tier=tier,
            rules_triggered=json.dumps(rules),
            anomaly_score=anomaly_score,
            anomaly_tier=anomaly_tier,
            anomaly_reason=anomaly_reason,
            review_status=ReviewStatus.PENDING if tier == ValidationTier.FLAGGED else ReviewStatus.CLEARED
        )
        self.db.add(validation)
        self.db.commit()
        self.db.refresh(validation)
        return validation
    
    def get_review_queue(self, ml_phase_active: bool) -> List[MatchValidation]:
        """
        Get flagged matches ordered by:
        - Before ML: FIFO (oldest first)
        - After ML: highest anomaly score first
        """
        query = self.db.query(MatchValidation).filter(
            MatchValidation.validation_tier == ValidationTier.FLAGGED,
            MatchValidation.review_status == ReviewStatus.PENDING
        )
        
        if ml_phase_active:
            # Order by anomaly score descending (nulls last)
            query = query.order_by(MatchValidation.anomaly_score.desc().nullslast())
        else:
            # FIFO ordering
            query = query.order_by(MatchValidation.flagged_at.asc())
        
        return query.all()
    
    def check_escalation(self):
        """Check for cases that need escalation (>2 hours pending)"""
        cutoff = datetime.utcnow() - timedelta(hours=2)
        escalate_cases = self.db.query(MatchValidation).filter(
            MatchValidation.validation_tier == ValidationTier.FLAGGED,
            MatchValidation.review_status == ReviewStatus.PENDING,
            MatchValidation.flagged_at < cutoff
        ).all()
        
        for case in escalate_cases:
            case.review_status = ReviewStatus.ESCALATED
        
        if escalate_cases:
            self.db.commit()
        
        return len(escalate_cases)
    
    def review_flagged_match(self, match_id: str, decision: str, reviewer: str = "system") -> bool:
        """
        Review a flagged match.
        decision: 'cleared' or 'confirmed_cheat'
        """
        logger.info(f"Reviewing match {match_id} - Decision: {decision}, Reviewer: {reviewer}")
        validation = self.db.query(MatchValidation).filter(
            MatchValidation.match_id == match_id
        ).first()
        
        if not validation:
            return False
        
        if decision == "cleared":
            validation.review_status = ReviewStatus.CLEARED
            validation.validation_tier = ValidationTier.CLEARED
        elif decision == "confirmed_cheat":
            validation.review_status = ReviewStatus.CONFIRMED_CHEAT
            validation.validation_tier = ValidationTier.AUTO_REJECT
        else:
            return False
        
        validation.reviewed_at = datetime.utcnow()
        validation.reviewed_by = reviewer
        self.db.commit()
        
        return True
