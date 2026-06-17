# Game Ops System - Architecture

## System Overview

The Game Ops System is a monolithic backend + frontend application designed to manage a multiplayer game weekend event. It processes match submissions, validates for suspicious behavior, maintains leaderboards, and generates matchmaking groups.

### Architecture Diagram (Description)

```
┌─────────────────────────────────────────────────────────────┐
│                        React Frontend                        │
│  (Leaderboard | Flagged Players | Matchmaking | Upload)     │
└────────────────────────┬────────────────────────────────────┘
                         │ REST API
                         │
┌────────────────────────▼────────────────────────────────────┐
│                      FastAPI Backend                         │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Routes Layer (HTTP endpoints)                        │   │
│  └──────────────────┬───────────────────────────────────┘   │
│                     │                                        │
│  ┌──────────────────▼───────────────────────────────────┐   │
│  │ Services Layer (Business Logic)                      │   │
│  │  • ValidationService (two-tier detection)            │   │
│  │  • LeaderboardService (ranking + tie-breaking)       │   │
│  │  • MatchmakingService (region/tier/ping grouping)    │   │
│  └──────────────────┬───────────────────────────────────┘   │
│                     │                                        │
│  ┌──────────────────▼───────────────────────────────────┐   │
│  │ ML Layer                                             │   │
│  │  • AnomalyDetector (Z-score, activates at 90 min)   │   │
│  └──────────────────┬───────────────────────────────────┘   │
│                     │                                        │
│  ┌──────────────────▼───────────────────────────────────┐   │
│  │ Data Layer (SQLAlchemy Models)                       │   │
│  │  • Match, MatchValidation, Player, LeaderboardSnapshot│  │
│  └──────────────────┬───────────────────────────────────┘   │
└────────────────────┬┴───────────────────────────────────────┘
                     │
         ┌───────────▼───────────┐
         │   PostgreSQL DB       │
         └───────────────────────┘
```

## Component Responsibilities

### Frontend (React + Vite)
- **Leaderboard View**: Display global/region rankings with pagination
- **Flagged Players View**: Review queue with clear/ban actions
- **Matchmaking View**: Current groups visualization
- **Upload View**: CSV bulk upload + single match submission form
- **Event Stats Banner**: Real-time event metrics

### Backend (FastAPI)

#### Routes Layer
- Exposes REST endpoints
- Minimal logic (request validation, response formatting)
- Delegates all business logic to services

#### Services Layer

**ValidationService**
- Implements two-tier detection (auto-reject vs flagged)
- Phase-aware (rule-based → ML-enhanced)
- Maintains audit trail (all decisions store triggering rules)
- Escalation logic (flags cases >2 hours old)

**LeaderboardService**
- Computes player rankings with tie-breaking
- Skill tier assignment (percentile-based)
- Handles flag clearance (recalculates ranks)
- Region-specific + global leaderboards

**MatchmakingService**
- Groups players by: region → skill tier → ping tolerance
- Ping tolerance: 80ms preferred, 120ms fallback
- Cross-region matching for small populations
- Returns groups with connection warnings

#### ML Layer

**AnomalyDetector**
- Multivariate Z-score model
- Features: score_per_second, kills_per_second, kd_ratio, score_per_kill, deaths_per_minute
- Fitted on cleared (legitimate) matches
- Outputs 0-1 anomaly score
- Only prioritizes review queue (never auto-bans)

### Database (PostgreSQL)

**Schema Design**
- `matches`: Raw submissions (immutable)
- `match_validation`: Validation results (tier, rules, anomaly score, review status)
- `players`: Aggregate stats (best score, tier, ranks, counts)
- `leaderboard_snapshot`: Optional staleness tracking

**Key Design Decisions**
1. **Traceability First**: Every validation decision stores WHY (rules_triggered field)
2. **Immutable Matches**: Raw data never changes; validation is separate
3. **Computed Rankings**: Player table stores derived/cached rank values
4. **Audit Trail**: Reviewed_at, reviewed_by fields for accountability

## Data Flow

### Match Submission Flow
```
1. POST /api/submit-score
2. Create Match record in DB
3. ValidationService.validate_match()
   a. Check required fields
   b. Calculate rates (kill, score, KD)
   c. Apply Tier 1 checks (physics ceiling, all-coherence-fail)
   d. Apply Tier 2 checks (two-coherence-fail, short duration, bad region)
   e. If ML phase active: score with AnomalyDetector
4. Create MatchValidation record (stores tier + rules + score)
5. If cleared: LeaderboardService.update_player_stats()
6. If cleared: LeaderboardService.compute_skill_tiers()
7. Return validation result to client
```

