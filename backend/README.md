# Game Ops System - Backend

FastAPI backend for multiplayer event management with leaderboard, anti-cheat validation, and matchmaking.

## Features

- **Match Submission & Validation**: Two-tier suspicious player detection (auto-reject & flagged)
- **Leaderboard**: Global and region-specific rankings with proper tie-breaking
- **Anti-Cheat ML**: Multivariate Z-score anomaly detection (activates after 90 minutes)
- **Matchmaking**: Smart grouping by region, skill tier, and ping tolerance
- **Review Queue**: Phase-based ordering (FIFO → anomaly score priority)

## Requirements

- Python 3.9+
- PostgreSQL 12+

## Setup

1. **Install Dependencies**

```bash
cd backend
pip install -r requirements.txt
```

2. **Configure Database**

Set the `DATABASE_URL` environment variable:

```bash
# Windows
set DATABASE_URL=postgresql://username:password@localhost:5432/game_ops

# Linux/Mac
export DATABASE_URL=postgresql://username:password@localhost:5432/game_ops
```

Default: `postgresql://postgres:postgres@localhost:5432/game_ops`

3. **Create Database**

```bash
# Using psql
psql -U postgres
CREATE DATABASE game_ops;
\q
```

4. **Run Server**

```bash
python main.py
```

Server starts at `http://localhost:8000`

API documentation available at `http://localhost:8000/docs`

## Database Schema

### Tables

- **matches**: Raw match submissions
- **match_validation**: Validation results with tier, rules triggered, anomaly score
- **players**: Aggregate player stats (best score, tier, ranks)
- **leaderboard_snapshot**: Optional snapshot storage

All validation decisions store **why** they were made (rules triggered) for traceability.

## API Endpoints

### Match Submission
- `POST /api/submit-score` - Submit single match
- `POST /api/submit-batch` - Upload CSV of matches

### Leaderboard
- `GET /api/leaderboard/global` - Global leaderboard (paginated)
- `GET /api/leaderboard/region/{region}` - Region-specific leaderboard

### Review Queue
- `GET /api/flagged-players` - Get flagged matches (phase-based ordering)
- `POST /api/flagged-players/{match_id}/review` - Clear or confirm cheater

### Matchmaking
- `GET /api/matchmaking/groups` - Current matchmaking groups

### Player Profiles
- `GET /api/players/{player_id}` - Full player profile with history

### Event Stats
- `GET /api/stats/event` - Event-level statistics

## Validation Logic

### Tier 1: Auto-Reject
1. Kill rate exceeds physics ceiling (>1 kill per 2.5s)
2. All three coherence checks fail simultaneously

### Tier 2: Flagged for Review
1. Two or more coherence checks fail
2. Match duration < 180s (with/without disconnect)
3. Unrecognized region
4. High anomaly score (ML phase only)

### Phase-Based Detection
- **First 90 minutes**: Rule-based only (hard thresholds)
- **After 90 minutes**: ML anomaly scoring activates (prioritizes review queue)

## Testing

Run unit tests with coverage:

```bash
cd backend
pytest tests/ -v
```

### Coverage Report

Run tests with coverage report:

```bash
pytest --cov=app --cov-report=html --cov-report=term-missing
```

This generates:
- Terminal coverage summary
- HTML report in `htmlcov/` directory

**Coverage Target**: 90%+

### Test Structure

```
tests/
├── conftest.py              # Shared fixtures
├── test_validation.py       # Validation logic (90+ tests)
├── test_leaderboard.py      # Leaderboard & ranking (60+ tests)
├── test_matchmaking.py      # Matchmaking logic (40+ tests)
├── test_ml_anomaly.py       # ML anomaly detection (40+ tests)
└── test_api_routes.py       # API endpoints (50+ tests)
```

**Total**: 280+ test cases

### What's Tested

✅ **Validation Logic**
- Tier 1/2 auto-reject rules
- All coherence checks
- Phase switching (rule-based → ML)
- Review queue ordering
- Edge cases (zero duration, missing fields)

✅ **Leaderboard**
- All 5 tie-breaking rules
- Skill tier percentiles
- Region filtering
- Pagination
- Flag handling (cleared/confirmed)

✅ **Matchmaking**
- Region/tier/ping priority
- Ping tolerance (80ms → 120ms)
- Cross-region matching
- Group size constraints
- Metadata calculation

✅ **ML Anomaly Detection**
- Model fitting (sufficient/insufficient data)
- Feature extraction (all 5 features)
- Z-score calculation
- Anomaly score bounds (0-1)
- Batch scoring

✅ **API Routes**
- Match submission (single + batch)
- Leaderboard (global + region)
- Flagged players review
- Player profiles
- Event stats
- Error handling (404, 422, 400)

### Run Specific Tests

```bash
# Run only validation tests
pytest tests/test_validation.py -v

# Run only ML tests
pytest tests/test_ml_anomaly.py -v

# Run with coverage
pytest --cov=app --cov-report=term-missing

# Skip slow tests
pytest -m "not slow"
```

### Coverage Verification

After running tests with coverage, open the HTML report:

```bash
# Windows
start htmlcov\index.html

# Linux/Mac
open htmlcov/index.html
```

The report shows:
- Line-by-line coverage
- Untested branches
- Coverage percentage per file

## Sample Data

Load seed data:

```bash
# From project root
curl -X POST http://localhost:8000/api/submit-batch \
  -F "file=@seed_data.csv"
```

The seed data includes:
- Normal matches across all regions
- Suspicious matches (P003, P036, P046) that trigger detection
- Varied player skill levels

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://postgres:postgres@localhost:5432/game_ops` | PostgreSQL connection string |

## Project Structure

```
backend/
├── app/
│   ├── models/
│   │   ├── database.py      # DB connection
│   │   └── models.py        # SQLAlchemy models
│   ├── services/
│   │   ├── validation.py    # Validation logic
│   │   ├── leaderboard.py   # Leaderboard computation
│   │   └── matchmaking.py   # Matchmaking grouping
│   ├── ml/
│   │   └── anomaly_detector.py  # Z-score anomaly model
│   ├── routes/
│   │   ├── matches.py       # Match submission endpoints
│   │   ├── leaderboard.py   # Leaderboard endpoints
│   │   ├── flagged.py       # Review queue endpoints
│   │   ├── matchmaking.py   # Matchmaking endpoints
│   │   ├── players.py       # Player profile endpoints
│   │   └── stats.py         # Event stats endpoints
│   └── main.py              # FastAPI app setup
├── tests/
│   ├── test_validation.py   # Validation tests
│   └── test_leaderboard.py  # Leaderboard tests
├── main.py                  # Entry point
├── requirements.txt
└── README.md
```

## Notes

- Event start time is set when the server starts (for ML phase trigger)
- Leaderboard recomputes on read (60s staleness tolerance documented)
- Skill tiers recompute after batch operations
- No authentication/authorization (prototype scope)
