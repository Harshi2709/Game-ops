# Game Ops System

A full-stack application for managing multiplayer game events with anti-cheat detection, leaderboards, and matchmaking.

## Features

- ✅ **Two-Tier Anti-Cheat**: Rule-based + ML anomaly detection
- 🏆 **Fair Leaderboards**: Global & region-specific rankings with proper tie-breaking
- 🤖 **Phase-Based Detection**: Rule-based (0-90 min) → ML-enhanced (90+ min)
- 🎮 **Smart Matchmaking**: Region, skill tier, and ping-based grouping
- 📊 **Review Queue**: Phase-aware ordering (FIFO → anomaly score priority)
- 🔍 **Full Traceability**: Every validation decision stores triggering rules

## Tech Stack

- **Backend**: Python, FastAPI, PostgreSQL, SQLAlchemy, scikit-learn
- **Frontend**: React, Vite
- **ML**: Multivariate Z-score anomaly detection

## Project Structure

```
game-ops-system/
├── backend/               # FastAPI backend
│   ├── app/
│   │   ├── models/       # Database models
│   │   ├── services/     # Business logic
│   │   ├── ml/           # Anomaly detection
│   │   ├── routes/       # API endpoints
│   │   └── main.py       # FastAPI app
│   ├── tests/            # Unit tests
│   ├── requirements.txt
│   └── README.md
├── frontend/             # React dashboard
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── seed_data.csv         # Sample match data
├── ARCHITECTURE.md       # Architecture & scaling docs
└── README.md
```

## Quick Start

**New to the project?** See [SETUP.md](SETUP.md) for detailed setup instructions.

**Need quick commands?** See [QUICK_REFERENCE.md](QUICK_REFERENCE.md) for a command cheat sheet.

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

# Install dependencies
pip install -r requirements.txt

# Configure database (optional, uses default if not set)
# Windows
set DATABASE_URL=postgresql://postgres:postgres@localhost:5432/game_ops

# Linux/Mac
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/game_ops

# Run server
python main.py
```

Backend runs at: `http://localhost:8000`
API docs at: `http://localhost:8000/docs`

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

Frontend runs at: `http://localhost:3000`

### 4. Load Sample Data

```bash
# From project root, with backend running
curl -X POST http://localhost:8000/api/submit-batch -F "file=@seed_data.csv"
```

Or use the Upload tab in the dashboard.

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

## Business Logic

### Validation Rules

#### Tier 1: Auto-Reject
1. Kill rate > 1 per 2.5 seconds (physics ceiling)
2. All three coherence checks fail simultaneously

#### Tier 2: Flagged for Review
1. Two or more coherence checks fail
2. Match duration < 180 seconds
3. Unrecognized region
4. High anomaly score (ML phase only)

#### Coherence Checks
- Kill rate abnormal (>0.3 kills/sec)
- Score rate abnormal (>15 pts/sec in phase 1, >20 in phase 2)
- KD ratio abnormal (>10)

### Leaderboard Ranking

**Primary**: Highest validated score

**Tie-breaking** (in order):
1. Higher kills
2. Lower deaths
3. Lower ping
4. Earlier submission timestamp

### Skill Tiers
- **Bronze**: Bottom 40%
- **Silver**: 40-70th percentile
- **Gold**: 70-90th percentile
- **Elite**: Top 10%

### Matchmaking Priority
1. Region (India, SEA, Europe, NA, LATAM, ME)
2. Skill tier
3. Ping tolerance (80ms preferred, 120ms fallback)
4. Device (tiebreaker only)

Cross-region matching if <2 players available in region+tier.

## ML Anomaly Detection

- **Activation**: 90 minutes after event start
- **Model**: Multivariate Z-score
- **Features**: score_per_second, kills_per_second, kd_ratio, score_per_kill, deaths_per_minute
- **Output**: 0-1 anomaly score
- **Use**: Prioritizes review queue (never auto-bans)

## Testing

```bash
cd backend
pytest tests/ -v
```

Tests cover:
- Tier 1/2 validation triggers
- Leaderboard tie-breaking
- Skill tier percentile assignment

## Sample Data

The `seed_data.csv` includes:
- 70 matches across all regions
- Mix of normal and suspicious matches
- Known cheaters (P003, P036, P046) for testing detection

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for:
- System architecture diagram
- Data flow details
- Scaling plan (to 1M+ concurrent users)
- Technology choices rationale
- Known limitations

## Known Limitations

- No authentication/authorization (prototype scope)
- No rate limiting
- Single event support (event start time hardcoded)
- No real-time WebSocket updates
- No distributed deployment (single server)

## Scaling Plan Summary

### Stage 1 (10k users)
- Redis cache for leaderboards
- Postgres read replicas

### Stage 2 (100k matches/hour)
- Message queue (Kafka/RabbitMQ)
- Background workers (Celery)

### Stage 3 (1M+ concurrent)
- Load balancer + multiple FastAPI instances
- Sharded database
- Optional microservices

See ARCHITECTURE.md for full details.

## Production Readiness Checklist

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

## License

MIT (for portfolio/assignment use)

## Notes

This is a **portfolio/assignment prototype**. It demonstrates:
- Clean separation of concerns (routes → services → data)
- Exact business logic implementation (no creative additions)
- Testable architecture
- Clear scaling path

Focus is on **working correctly** rather than **feature-complete production system**.
