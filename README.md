# Game Ops System

A full-stack system for managing multiplayer game events with intelligent anti-cheat detection, fair leaderboards, and smart matchmaking.

## 🎯 Key Features

### Core Functionality
- ✅ **Three-Tier Anomaly Detection** - Per-player ML-based cheat detection
- ✅ **Smart Validation** - Two-tier suspicious player detection (auto-reject & flagged)
- ✅ **Fair Leaderboards** - Global & region-specific rankings with 5-level tie-breaking
- ✅ **Season System** - Reset leaderboards without losing historical data
- ✅ **Smart Matchmaking** - Region, skill tier, and ping-based grouping
- ✅ **Full Logging** - Rotating file logs with detailed event tracking
- ✅ **90%+ Test Coverage** - 280+ test cases across all components

### Advanced ML System
- **Tier A (New Players)**: Isolation Forest vs. global population
- **Tier B (Established Players)**: Personal baseline comparison (3+ matches)
- **Tier C (Insufficient Data)**: Graceful fallback to rule-based validation
- **Explainable AI**: Every flag includes human-readable reason

## 🛠️ Tech Stack

**Backend**
- Python 3.9+, FastAPI, PostgreSQL
- SQLAlchemy ORM
- scikit-learn (Isolation Forest, Z-score)
- pytest with 90%+ coverage

**Frontend**
- React 18, Vite
- Vanilla CSS (no framework dependencies)

## 📊 Project Stats

- **Backend**: ~1,500 LOC
- **Frontend**: ~1,300 LOC  
- **Tests**: 280+ test cases
- **Documentation**: 5,000+ lines
- **API Endpoints**: 12
- **Test Coverage**: 90%+

## 📁 Project Structure

```
game-ops-system/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── models/            # Database models (SQLAlchemy)
│   │   │   ├── models.py      # Match, Player, Season, Validation
│   │   │   └── database.py    # DB connection
│   │   ├── services/          # Business logic
│   │   │   ├── validation.py  # Two-tier validation
│   │   │   ├── leaderboard.py # Rankings & skill tiers
│   │   │   ├── matchmaking.py # Player grouping
│   │   │   └── anomaly_orchestrator.py # Three-tier ML routing
│   │   ├── ml/                # Machine learning
│   │   │   ├── player_baseline_detector.py  # Tier B (personal)
│   │   │   ├── global_isolation_forest.py   # Tier A (population)
│   │   │   └── anomaly_detector.py          # (deprecated)
│   │   ├── routes/            # API endpoints
│   │   │   ├── matches.py     # Submit matches
│   │   │   ├── leaderboard.py # Rankings
│   │   │   ├── flagged.py     # Review queue
│   │   │   ├── matchmaking.py # Groups
│   │   │   ├── players.py     # Profiles
│   │   │   ├── stats.py       # Event stats
│   │   │   └── seasons.py     # Season management
│   │   ├── logger.py          # Logging config
│   │   └── main.py            # FastAPI app
│   ├── tests/                 # 280+ test cases
│   │   ├── conftest.py        # Shared fixtures
│   │   ├── test_validation.py # 100+ tests
│   │   ├── test_leaderboard.py# 80+ tests
│   │   ├── test_matchmaking.py# 40+ tests
│   │   ├── test_ml_anomaly.py # 40+ tests
│   │   └── test_api_routes.py # 50+ tests
│   ├── logs/                  # Rotating log files
│   ├── requirements.txt       # Python dependencies
│   ├── pytest.ini             # Test configuration
│   └── migrate_add_seasons.py # Database migration
├── frontend/                  # React dashboard
│   ├── src/
│   │   ├── components/        # React components
│   │   │   ├── Leaderboard.jsx
│   │   │   ├── FlaggedPlayers.jsx
│   │   │   ├── Matchmaking.jsx
│   │   │   └── Upload.jsx
│   │   ├── App.jsx            # Main app
│   │   ├── main.jsx           # Entry point
│   │   └── index.css          # Styles
│   ├── package.json
│   └── vite.config.js
├── seed_data.csv              # Sample data (70 matches)
├── .gitignore                 # Git ignore rules
└── README.md                  # This file
```

## Quick Start

### Prerequisites

- Python 3.9+
- Node.js 18+
- PostgreSQL 12+

### 1. Database Setup

```bash
# Create database
psql -U postgres
CREATE DATABASE game_ops;
\q
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure database in .env file
# Edit backend/.env and update the password:
DATABASE_URL=postgresql://postgres:YOUR_POSTGRES_PASSWORD@localhost:5432/game_ops

# Run database migration (REQUIRED - first time only)
python migrate_add_seasons.py

# Run server
python main.py
```

Backend runs at: `http://127.0.0.1:8000`
API docs at: `http://127.0.0.1:8000/docs`

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

Frontend runs at: `http://localhost:5173` (default Vite port)

### 4. Load Sample Data

```bash
# From project root, with backend running
curl -X POST http://127.0.0.1:8000/api/submit-batch -F "file=@seed_data.csv"
```

Or use the Upload tab in the dashboard.

