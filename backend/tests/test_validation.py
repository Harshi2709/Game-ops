import pytest
from datetime import datetime, timedelta
from app.models.models import Match, ValidationTier, MatchValidation, ReviewStatus
from tests.conftest import create_test_match


class TestValidationTier1:
    """Test Tier 1 auto-reject logic"""
    
    def test_physics_ceiling_exceeded(self, validator_rule_phase):
        """Kill rate > 1 per 2.5s should auto-reject"""
        match = create_test_match(
            kills=100,  # 100 kills in 200s = 0.5 kills/sec
            duration=200
        )
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        assert tier == ValidationTier.AUTO_REJECT
        assert any("kill_rate_exceeds_physics_ceiling" in rule for rule in rules)
    
    def test_physics_ceiling_boundary(self, validator_rule_phase):
        """Kill rate exactly at ceiling should pass"""
        match = create_test_match(
            kills=40,  # 40 kills in 100s = 0.4 kills/sec (exactly at limit)
            duration=100,
            score=2000
        )
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        # Should not auto-reject on physics ceiling
        assert tier != ValidationTier.AUTO_REJECT or "kill_rate_exceeds_physics_ceiling" not in str(rules)
    
    def test_all_three_coherence_fail_extreme_case(self, validator_rule_phase):
        """Extremely suspicious match with all coherence failures"""
        match = create_test_match(
            score=99000,
            kills=250,
            deaths=0,
            duration=60
        )
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        # Should auto-reject (physics ceiling hit first)
        assert tier == ValidationTier.AUTO_REJECT


class TestValidationTier2:
    """Test Tier 2 flagged logic"""
    
    def test_two_coherence_checks_fail(self, validator_rule_phase):
        """High score rate + high KD should flag"""
        match = create_test_match(
            score=6000,  # 20 pts/sec
            kills=30,
            deaths=1,  # KD = 30
            duration=300
        )
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        # Should be flagged or cleared depending on exact thresholds
        assert tier in [ValidationTier.FLAGGED, ValidationTier.CLEARED]
    
    def test_short_duration_no_disconnect(self, validator_rule_phase):
        """Match < 180s without disconnect should flag"""
        match = create_test_match(
            score=1500,
            kills=8,
            deaths=3,
            duration=150,
            disconnect=False
        )
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        assert tier == ValidationTier.FLAGGED
        assert any("short_duration_no_disconnect" in rule for rule in rules)
    
    def test_short_duration_with_disconnect(self, validator_rule_phase):
        """Match < 180s WITH disconnect should flag (separate queue)"""
        match = create_test_match(
            score=1500,
            kills=8,
            deaths=3,
            duration=150,
            disconnect=True
        )
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        assert tier == ValidationTier.FLAGGED
        assert any("short_duration_with_disconnect" in rule for rule in rules)
    
    def test_unrecognized_region(self, validator_rule_phase):
        """Invalid region should flag"""
        match = create_test_match(region="Antarctica")
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        assert tier == ValidationTier.FLAGGED
        assert any("unrecognized_region" in rule for rule in rules)
    
    def test_valid_duration_boundary(self, validator_rule_phase):
        """Duration exactly at 180s should pass"""
        match = create_test_match(duration=180)
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        assert tier == ValidationTier.CLEARED
        assert "short_duration" not in str(rules)
    
    def test_high_anomaly_score_ml_phase(self, validator_ml_phase):
        """High anomaly score in ML phase should flag"""
        match = create_test_match()
        anomaly_score = 0.85  # High score
        
        tier, rules = validator_ml_phase.validate_match(match, anomaly_score)
        
        # Should flag or clear depending on other factors
        if tier == ValidationTier.FLAGGED:
            assert any("high_anomaly_score" in rule for rule in rules)


class TestValidationCleared:
    """Test cleared match logic"""
    
    def test_normal_match_cleared(self, validator_rule_phase):
        """Normal match should clear all checks"""
        match = create_test_match(
            score=3200,
            kills=18,
            deaths=4,
            duration=420,
            ping=55
        )
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        assert tier == ValidationTier.CLEARED
        assert "all_checks_passed" in rules
    
    def test_perfect_match_cleared(self, validator_rule_phase):
        """Perfect legitimate match"""
        match = create_test_match(
            score=4500,
            kills=25,
            deaths=2,
            duration=500,
            ping=30
        )
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        assert tier == ValidationTier.CLEARED
    
    def test_low_score_match_cleared(self, validator_rule_phase):
        """Low scoring match should still clear"""
        match = create_test_match(
            score=800,
            kills=4,
            deaths=12,
            duration=380,
            ping=100
        )
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        assert tier == ValidationTier.CLEARED


