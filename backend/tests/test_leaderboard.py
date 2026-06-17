import pytest
from datetime import datetime, timedelta
from app.models.models import Player, MatchValidation, ValidationTier, ReviewStatus
from tests.conftest import create_validated_match


class TestPlayerStatsUpdate:
    """Test player stats update logic"""
    
    def test_create_new_player(self, leaderboard_service, db):
        """Should create new player record"""
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=5, ping=50)
        
        player = leaderboard_service.update_player_stats("P001")
        
        assert player.player_id == "P001"
        assert player.highest_validated_score == 3000
        assert player.total_matches == 1
        assert player.validated_matches == 1
    
    def test_update_existing_player(self, leaderboard_service, db):
        """Should update existing player with higher score"""
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=5, ping=50)
        leaderboard_service.update_player_stats("P001")
        
        create_validated_match(db, "P001", "M002", score=3500, kills=22, deaths=4, ping=45)
        player = leaderboard_service.update_player_stats("P001")
        
        assert player.highest_validated_score == 3500
        assert player.total_matches == 2
        assert player.validated_matches == 2
        assert player.best_match_kills == 22
    
    def test_keep_best_score(self, leaderboard_service, db):
        """Should keep highest score, not latest"""
        create_validated_match(db, "P001", "M001", score=4000, kills=25, deaths=3, ping=40)
        leaderboard_service.update_player_stats("P001")
        
        create_validated_match(db, "P001", "M002", score=2500, kills=15, deaths=6, ping=50)
        player = leaderboard_service.update_player_stats("P001")
        
        assert player.highest_validated_score == 4000
        assert player.best_match_kills == 25  # From first match


class TestTieBreaking:
    """Test all 5 tie-breaking rules"""
    
    def test_tie_break_by_score(self, leaderboard_service, db):
        """Higher score wins"""
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=5, ping=50)
        create_validated_match(db, "P002", "M002", score=3500, kills=20, deaths=5, ping=50)
        
        leaderboard_service.update_player_stats("P001")
        leaderboard_service.update_player_stats("P002")
        
        result = leaderboard_service.get_leaderboard()
        
        assert result["leaderboard"][0]["player_id"] == "P002"
        assert result["leaderboard"][0]["score"] == 3500
    
    def test_tie_break_by_kills(self, leaderboard_service, db):
        """Same score: higher kills wins"""
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=5, ping=50)
        create_validated_match(db, "P002", "M002", score=3000, kills=15, deaths=5, ping=50)
        
        leaderboard_service.update_player_stats("P001")
        leaderboard_service.update_player_stats("P002")
        
        result = leaderboard_service.get_leaderboard()
        
        assert result["leaderboard"][0]["player_id"] == "P001"
        assert result["leaderboard"][0]["kills"] == 20
    
    def test_tie_break_by_deaths(self, leaderboard_service, db):
        """Same score and kills: lower deaths wins"""
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=3, ping=50)
        create_validated_match(db, "P002", "M002", score=3000, kills=20, deaths=5, ping=50)
        
        leaderboard_service.update_player_stats("P001")
        leaderboard_service.update_player_stats("P002")
        
        result = leaderboard_service.get_leaderboard()
        
        assert result["leaderboard"][0]["player_id"] == "P001"
        assert result["leaderboard"][0]["deaths"] == 3
    
    def test_tie_break_by_ping(self, leaderboard_service, db):
        """Same score, kills, deaths: lower ping wins"""
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=5, ping=30)
        create_validated_match(db, "P002", "M002", score=3000, kills=20, deaths=5, ping=50)
        
        leaderboard_service.update_player_stats("P001")
        leaderboard_service.update_player_stats("P002")
        
        result = leaderboard_service.get_leaderboard()
        
        assert result["leaderboard"][0]["player_id"] == "P001"
        assert result["leaderboard"][0]["ping"] == 30
    
    def test_tie_break_by_timestamp(self, leaderboard_service, db):
        """All equal: earlier submission wins"""
        now = datetime.utcnow()
        earlier = now - timedelta(hours=1)
        
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=5, ping=50, submitted_at=earlier)
        create_validated_match(db, "P002", "M002", score=3000, kills=20, deaths=5, ping=50, submitted_at=now)
        
        leaderboard_service.update_player_stats("P001")
        leaderboard_service.update_player_stats("P002")
        
        result = leaderboard_service.get_leaderboard()
        
        assert result["leaderboard"][0]["player_id"] == "P001"


