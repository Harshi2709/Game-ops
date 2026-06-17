import pytest
from fastapi.testclient import TestClient
from io import BytesIO
from app.main import app
from app.models.database import get_db, Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Test database setup
TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function", autouse=True)
def setup_database():
    """Setup and teardown for each test"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    """FastAPI test client"""
    return TestClient(app)


class TestHealthEndpoints:
    """Test basic health endpoints"""
    
    def test_root_endpoint(self, client):
        """Should return API info"""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
    
    def test_health_check(self, client):
        """Should return healthy status"""
        response = client.get("/health")
        
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}


class TestMatchSubmission:
    """Test match submission endpoints"""
    
    def test_submit_single_match(self, client):
        """Should submit match successfully"""
        match_data = {
            "player_id": "P001",
            "match_id": "M001",
            "region": "India",
            "device": "PC",
            "ping": 50,
            "score": 3000,
            "kills": 20,
            "deaths": 5,
            "match_duration_seconds": 400
        }
        
        response = client.post("/api/submit-score", json=match_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["match_id"] == "M001"
        assert "validation_tier" in data
        assert "rules_triggered" in data
    
    def test_submit_duplicate_match_id(self, client):
        """Should reject duplicate match ID"""
        match_data = {
            "player_id": "P001",
            "match_id": "M001",
            "region": "India",
            "device": "PC",
            "ping": 50,
            "score": 3000,
            "kills": 20,
            "deaths": 5,
            "match_duration_seconds": 400
        }
        
        # Submit once
        client.post("/api/submit-score", json=match_data)
        
        # Try to submit again
        response = client.post("/api/submit-score", json=match_data)
        
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"].lower()
    
    def test_submit_suspicious_match(self, client):
        """Should flag suspicious match"""
        match_data = {
            "player_id": "P003",
            "match_id": "M003",
            "region": "SEA",
            "device": "iOS",
            "ping": 90,
            "score": 99000,
            "kills": 250,
            "deaths": 0,
            "match_duration_seconds": 60
        }
        
        response = client.post("/api/submit-score", json=match_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["validation_tier"] in ["auto_reject", "flagged"]
    
    def test_submit_batch_csv(self, client):
        """Should accept CSV batch upload"""
        csv_content = b"""player_id,match_id,region,device,ping,score,kills,deaths,match_duration_seconds