### Review Flow
```
1. POST /api/flagged-players/{match_id}/review
2. ValidationService.review_flagged_match(decision)
3. Update MatchValidation (review_status, reviewed_at)
4. If cleared: LeaderboardService.handle_flag_cleared()
   - Recalculate player's best score
   - Update leaderboard ranks
5. If confirmed cheat: LeaderboardService.handle_flag_confirmed()
   - Find next-best valid score for player
   - Update leaderboard ranks
```

## Validation Logic (Detailed)

### Phase 1: Rule-Based (0-90 minutes)
- **Hard Thresholds**:
  - Kill rate ceiling: 1 kill per 2.5s (physics limit)
  - Score rate ceiling: 15 pts/sec (cold-start baseline)
- **No ML**: Anomaly detector not yet fitted (insufficient data)
- **Review Queue Ordering**: FIFO (oldest first)

### Phase 2: ML-Enhanced (90+ minutes)
- **ML Model Activates**: Fit on all cleared matches so far
- **Anomaly Scoring**: Each submission gets 0-1 score
- **Review Queue Ordering**: Highest anomaly score first
- **Still Rules-Based Rejection**: ML never auto-rejects, only prioritizes

### Tier 1: Auto-Reject (Never Enters Leaderboard)
1. Kill rate > 0.4 kills/sec (checked FIRST, independently)
2. All three coherence checks fail simultaneously:
   - Kill rate abnormal (>0.3)
   - Score rate abnormal (>15 in phase 1, >20 in phase 2)
   - KD ratio abnormal (>10)

### Tier 2: Flagged for Review (Excluded Until Cleared)
1. Two or more coherence checks fail (without hitting Tier 1)
2. Match duration <180s without disconnect flag
3. Match duration <180s WITH disconnect flag (separate review queue)
4. Unrecognized region
5. High anomaly score (>0.7, ML phase only)

### Cleared
- All checks passed
- Enters leaderboard immediately
- Contributes to skill tier calculation

## Leaderboard Ranking Logic

### Primary Sort
1. **Highest validated score** (from any single match)

### Tie-Breaking (Applied in Order)
1. Higher kills
2. Lower deaths
3. Lower ping
4. Earlier submission timestamp

### Skill Tiers (Percentile-Based)
- **Bronze**: Bottom 40%
- **Silver**: 40th-70th percentile
- **Gold**: 70th-90th percentile
- **Elite**: Top 10%