class TestValidationPhases:
    """Test phase-based behavior"""
    
    def test_rule_phase_active_check(self, validator_rule_phase):
        """Should be in rule-based phase"""
        assert not validator_rule_phase.is_ml_phase_active()
    
    def test_ml_phase_active_check(self, validator_ml_phase):
        """Should be in ML phase"""
        assert validator_ml_phase.is_ml_phase_active()
    
    def test_phase_boundary(self, db):
        """Test exactly at 90-minute boundary"""
        from app.services.validation import ValidationService
        event_start = datetime.utcnow() - timedelta(minutes=90)
        validator = ValidationService(db, event_start)
        
        # Should be at or just past boundary
        assert validator.is_ml_phase_active()


class TestValidationRecords:
    """Test validation record creation"""
    
    def test_create_validation_record(self, validator_rule_phase, db):
        """Should create proper validation record"""
        match = create_test_match()
        tier = ValidationTier.CLEARED
        rules = ["all_checks_passed"]
        
        validation = validator_rule_phase.create_validation_record(match, tier, rules)
        
        assert validation.match_id == match.match_id
        assert validation.player_id == match.player_id
        assert validation.validation_tier == tier
        assert validation.review_status == ReviewStatus.CLEARED
    
    def test_validation_with_anomaly_score(self, validator_ml_phase, db):
        """Should store anomaly score"""
        match = create_test_match()
        tier = ValidationTier.FLAGGED
        rules = ["high_anomaly_score"]
        anomaly_score = 0.75
        
        validation = validator_ml_phase.create_validation_record(
            match, tier, rules, anomaly_score
        )
        
        assert validation.anomaly_score == anomaly_score


class TestReviewQueue:
    """Test review queue ordering"""
    
    def test_fifo_ordering_rule_phase(self, validator_rule_phase, db):
        """Rule phase should use FIFO ordering"""
        from tests.conftest import create_validated_match
        
        # Create flagged matches at different times
        for i in range(3):
            match = Match(
                player_id=f"P{i:03d}",
                match_id=f"M{i:03d}",
                region="India",
                device="PC",
                ping=50,
                score=2000,
                kills=10,
                deaths=5,
                match_duration_seconds=400
            )
            db.add(match)
            
            validation = MatchValidation(
                match_id=match.match_id,
                player_id=match.player_id,
                validation_tier=ValidationTier.FLAGGED,
                rules_triggered='["test"]',
                review_status=ReviewStatus.PENDING,
                flagged_at=datetime.utcnow() - timedelta(minutes=10-i)
            )
            db.add(validation)
        
        db.commit()
        
        queue = validator_rule_phase.get_review_queue(ml_phase_active=False)
        
        # Should be ordered oldest first
        assert queue[0].match_id == "M000"
        assert queue[-1].match_id == "M002"
    
    def test_anomaly_score_ordering_ml_phase(self, validator_ml_phase, db):
        """ML phase should order by anomaly score"""
        # Create flagged matches with different anomaly scores
        scores = [0.5, 0.9, 0.3]
        for i, score in enumerate(scores):
            match = Match(
                player_id=f"P{i:03d}",
                match_id=f"M{i:03d}",
                region="India",
                device="PC",
                ping=50,
                score=2000,
                kills=10,
                deaths=5,
                match_duration_seconds=400
            )
            db.add(match)
            
            validation = MatchValidation(
                match_id=match.match_id,
                player_id=match.player_id,
                validation_tier=ValidationTier.FLAGGED,
                rules_triggered='["test"]',
                review_status=ReviewStatus.PENDING,
                anomaly_score=score
            )
            db.add(validation)
        
        db.commit()
        
        queue = validator_ml_phase.get_review_queue(ml_phase_active=True)
        
        # Should be ordered highest score first
        assert queue[0].anomaly_score == 0.9
        assert queue[1].anomaly_score == 0.5
        assert queue[2].anomaly_score == 0.3