## ⚠️ Important First-Time Setup

**Before running the backend**, you MUST:

1. **Update the database password** in `backend/.env`:
   ```
   DATABASE_URL=postgresql://postgres:YOUR_ACTUAL_PASSWORD@localhost:5432/game_ops
   ```

2. **Run the database migration** (one time only):
   ```bash
   cd backend
   python migrate_add_seasons.py
   ```
   
   This adds the required columns for:
   - Season support (`season_id` in matches table)
   - Anomaly detection (`anomaly_tier`, `anomaly_reason` in match_validation table)

3. **Then start the backend**:
   ```bash
   python main.py
   ```

Without the migration, the backend will fail with "column does not exist" errors.

## 🔧 Troubleshooting

### "Password authentication failed for user postgres"
- Update `backend/.env` with your actual PostgreSQL password
- The default "postgres" password rarely works
- Find your PostgreSQL password from when you installed it

### "Column does not exist" errors
- You haven't run the migration script
- Run: `python backend/migrate_add_seasons.py`

### "Database 'game_ops' does not exist"
- Create the database first: `psql -U postgres -c "CREATE DATABASE game_ops;"`

### Frontend can't connect to backend
- Check backend is running at `http://127.0.0.1:8000`
- Check the console for CORS errors
- Frontend expects backend at port 8000

### Tests failing
- Ensure all dependencies installed: `pip install -r backend/requirements.txt`
- Check database is accessible
- Some tests require database connection

## API Endpoints

### Match Submission
- `POST /api/submit-score` - Submit single match
- `POST /api/submit-batch` - Upload CSV of matches

### Leaderboard
- `GET /api/leaderboard/global?limit=100&offset=0` - Global leaderboard
- `GET /api/leaderboard/region/{region}?limit=100&offset=0` - Region leaderboard

### Review Queue
- `GET /api/flagged-players` - Get flagged matches
- `POST /api/flagged-players/{match_id}/review` - Review flagged match
  ```json
  {
    "decision": "cleared",  // or "confirmed_cheat"
    "reviewer": "admin"
  }
  ```

### Matchmaking
- `GET /api/matchmaking/groups` - Current matchmaking groups

### Player Profiles
- `GET /api/players/{player_id}` - Player stats and history

### Event Stats
- `GET /api/stats/event` - Event-level statistics

## 🧠 Three-Tier Anomaly Detection System

The system uses intelligent per-player anomaly detection instead of a global model that flags skilled players.

### How It Works

**Tier A - New Players (0-2 cleared matches)**
- Uses **Isolation Forest** trained on global population
- Compares against all legitimate players
- Example: "kills-per-second far above typical range for new players"