Tiers recomputed after:
- Batch uploads
- Flag reviews (if player's best score changes)

## Matchmaking Algorithm

### Priority Order
1. **Group by region** (India, SEA, Europe, NA, LATAM, ME)
2. **Within region, group by skill tier** (Bronze, Silver, Gold, Elite)
3. **Within tier, enforce ping tolerance**:
   - First pass: 80ms max difference
   - Fallback: 120ms max difference
4. **Device type**: Tiebreaker only (never primary constraint)

### Minimum Group Sizes
- Preferred: 4+ players per group
- Cross-region fallback: 2+ players (if region+tier pool too small)

### Cross-Region Matching
- Triggered when <2 players available in a region+tier
- Groups by skill tier only (ignores region)
- Adds connection-quality warning

## Scaling Considerations

### Current Bottlenecks (Single-Server Design)
1. **Database**: All reads/writes to one Postgres instance
2. **Leaderboard Computation**: Recomputes on every GET (no caching)
3. **ML Model**: Re-fit on every first score after 90 min mark
4. **No Horizontal Scaling**: Single FastAPI process

### Scaling Plan (Documentation Only)

#### Stage 1: Read Optimization (10k concurrent users)
- **Redis Cache**: Cache leaderboards (60s TTL, invalidate on flag review)
- **Read Replicas**: Route leaderboard/stats queries to Postgres replicas
- **CDN**: Serve static frontend assets

#### Stage 2: Write Optimization (100k matches/hour)
- **Message Queue**: Kafka/RabbitMQ for async match processing
  - Submit → Queue → Worker Pool → DB
- **Background Workers**: Celery/RQ for leaderboard recomputation
- **DB Connection Pooling**: PgBouncer

#### Stage 3: Horizontal Scaling (1M+ concurrent)
- **Load Balancer**: Nginx/HAProxy across multiple FastAPI instances
- **Stateless Backend**: Move EVENT_START_TIME to Redis/config
- **Sharded DB**: Partition by region or player_id hash
- **Microservices** (if needed):
  - Match Ingestion Service
  - Validation Service (with ML model cache)
  - Leaderboard Service (with materialized views)
  - Matchmaking Service

#### Stage 4: Real-Time Features
- **WebSockets**: For live leaderboard updates
- **Streaming Pipeline**: Kafka Streams for real-time anomaly detection
- **Time-Series DB**: InfluxDB/TimescaleDB for match time-series

### Known Limitations
1. **No Authentication**: Anyone can submit/review (prototype scope)
2. **No Rate Limiting**: Vulnerable to spam submissions
3. **No Distributed Locks**: Race conditions possible on concurrent flag reviews
4. **No Backup/Recovery**: No automated DB backups
5. **No Monitoring**: No metrics/alerting (Prometheus/Grafana needed)
6. **Single Event**: Event start time hardcoded (no multi-event support)
7. **No Player Profiles**: No historical data beyond current event

## Technology Choices

### Why These Technologies?

**FastAPI**
- Native async support (good for future scaling)
- Automatic OpenAPI docs
- Fast to prototype with Pydantic validation

**PostgreSQL**
- ACID guarantees (important for leaderboard consistency)
- JSON field support (for rules_triggered array)
- Mature ecosystem (replication, tooling)

**SQLAlchemy**
- ORM reduces boilerplate
- Easy to add indexes/constraints later
- Supports migrations (Alembic)

**scikit-learn**
- Simple Z-score model (no deep learning overkill)
- Fast inference (<1ms per match)
- Easy to retrain

**React + Vite**
- Fast dev server (HMR)
- Minimal boilerplate
- Easy to deploy (static build)

### What We Avoided (And Why)
- **Docker**: Adds complexity for a prototype (manual setup is fine)
- **Redis**: Not needed until read load becomes bottleneck
- **Kafka**: Overkill for synchronous prototype (added in scaling plan)
- **GraphQL**: REST is simpler for this access pattern
- **TypeScript**: JS is faster to prototype (TS for production)

## Security Considerations (Not Implemented)

### Production Requirements
1. **Authentication**: JWT tokens, OAuth2
2. **Authorization**: Role-based access (admin vs player)
3. **Rate Limiting**: Per-IP, per-player submission limits
4. **Input Validation**: Stricter regex on IDs, sanitize all inputs
5. **SQL Injection**: Parameterized queries (already using ORM)
6. **CORS**: Restrict origins in production
7. **HTTPS**: TLS certificates (Let's Encrypt)
8. **Secrets Management**: Environment variables → Vault/AWS Secrets Manager

## Testing Strategy

### Implemented Tests
- **Unit Tests** (pytest):
  - Validation logic (Tier 1/2 triggers)
  - Leaderboard tie-breaking
  - Skill tier percentiles
- **Coverage**: Core business logic only (routes not tested)

### Production Test Pyramid
1. **Unit Tests**: All services, models, ML logic
2. **Integration Tests**: Routes + DB (test database)
3. **Load Tests**: Locust/k6 for match submission throughput
4. **End-to-End Tests**: Playwright for frontend flows
5. **Chaos Tests**: Simulate DB failures, slow queries

## Deployment Instructions (Not Included)

### Local Development
See `backend/README.md` for setup.

### Production Deployment (Future)
1. **Backend**: Gunicorn + Uvicorn workers behind Nginx
2. **Frontend**: Vite build → S3 + CloudFront
3. **Database**: Managed Postgres (AWS RDS, GCP Cloud SQL)
4. **CI/CD**: GitHub Actions (test → build → deploy)
5. **Monitoring**: Datadog/New Relic APM
6. **Logging**: Structured JSON logs → ELK/Datadog

## Summary

This architecture prioritizes:
- **Traceability**: Every decision is logged with reasoning
- **Correctness**: ACID transactions, clear business logic separation
- **Simplicity**: Single service, no over-engineering
- **Scalability Path**: Clear upgrade path documented (not implemented)

The current design handles ~1000 concurrent users comfortably. The scaling plan shows how to reach 1M+ with standard patterns (caching, queues, sharding).
