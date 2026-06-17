import pytest
import numpy as np
from app.models.models import ValidationTier
from tests.conftest import create_test_match, create_validated_match


class TestAnomalyDetectorFitting:
    """Test ML model fitting"""
    
    def test_fit_with_sufficient_data(self, anomaly_detector, db):
        """Should fit successfully with 10+ cleared matches"""
        # Create 15 cleared matches
        for i in range(15):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000 + i * 100,
                kills=20, deaths=5, ping=50
            )
        
        success = anomaly_detector.fit(db)
        
        assert success
        assert anomaly_detector.is_fitted
        assert anomaly_detector.feature_means is not None
        assert anomaly_detector.feature_stds is not None
    
    def test_fit_with_insufficient_data(self, anomaly_detector, db):
        """Should fail to fit with <10 matches"""
        # Create only 5 cleared matches
        for i in range(5):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50
            )
        
        success = anomaly_detector.fit(db)
        
        assert not success
        assert not anomaly_detector.is_fitted
    
    def test_fit_boundary_case(self, anomaly_detector, db):
        """Should fit with exactly 10 matches"""
        for i in range(10):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50
            )
        
        success = anomaly_detector.fit(db)
        
        assert success
        assert anomaly_detector.is_fitted


class TestFeatureExtraction:
    """Test feature extraction logic"""
    
    def test_extract_five_features(self, anomaly_detector):
        """Should extract exactly 5 features"""
        match = create_test_match(
            score=3000,
            kills=20,
            deaths=5,
            duration=400
        )
        
        features = anomaly_detector.extract_features(match)
        
        assert len(features) == 5
        assert all(isinstance(f, (int, float)) for f in features)
    
    def test_score_per_second_calculation(self, anomaly_detector):
        """Should calculate score_per_second correctly"""
        match = create_test_match(score=4000, duration=400)
        
        features = anomaly_detector.extract_features(match)
        score_per_second = features[0]
        
        assert score_per_second == 10.0  # 4000 / 400
    
    def test_kills_per_second_calculation(self, anomaly_detector):
        """Should calculate kills_per_second correctly"""
        match = create_test_match(kills=20, duration=400)
        
        features = anomaly_detector.extract_features(match)
        kills_per_second = features[1]
        
        assert kills_per_second == 0.05  # 20 / 400
    
    def test_kd_ratio_calculation(self, anomaly_detector):
        """Should calculate KD ratio correctly"""
        match = create_test_match(kills=20, deaths=5)
        
        features = anomaly_detector.extract_features(match)
        kd_ratio = features[2]
        
        assert kd_ratio == 4.0  # 20 / 5
    
    def test_kd_ratio_zero_deaths(self, anomaly_detector):
        """Should handle zero deaths in KD ratio"""
        match = create_test_match(kills=20, deaths=0)
        
        features = anomaly_detector.extract_features(match)
        kd_ratio = features[2]
        
        assert kd_ratio == 20.0  # equals kills when deaths=0
    
    def test_score_per_kill_calculation(self, anomaly_detector):
        """Should calculate score_per_kill correctly"""
        match = create_test_match(score=4000, kills=20)
        
        features = anomaly_detector.extract_features(match)
        score_per_kill = features[3]
        
        assert score_per_kill == 200.0  # 4000 / 20
    
    def test_score_per_kill_zero_kills(self, anomaly_detector):
        """Should handle zero kills"""
        match = create_test_match(score=1000, kills=0)
        
        features = anomaly_detector.extract_features(match)
        score_per_kill = features[3]
        
        assert score_per_kill == 0.0
    
    def test_deaths_per_minute_calculation(self, anomaly_detector):
        """Should calculate deaths_per_minute correctly"""
        match = create_test_match(deaths=10, duration=300)
        
        features = anomaly_detector.extract_features(match)
        deaths_per_minute = features[4]
        
        assert deaths_per_minute == 2.0  # 10 / (300/60)


class TestAnomalyScoring:
    """Test anomaly score calculation"""
    
    def test_score_normal_match(self, anomaly_detector, db):
        """Normal match should have low anomaly score"""
        # Fit model on normal matches
        for i in range(15):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000 + i * 100,
                kills=20, deaths=5, ping=50,
                duration=400
            )
        
        anomaly_detector.fit(db)
        
        # Test on similar normal match
        test_match = create_test_match(
            score=3200,
            kills=20,
            deaths=5,
            duration=400
        )
        
        score = anomaly_detector.score(test_match)
        
        assert score is not None
        assert 0 <= score <= 1
        assert score < 0.5  # Should be low
    
    def test_score_suspicious_match(self, anomaly_detector, db):
        """Suspicious match should have high anomaly score"""
        # Fit model on normal matches
        for i in range(15):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000,
                kills=20, deaths=5, ping=50,
                duration=400
            )
        
        anomaly_detector.fit(db)
        
        # Test on very different match
        suspicious_match = create_test_match(
            score=15000,  # Much higher
            kills=80,     # Much higher
            deaths=1,     # Much lower
            duration=400
        )
        
        score = anomaly_detector.score(suspicious_match)
        
        assert score is not None
        assert score > 0.3  # Should be higher
    
    def test_score_without_fitting(self, anomaly_detector):
        """Should return None if not fitted"""
        match = create_test_match()
        
        score = anomaly_detector.score(match)
        
        assert score is None
    
    def test_score_range_bounded(self, anomaly_detector, db):
        """Anomaly score should always be 0-1"""
        # Fit model
        for i in range(15):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50
            )
        
        anomaly_detector.fit(db)
        
        # Test various extreme cases
        extreme_matches = [
            create_test_match(score=99999, kills=200, deaths=0, duration=100),
            create_test_match(score=100, kills=1, deaths=20, duration=900),
            create_test_match(score=50000, kills=150, deaths=1, duration=200),
        ]
        
        for match in extreme_matches:
            score = anomaly_detector.score(match)
            assert 0 <= score <= 1