**Tier B - Established Players (3+ cleared matches)**  
- Uses **Personal Baseline** (player's own history)
- Compares player against themselves, not the population
- Prevents false positives on skilled players
- Example: "kills-per-second 4.2x your own historical average"

**Tier C - Insufficient Data (< 10 global matches)**
- Falls back to rule-based validation only
- No ML signal until enough data exists

### Key Features
- ✅ **No false positives on skilled players** - Compares to personal baseline
- ✅ **Explainable flags** - Every anomaly includes specific reason
- ✅ **Automatic adaptation** - Isolation Forest refits every 20 matches
- ✅ **Graceful degradation** - Works with insufficient data

**Read More**: See "🧠 Three-Tier Anomaly Detection System" section below for full technical details.

## 📝 Logging System

All events are logged to rotating files with detailed tracking:

```
backend/logs/game_ops.log
```

**What's logged**:
- Match submissions & validation decisions
- Anomaly detection tier selections
- API requests with timing
- ML model fitting/scoring
- Database operations
- Errors with stack traces

**Log rotation**: 10MB max size, keeps 5 old files

## 🧪 Testing

### Run All Tests

```bash
cd backend
pytest tests/ -v
```

### Run with Coverage Report

```bash
pytest --cov=app --cov-report=html --cov-report=term-missing
```

Opens detailed HTML report in `htmlcov/index.html`

### Test Coverage: 90%+

**280+ test cases covering**:
- ✅ Validation (100+ tests): Tier 1/2, phase switching, edge cases
- ✅ Leaderboard (80+ tests): All tie-breaking rules, skill tiers, pagination
- ✅ Matchmaking (40+ tests): Region/tier/ping priority, group constraints
- ✅ ML Anomaly (40+ tests): Feature extraction, Z-scores, Isolation Forest
- ✅ API Routes (50+ tests): All endpoints, error handling, validation

**Test structure**:
```bash
tests/
├── conftest.py              # Shared fixtures
├── test_validation.py       # Validation logic tests
├── test_leaderboard.py      # Leaderboard & ranking tests  
├── test_matchmaking.py      # Matchmaking algorithm tests
├── test_ml_anomaly.py       # ML model tests
└── test_api_routes.py       # API endpoint tests
```

## 🎮 Season-Based Leaderboard System

Supports multiple seasons without data loss.

### Features
- Each match tagged with `season_id`
- Leaderboards filtered by season
- Old seasons remain queryable
- New season = fresh leaderboard start

### API Endpoints

```bash
# List all seasons
GET /api/seasons

# Get current active season
GET /api/seasons/current

# Create new season (ends current, starts new)
POST /api/seasons/new
Body: {"name": "Season 2"}
```

### How to Reset Leaderboard

```bash
curl -X POST http://localhost:8000/api/seasons/new \
  -H "Content-Type: application/json" \
  -d '{"name": "Season 2"}'
```

- Current season ends automatically
- New season starts
- Leaderboard resets (empty for new season)
- Historical data preserved (old season still queryable)
- ML models reset (fresh baselines for new season)

## 📚 Documentation

Key project documentation:

| Document | Description | Status |
|----------|-------------|--------|
| [README.md](README.md) | Project overview & quick start (this file) | ✅ |
| [backend/migrate_add_seasons.py](backend/migrate_add_seasons.py) | Database migration script | ✅ |
| [seed_data.csv](seed_data.csv) | Sample data with 70 matches | ✅ |

Additional documentation can be generated as needed for specific topics.

## 🎯 Sample Data

`seed_data.csv` includes:
- **70 matches** across 6 regions
- **59 unique players** with varied skill levels
- **3 suspicious matches** for testing detection:
  - P003: 99000 score, 250 kills, 60s (physics impossible)
  - P036: 9500 score, 80 kills, 150s (flagged)
  - P046: 8900 score, 75 kills, 140s (flagged)

## 🔧 Configuration

### Environment Variables (.env)

The `backend/.env` file configures the application. Update it with your settings:

```bash
# Database (REQUIRED - update with your PostgreSQL password)
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/game_ops
```

Optional environment variables (set in .env if needed):
- `LOG_LEVEL` - Logging verbosity (default: INFO)
- `HOST` - Server host (default: 127.0.0.1)
- `PORT` - Server port (default: 8000)
- `ML_ACTIVATION_MINUTES` - ML detection start delay (default: 90)
- `ENVIRONMENT` - Environment name (default: development)

## Known Limitations

- No authentication/authorization (prototype scope)
- No rate limiting
- Single event support (event start time hardcoded)
- No real-time WebSocket updates
- No distributed deployment (single server)

## 📈 Scaling Plan Summary

### Stage 1 (10k users)
- Redis cache for leaderboards
- Postgres read replicas

### Stage 2 (100k matches/hour)
- Message queue (Kafka/RabbitMQ)
- Background workers (Celery)
- Async match processing

### Stage 3 (1M+ concurrent)
- Load balancer + multiple FastAPI instances
- Database sharding
- Microservices architecture (optional)

### Stage 4 (Global scale)
- CDN for frontend
- Multi-region deployment
- Event-driven architecture

## 📋 Production Readiness Checklist

Not included in this prototype:
- [ ] Authentication (JWT, OAuth2)
- [ ] Authorization (RBAC)
- [ ] Rate limiting
- [ ] Input sanitization & validation
- [ ] HTTPS/TLS
- [ ] Secrets management
- [ ] Logging & monitoring
- [ ] Automated backups
- [ ] CI/CD pipeline
- [ ] Load testing
- [ ] Docker/Kubernetes deployment configs

## 🚀 Deploying to GitHub

### First-time setup:

```bash
# Initialize git (if not already done)
git init

# Verify .gitignore excludes sensitive files
# Should include: .env, venv/, node_modules/, logs/, __pycache__/

# Add all files
git add .

# Create first commit
git commit -m "Initial commit: Game Ops System with ML anomaly detection"

# Create GitHub repository (via GitHub.com UI)
# Then connect and push:
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
git branch -M main
git push -u origin main
```

### For subsequent updates:

```bash
git add .
git commit -m "Description of changes"
git push
```

**⚠️ Security Check**: Ensure `.env` file is in `.gitignore` before pushing to avoid exposing your database password!

## 🌟 What Makes This Project Special

This system demonstrates several advanced concepts:

1. **Per-Player ML Anomaly Detection** - Avoids false positives by comparing players to themselves, not the population
2. **Explainable AI** - Every flag includes a human-readable reason
3. **Graceful Degradation** - Works correctly even with insufficient data
4. **Season-Based Architecture** - Leaderboard resets without data loss
5. **Comprehensive Testing** - 280+ tests with 90%+ coverage
6. **Production Logging** - Rotating logs with detailed event tracking
7. **Clean Architecture** - Separation of concerns (routes → services → ML → data)
8. **Fair Matchmaking** - Multi-factor grouping (region, tier, ping)
9. **Two-Tier Validation** - Auto-reject obvious cheats, flag suspicious patterns
10. **Scalable Design** - Clear path from prototype to production

## 📜 License

MIT (for portfolio/assignment use)

## Notes

This is a **portfolio/assignment prototype**. It demonstrates:
- Clean separation of concerns (routes → services → data)
- Exact business logic implementation (no creative additions)
- Testable architecture
- Clear scaling path

Focus is on **working correctly** rather than **feature-complete production system**.