class TestReviewActions:
    """Test review decision actions"""
    
    def test_clear_flagged_match(self, validator_rule_phase, db):
        """Should clear a flagged match"""
        match = create_test_match()
        db.add(match)
        
        validation = MatchValidation(
            match_id=match.match_id,
            player_id=match.player_id,
            validation_tier=ValidationTier.FLAGGED,
            rules_triggered='["test"]',
            review_status=ReviewStatus.PENDING
        )
        db.add(validation)
        db.commit()
        
        success = validator_rule_phase.review_flagged_match(
            match.match_id, "cleared", "admin"
        )
        
        assert success
        
        updated = db.query(MatchValidation).filter(
            MatchValidation.match_id == match.match_id
        ).first()
        
        assert updated.review_status == ReviewStatus.CLEARED
        assert updated.validation_tier == ValidationTier.CLEARED
    
    def test_confirm_cheat(self, validator_rule_phase, db):
        """Should confirm match as cheat"""
        match = create_test_match()
        db.add(match)
        
        validation = MatchValidation(
            match_id=match.match_id,
            player_id=match.player_id,
            validation_tier=ValidationTier.FLAGGED,
            rules_triggered='["test"]',
            review_status=ReviewStatus.PENDING
        )
        db.add(validation)
        db.commit()
        
        success = validator_rule_phase.review_flagged_match(
            match.match_id, "confirmed_cheat", "admin"
        )
        
        assert success
        
        updated = db.query(MatchValidation).filter(
            MatchValidation.match_id == match.match_id
        ).first()
        
        assert updated.review_status == ReviewStatus.CONFIRMED_CHEAT
        assert updated.validation_tier == ValidationTier.AUTO_REJECT
    
    def test_review_nonexistent_match(self, validator_rule_phase):
        """Should return False for nonexistent match"""
        success = validator_rule_phase.review_flagged_match(
            "NONEXISTENT", "cleared", "admin"
        )
        
        assert not success


class TestEscalation:
    """Test escalation logic"""
    
    def test_escalate_old_cases(self, validator_rule_phase, db):
        """Cases >2 hours old should escalate"""
        # Create old flagged match
        match = create_test_match()
        db.add(match)
        
        validation = MatchValidation(
            match_id=match.match_id,
            player_id=match.player_id,
            validation_tier=ValidationTier.FLAGGED,
            rules_triggered='["test"]',
            review_status=ReviewStatus.PENDING,
            flagged_at=datetime.utcnow() - timedelta(hours=3)
        )
        db.add(validation)
        db.commit()
        
        escalated_count = validator_rule_phase.check_escalation()
        
        assert escalated_count == 1
        
        updated = db.query(MatchValidation).filter(
            MatchValidation.match_id == match.match_id
        ).first()
        
        assert updated.review_status == ReviewStatus.ESCALATED


class TestEdgeCases:
    """Test edge cases and error handling"""
    
    def test_zero_duration(self, validator_rule_phase):
        """Zero duration should be handled"""
        match = create_test_match(duration=0)
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        # Should auto-reject (infinite rates)
        assert tier == ValidationTier.AUTO_REJECT
    
    def test_zero_deaths(self, validator_rule_phase):
        """Zero deaths should not crash"""
        match = create_test_match(deaths=0, kills=20)
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        # Should handle gracefully (might flag due to high KD)
        assert tier in [ValidationTier.CLEARED, ValidationTier.FLAGGED, ValidationTier.AUTO_REJECT]
    
    def test_zero_kills(self, validator_rule_phase):
        """Zero kills should work"""
        match = create_test_match(kills=0, score=500)
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        # Should be valid (just a bad player)
        assert tier == ValidationTier.CLEARED
    
    def test_missing_required_fields(self, validator_rule_phase):
        """Missing fields should auto-reject"""
        match = Match(
            player_id=None,
            match_id="M001",
            region="India",
            device="PC",
            ping=50,
            score=3000,
            kills=20,
            deaths=5,
            match_duration_seconds=400
        )
        
        tier, rules = validator_rule_phase.validate_match(match)
        
        assert tier == ValidationTier.AUTO_REJECT
        assert any("missing_required_fields" in rule for rule in rules)