class TestBatchScoring:
    """Test batch scoring functionality"""
    
    def test_score_multiple_matches(self, anomaly_detector, db):
        """Should score multiple matches at once"""
        # Fit model
        for i in range(15):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50
            )
        
        anomaly_detector.fit(db)
        
        # Create batch of matches
        matches = [
            create_test_match(match_id=f"T{i}", score=3000 + i * 200, kills=20, deaths=5)
            for i in range(5)
        ]
        
        scores = anomaly_detector.score_batch(matches)
        
        assert len(scores) == 5
        assert all(isinstance(s, (int, float, type(None))) for s in scores)


class TestZScoreLogic:
    """Test Z-score calculation logic"""
    
    def test_zscore_calculation(self, anomaly_detector, db):
        """Z-score should detect outliers"""
        # Create matches with consistent patterns
        for i in range(20):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000,  # Consistent score
                kills=20,    # Consistent kills
                deaths=5,    # Consistent deaths
                ping=50
            )
        
        anomaly_detector.fit(db)
        
        # Test outlier
        outlier = create_test_match(
            score=8000,  # 2.67x higher
            kills=50,    # 2.5x higher
            deaths=1,    # 5x lower
            duration=400
        )
        
        score = anomaly_detector.score(outlier)
        
        # Outlier should have higher anomaly score
        assert score > 0.4


class TestModelStatePersistence:
    """Test model state management"""
    
    def test_is_fitted_flag(self, anomaly_detector, db):
        """is_fitted should track model state"""
        assert not anomaly_detector.is_fitted
        
        for i in range(15):
            create_validated_match(db, f"P{i:03d}", f"M{i:03d}", score=3000, kills=20, deaths=5, ping=50)
        
        anomaly_detector.fit(db)
        
        assert anomaly_detector.is_fitted
    
    def test_feature_statistics_stored(self, anomaly_detector, db):
        """Should store feature means and stds"""
        for i in range(15):
            create_validated_match(db, f"P{i:03d}", f"M{i:03d}", score=3000, kills=20, deaths=5, ping=50)
        
        anomaly_detector.fit(db)
        
        assert anomaly_detector.feature_means is not None
        assert anomaly_detector.feature_stds is not None
        assert len(anomaly_detector.feature_means) == 5
        assert len(anomaly_detector.feature_stds) == 5


class TestEdgeCases:
    """Test edge cases in ML model"""
    
    def test_zero_standard_deviation(self, anomaly_detector, db):
        """Should handle features with zero variance"""
        # Create identical matches
        for i in range(15):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50
            )
        
        anomaly_detector.fit(db)
        
        # Test identical match
        identical = create_test_match(
            score=3000, kills=20, deaths=5
        )
        
        score = anomaly_detector.score(identical)
        
        # Should handle gracefully (likely low score)
        assert score is not None
        assert 0 <= score <= 1
    
    def test_varied_legitimate_data(self, anomaly_detector, db):
        """Should handle varied but legitimate patterns"""
        # Create varied matches
        scores = range(2000, 5000, 200)
        kills_range = range(10, 30)
        
        for i, (score, kills) in enumerate(zip(scores, kills_range)):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=score, kills=kills, deaths=5, ping=50
            )
        
        success = anomaly_detector.fit(db)
        
        assert success
        
        # Normal variation should still score low
        normal_varied = create_test_match(
            score=3500, kills=22, deaths=6
        )
        
        score = anomaly_detector.score(normal_varied)
        assert score < 0.6


class TestIntegrationWithValidation:
    """Test ML integration with validation service"""
    
    def test_high_score_flags_in_ml_phase(self, validator_ml_phase, anomaly_detector, db):
        """High anomaly score should contribute to flagging"""
        # Fit anomaly detector
        for i in range(15):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50
            )
        
        anomaly_detector.fit(db)
        
        # Create suspicious match
        suspicious = create_test_match(
            score=10000,
            kills=60,
            deaths=2,
            duration=400
        )
        
        anomaly_score = anomaly_detector.score(suspicious)
        tier, rules = validator_ml_phase.validate_match(suspicious, anomaly_score)
        
        # High anomaly score might contribute to flagging
        if anomaly_score and anomaly_score > 0.7:
            assert tier == ValidationTier.FLAGGED or tier == ValidationTier.AUTO_REJECT
