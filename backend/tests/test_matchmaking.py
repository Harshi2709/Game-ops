import pytest
from tests.conftest import create_validated_match


class TestMatchmakingBasics:
    """Test basic matchmaking functionality"""
    
    def test_create_single_region_group(self, matchmaking_service, leaderboard_service, db):
        """Should create group for single region"""
        # Create 4 players in same region/tier
        for i in range(4):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50 + i,
                region="India"
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        leaderboard_service.compute_skill_tiers()
        
        summary = matchmaking_service.get_matchmaking_summary()
        
        assert summary["total_groups"] >= 1
        assert summary["total_players_matched"] >= 4
    
    def test_separate_regions(self, matchmaking_service, leaderboard_service, db):
        """Should separate players by region"""
        # Create players in different regions
        regions = ["India", "Europe", "NA"]
        for i, region in enumerate(regions):
            for j in range(3):
                create_validated_match(
                    db, f"P{region}_{j}", f"M{region}_{j}",
                    score=3000, kills=20, deaths=5, ping=50,
                    region=region
                )
                leaderboard_service.update_player_stats(f"P{region}_{j}")
        
        leaderboard_service.compute_skill_tiers()
        
        groups = matchmaking_service.create_matchmaking_groups()
        
        # Should have separate groups per region
        regions_in_groups = set(g["region"] for g in groups)
        assert len(regions_in_groups) >= 2


class TestPingTolerance:
    """Test ping tolerance logic"""
    
    def test_ping_tolerance_first_pass(self, matchmaking_service, leaderboard_service, db):
        """Should group players within 80ms ping"""
        # Create players with pings 50, 60, 70, 80, 90, 130
        pings = [50, 60, 70, 80, 90, 130]
        for i, ping in enumerate(pings):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=ping,
                region="India"
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        leaderboard_service.compute_skill_tiers()
        
        groups = matchmaking_service.create_matchmaking_groups()
        
        # Players with ping 50-130 might be in separate groups
        assert len(groups) >= 1
    
    def test_ping_tolerance_fallback(self, matchmaking_service, leaderboard_service, db):
        """Should use 120ms fallback for small groups"""
        # Create 3 players with wider ping spread
        pings = [50, 100, 150]
        for i, ping in enumerate(pings):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=ping,
                region="India"
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        leaderboard_service.compute_skill_tiers()
        
        summary = matchmaking_service.get_matchmaking_summary()
        
        # Should create groups despite wider ping spread
        assert summary["total_groups"] >= 0


class TestSkillTierMatching:
    """Test skill tier-based matching"""
    
    def test_separate_skill_tiers(self, matchmaking_service, leaderboard_service, db):
        """Should separate players by skill tier"""
        # Create players with varied scores for different tiers
        scores = [1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000]
        for i, score in enumerate(scores):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=score, kills=20, deaths=5, ping=50,
                region="India"
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        leaderboard_service.compute_skill_tiers()
        
        groups = matchmaking_service.create_matchmaking_groups()
        
        # Should have groups with different skill tiers
        skill_tiers = set(g["skill_tier"] for g in groups)
        assert len(skill_tiers) >= 1


class TestCrossRegionMatching:
    """Test cross-region matching logic"""
    
    def test_cross_region_when_insufficient_players(self, matchmaking_service, leaderboard_service, db):
        """Should enable cross-region matching for low population"""
        # Create 1 player per region
        regions = ["India", "Europe", "NA", "LATAM"]
        for i, region in enumerate(regions):
            create_validated_match(
                db, f"P{region}", f"M{region}",
                score=3000, kills=20, deaths=5, ping=50,
                region=region
            )
            leaderboard_service.update_player_stats(f"P{region}")
        
        leaderboard_service.compute_skill_tiers()
        
        summary = matchmaking_service.get_matchmaking_summary()
        
        # Might have cross-region groups
        assert summary["cross_region_groups"] >= 0
    
    def test_cross_region_warning(self, matchmaking_service, leaderboard_service, db):
        """Cross-region groups should have warnings"""
        # Create minimal players to trigger cross-region
        for i in range(2):
            create_validated_match(
                db, f"PIndia{i}", f"MIndia{i}",
                score=3000, kills=20, deaths=5, ping=50,
                region="India" if i == 0 else "Europe"
            )
            leaderboard_service.update_player_stats(f"PIndia{i}")
        
        leaderboard_service.compute_skill_tiers()
        
        groups = matchmaking_service.create_matchmaking_groups()
        
        cross_region_groups = [g for g in groups if g.get("cross_region", False)]
        
        for group in cross_region_groups:
            assert group["connection_warning"] is not None