class TestSkillTiers:
    """Test skill tier assignment"""
    
    def test_skill_tier_percentiles(self, leaderboard_service, db):
        """Test all four tier assignments"""
        # Create 10 players with scores 1000-10000
        for i in range(10):
            player_id = f"P{i:03d}"
            match_id = f"M{i:03d}"
            score = (i + 1) * 1000
            create_validated_match(db, player_id, match_id, score=score, kills=10, deaths=5, ping=50)
            leaderboard_service.update_player_stats(player_id)
        
        leaderboard_service.compute_skill_tiers()
        
        players = db.query(Player).order_by(Player.highest_validated_score.asc()).all()
        
        # Bottom 40% = Bronze (0-3)
        assert players[0].skill_tier == "Bronze"
        assert players[3].skill_tier == "Bronze"
        
        # 40-70% = Silver (4-6)
        assert players[4].skill_tier == "Silver"
        assert players[6].skill_tier == "Silver"
        
        # 70-90% = Gold (7-8)
        assert players[7].skill_tier == "Gold"
        assert players[8].skill_tier == "Gold"
        
        # Top 10% = Elite (9)
        assert players[9].skill_tier == "Elite"
    
    def test_skill_tiers_with_single_player(self, leaderboard_service, db):
        """Single player should get a tier"""
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=5, ping=50)
        leaderboard_service.update_player_stats("P001")
        
        leaderboard_service.compute_skill_tiers()
        
        player = db.query(Player).filter(Player.player_id == "P001").first()
        assert player.skill_tier in ["Bronze", "Silver", "Gold", "Elite"]
    
    def test_skill_tiers_boundary_cases(self, leaderboard_service, db):
        """Test exact percentile boundaries"""
        # 5 players: 0.2, 0.4, 0.6, 0.8, 1.0 percentiles
        for i in range(5):
            player_id = f"P{i:03d}"
            match_id = f"M{i:03d}"
            score = (i + 1) * 1000
            create_validated_match(db, player_id, match_id, score=score, kills=10, deaths=5, ping=50)
            leaderboard_service.update_player_stats(player_id)
        
        leaderboard_service.compute_skill_tiers()
        
        players = db.query(Player).order_by(Player.highest_validated_score.asc()).all()
        
        # P000 (20%) = Bronze
        assert players[0].skill_tier == "Bronze"
        # P001 (40%) = Bronze
        assert players[1].skill_tier == "Bronze"
        # P002 (60%) = Silver
        assert players[2].skill_tier == "Silver"
        # P003 (80%) = Gold
        assert players[3].skill_tier == "Gold"
        # P004 (100%) = Elite
        assert players[4].skill_tier == "Elite"


class TestRegionLeaderboard:
    """Test region-specific leaderboards"""
    
    def test_region_leaderboard_filtering(self, leaderboard_service, db):
        """Should only show players from specified region"""
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=5, ping=50, region="India")
        create_validated_match(db, "P002", "M002", score=2500, kills=18, deaths=6, ping=55, region="India")
        create_validated_match(db, "P003", "M003", score=3500, kills=22, deaths=4, ping=40, region="Europe")
        
        leaderboard_service.update_player_stats("P001")
        leaderboard_service.update_player_stats("P002")
        leaderboard_service.update_player_stats("P003")
        
        india_board = leaderboard_service.get_leaderboard(region="India")
        
        assert india_board["total_players"] == 2
        assert india_board["region"] == "India"
        assert all(p["region"] == "India" for p in india_board["leaderboard"])
    
    def test_all_regions_have_separate_boards(self, leaderboard_service, db):
        """Each region should have independent leaderboard"""
        regions = ["India", "SEA", "Europe", "NA", "LATAM", "ME"]
        
        for i, region in enumerate(regions):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50,
                region=region
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        for region in regions:
            board = leaderboard_service.get_leaderboard(region=region)
            assert board["total_players"] == 1
            assert board["region"] == region