P001,M001,India,PC,50,3000,20,5,400
P002,M002,Europe,Android,60,2800,18,6,420
"""
        
        files = {"file": ("test.csv", BytesIO(csv_content), "text/csv")}
        response = client.post("/api/submit-batch", files=files)
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_processed"] == 2
        assert len(data["results"]) == 2


class TestLeaderboard:
    """Test leaderboard endpoints"""
    
    def test_get_global_leaderboard(self, client):
        """Should return global leaderboard"""
        # Submit some matches first
        for i in range(3):
            client.post("/api/submit-score", json={
                "player_id": f"P{i:03d}",
                "match_id": f"M{i:03d}",
                "region": "India",
                "device": "PC",
                "ping": 50,
                "score": 3000 + i * 100,
                "kills": 20,
                "deaths": 5,
                "match_duration_seconds": 400
            })
        
        response = client.get("/api/leaderboard/global")
        
        assert response.status_code == 200
        data = response.json()
        assert "leaderboard" in data
        assert "last_updated" in data
        assert "total_players" in data
    
    def test_get_region_leaderboard(self, client):
        """Should return region-specific leaderboard"""
        # Submit matches in different regions
        client.post("/api/submit-score", json={
            "player_id": "P001",
            "match_id": "M001",
            "region": "India",
            "device": "PC",
            "ping": 50,
            "score": 3000,
            "kills": 20,
            "deaths": 5,
            "match_duration_seconds": 400
        })
        
        client.post("/api/submit-score", json={
            "player_id": "P002",
            "match_id": "M002",
            "region": "Europe",
            "device": "PC",
            "ping": 50,
            "score": 3500,
            "kills": 22,
            "deaths": 4,
            "match_duration_seconds": 400
        })
        
        response = client.get("/api/leaderboard/region/India")
        
        assert response.status_code == 200
        data = response.json()
        assert data["region"] == "India"
        assert len(data["leaderboard"]) == 1
    
    def test_leaderboard_pagination(self, client):
        """Should paginate leaderboard"""
        # Submit 15 matches
        for i in range(15):
            client.post("/api/submit-score", json={
                "player_id": f"P{i:03d}",
                "match_id": f"M{i:03d}",
                "region": "India",
                "device": "PC",
                "ping": 50,
                "score": 3000 + i * 100,
                "kills": 20,
                "deaths": 5,
                "match_duration_seconds": 400
            })
        
        response = client.get("/api/leaderboard/global?limit=10&offset=0")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["leaderboard"]) == 10
        assert data["total_players"] == 15


class TestFlaggedPlayers:
    """Test flagged players endpoints"""
    
    def test_get_flagged_players(self, client):
        """Should return flagged players list"""
        # Submit a suspicious match
        client.post("/api/submit-score", json={
            "player_id": "P001",
            "match_id": "M001",
            "region": "India",
            "device": "PC",
            "ping": 50,
            "score": 10000,
            "kills": 80,
            "deaths": 1,
            "match_duration_seconds": 150
        })
        
        response = client.get("/api/flagged-players")
        
        assert response.status_code == 200
        data = response.json()
        assert "flagged_players" in data
        assert "ml_phase_active" in data
    
    def test_review_flagged_match(self, client):
        """Should allow reviewing flagged match"""
        # Submit suspicious match
        client.post("/api/submit-score", json={
            "player_id": "P001",
            "match_id": "M001",
            "region": "India",
            "device": "PC",
            "ping": 50,
            "score": 10000,
            "kills": 80,
            "deaths": 1,
            "match_duration_seconds": 150
        })
        
        # Review it
        response = client.post(
            "/api/flagged-players/M001/review",
            json={"decision": "cleared", "reviewer": "admin"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["decision"] == "cleared"
    
    def test_review_nonexistent_match(self, client):
        """Should return 404 for nonexistent match"""
        response = client.post(
            "/api/flagged-players/NONEXISTENT/review",
            json={"decision": "cleared", "reviewer": "admin"}
        )
        
        assert response.status_code == 404


class TestMatchmaking:
    """Test matchmaking endpoints"""
    
    def test_get_matchmaking_groups(self, client):
        """Should return matchmaking groups"""
        # Submit some matches
        for i in range(5):
            client.post("/api/submit-score", json={
                "player_id": f"P{i:03d}",
                "match_id": f"M{i:03d}",
                "region": "India",
                "device": "PC",
                "ping": 50 + i,
                "score": 3000,
                "kills": 20,
                "deaths": 5,
                "match_duration_seconds": 400
            })
        
        response = client.get("/api/matchmaking/groups")
        
        assert response.status_code == 200
        data = response.json()
        assert "total_groups" in data
        assert "groups" in data


class TestPlayerProfile:
    """Test player profile endpoints"""
    
    def test_get_player_profile(self, client):
        """Should return player profile"""
        # Submit match
        client.post("/api/submit-score", json={
            "player_id": "P001",
            "match_id": "M001",
            "region": "India",
            "device": "PC",
            "ping": 50,
            "score": 3000,
            "kills": 20,
            "deaths": 5,
            "match_duration_seconds": 400
        })
        
        response = client.get("/api/players/P001")
        
        assert response.status_code == 200
        data = response.json()
        assert data["player_id"] == "P001"
        assert "highest_validated_score" in data
        assert "match_history" in data
    
    def test_get_nonexistent_player(self, client):
        """Should return 404 for nonexistent player"""
        response = client.get("/api/players/NONEXISTENT")
        
        assert response.status_code == 404


class TestEventStats:
    """Test event stats endpoints"""
    
    def test_get_event_stats(self, client):
        """Should return event statistics"""
        # Submit some matches
        for i in range(3):
            client.post("/api/submit-score", json={
                "player_id": f"P{i:03d}",
                "match_id": f"M{i:03d}",
                "region": "India",
                "device": "PC",
                "ping": 50,
                "score": 3000,
                "kills": 20,
                "deaths": 5,
                "match_duration_seconds": 400
            })
        
        response = client.get("/api/stats/event")
        
        assert response.status_code == 200
        data = response.json()
        assert "total_matches" in data
        assert "total_players" in data
        assert "validation_breakdown" in data
        assert "ml_phase_active" in data
        assert data["total_matches"] >= 3


class TestValidationIntegrity:
    """Test data validation in APIs"""
    
    def test_missing_required_field(self, client):
        """Should reject match with missing field"""
        incomplete_data = {
            "player_id": "P001",
            # match_id is missing
            "region": "India",
            "device": "PC",
            "ping": 50,
            "score": 3000
        }
        
        response = client.post("/api/submit-score", json=incomplete_data)
        
        assert response.status_code == 422  # Validation error
    
    def test_invalid_data_types(self, client):
        """Should reject invalid data types"""
        invalid_data = {
            "player_id": "P001",
            "match_id": "M001",
            "region": "India",
            "device": "PC",
            "ping": "fifty",  # Should be int
            "score": 3000,
            "kills": 20,
            "deaths": 5,
            "match_duration_seconds": 400
        }
        
        response = client.post("/api/submit-score", json=invalid_data)
        
        assert response.status_code == 422