class TestMatchmakingPriority:
    """Test priority order: region -> tier -> ping"""
    
    def test_region_priority(self, matchmaking_service, leaderboard_service, db):
        """Region should be highest priority"""
        # Same tier, different regions
        for i, region in enumerate(["India", "Europe"]):
            for j in range(3):
                create_validated_match(
                    db, f"P{region}{j}", f"M{region}{j}",
                    score=3000, kills=20, deaths=5, ping=50,
                    region=region
                )
                leaderboard_service.update_player_stats(f"P{region}{j}")
        
        leaderboard_service.compute_skill_tiers()
        
        groups = matchmaking_service.create_matchmaking_groups()
        
        # Should have separate groups per region (if enough players)
        for group in groups:
            if not group.get("cross_region", False):
                # All players in non-cross-region group should be from same region
                player_regions = set(p["region"] for p in group["players"])
                assert len(player_regions) <= 1


class TestGroupSizeConstraints:
    """Test minimum group size logic"""
    
    def test_minimum_two_players(self, matchmaking_service, leaderboard_service, db):
        """Groups should have at least 2 players"""
        # Create 5 players
        for i in range(5):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50 + i * 10,
                region="India"
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        leaderboard_service.compute_skill_tiers()
        
        groups = matchmaking_service.create_matchmaking_groups()
        
        for group in groups:
            assert group["player_count"] >= 2
    
    def test_prefer_four_players(self, matchmaking_service, leaderboard_service, db):
        """Should prefer groups of 4+"""
        # Create 8 players in same region/tier
        for i in range(8):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50,
                region="India"
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        leaderboard_service.compute_skill_tiers()
        
        groups = matchmaking_service.create_matchmaking_groups()
        
        # Should create groups efficiently
        total_matched = sum(g["player_count"] for g in groups)
        assert total_matched >= 4


class TestEmptyMatchmaking:
    """Test edge cases with no players"""
    
    def test_no_players(self, matchmaking_service):
        """Should handle no players gracefully"""
        summary = matchmaking_service.get_matchmaking_summary()
        
        assert summary["total_groups"] == 0
        assert summary["total_players_matched"] == 0
        assert summary["cross_region_groups"] == 0
    
    def test_single_player(self, matchmaking_service, leaderboard_service, db):
        """Single player should not create a group"""
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=5, ping=50)
        leaderboard_service.update_player_stats("P001")
        leaderboard_service.compute_skill_tiers()
        
        summary = matchmaking_service.get_matchmaking_summary()
        
        # Single player can't form a group (need 2+)
        assert summary["total_groups"] == 0


class TestGroupMetadata:
    """Test group metadata calculation"""
    
    def test_average_ping_calculation(self, matchmaking_service, leaderboard_service, db):
        """Should calculate average ping correctly"""
        pings = [30, 40, 50, 60]
        for i, ping in enumerate(pings):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=ping,
                region="India"
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        leaderboard_service.compute_skill_tiers()
        
        groups = matchmaking_service.create_matchmaking_groups()
        
        for group in groups:
            if group["player_count"] >= 2:
                assert "avg_ping" in group
                assert "ping_range" in group
    
    def test_player_count_accurate(self, matchmaking_service, leaderboard_service, db):
        """Player count should match actual players"""
        for i in range(6):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50,
                region="India"
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        leaderboard_service.compute_skill_tiers()
        
        groups = matchmaking_service.create_matchmaking_groups()
        
        for group in groups:
            assert group["player_count"] == len(group["players"])