class TestLeaderboardPagination:
    """Test pagination logic"""
    
    def test_pagination_limit(self, leaderboard_service, db):
        """Should respect limit parameter"""
        for i in range(20):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=(i + 1) * 100,
                kills=10, deaths=5, ping=50
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        result = leaderboard_service.get_leaderboard(limit=5)
        
        assert len(result["leaderboard"]) == 5
        assert result["total_players"] == 20
    
    def test_pagination_offset(self, leaderboard_service, db):
        """Should respect offset parameter"""
        for i in range(10):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=(i + 1) * 1000,
                kills=10, deaths=5, ping=50
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        result = leaderboard_service.get_leaderboard(limit=5, offset=5)
        
        assert len(result["leaderboard"]) == 5
        assert result["leaderboard"][0]["rank"] == 6


class TestFlagHandling:
    """Test leaderboard response to flag changes"""
    
    def test_handle_flag_cleared(self, leaderboard_service, db):
        """Cleared flag should update leaderboard"""
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=5, ping=50)
        
        # Initially cleared
        leaderboard_service.update_player_stats("P001")
        
        # Simulate flag cleared
        leaderboard_service.handle_flag_cleared("P001")
        
        player = db.query(Player).filter(Player.player_id == "P001").first()
        assert player is not None
    
    def test_handle_flag_confirmed_best_match(self, leaderboard_service, db):
        """Confirming best match as cheat should use next best"""
        # Create two matches for same player
        create_validated_match(db, "P001", "M001", score=4000, kills=25, deaths=3, ping=40)
        create_validated_match(db, "P001", "M002", score=3000, kills=20, deaths=5, ping=50)
        
        leaderboard_service.update_player_stats("P001")
        
        # Confirm first match as cheat
        leaderboard_service.handle_flag_confirmed("P001", "M001")
        
        player = db.query(Player).filter(Player.player_id == "P001").first()
        # Should now show second match as best
        assert player.highest_validated_score == 3000


class TestLeaderboardMetadata:
    """Test leaderboard metadata"""
    
    def test_last_updated_timestamp(self, leaderboard_service, db):
        """Should include last_updated timestamp"""
        create_validated_match(db, "P001", "M001", score=3000, kills=20, deaths=5, ping=50)
        leaderboard_service.update_player_stats("P001")
        
        result = leaderboard_service.get_leaderboard()
        
        assert "last_updated" in result
        assert result["last_updated"] is not None
    
    def test_total_players_count(self, leaderboard_service, db):
        """Should return correct total player count"""
        for i in range(15):
            create_validated_match(
                db, f"P{i:03d}", f"M{i:03d}",
                score=3000, kills=20, deaths=5, ping=50
            )
            leaderboard_service.update_player_stats(f"P{i:03d}")
        
        result = leaderboard_service.get_leaderboard(limit=10)
        
        assert result["total_players"] == 15
        assert len(result["leaderboard"]) == 10


class TestEmptyLeaderboard:
    """Test edge cases with empty data"""
    
    def test_empty_leaderboard(self, leaderboard_service):
        """Empty leaderboard should return empty list"""
        result = leaderboard_service.get_leaderboard()
        
        assert result["leaderboard"] == []
        assert result["total_players"] == 0
    
    def test_no_validated_matches(self, leaderboard_service, db):
        """Players with no validated matches shouldn't appear"""
        player = Player(player_id="P001", validated_matches=0)
        db.add(player)
        db.commit()
        
        result = leaderboard_service.get_leaderboard()
        
        assert len(result["leaderboard"]) == 0
