from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import time
from .models.database import engine, Base
from .routes import (
    matches_router,
    leaderboard_router,
    flagged_router,
    matchmaking_router,
    players_router,
    stats_router,
    seasons_router
)
from .logger import logger

# Create database tables
Base.metadata.create_all(bind=engine)
logger.info("Database tables created/verified")

app = FastAPI(
    title="Game Ops System",
    description="Multiplayer Event Backend - Leaderboard, Anti-Cheat, and Matchmaking",
    version="1.0.0"
)

# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests with timing"""
    start_time = time.time()
    
    logger.info(f"Request: {request.method} {request.url.path}")
    
    try:
        response = await call_next(request)
        process_time = (time.time() - start_time) * 1000
        logger.info(
            f"Response: {request.method} {request.url.path} | "
            f"Status: {response.status_code} | Time: {process_time:.2f}ms"
        )
        return response
    except Exception as e:
        logger.error(f"Request failed: {request.method} {request.url.path} | Error: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"}
        )

logger.info("FastAPI application initialized")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(matches_router)
app.include_router(leaderboard_router)
app.include_router(flagged_router)
app.include_router(matchmaking_router)
app.include_router(players_router)
app.include_router(stats_router)
app.include_router(seasons_router)

logger.info("All routers registered")


@app.get("/")
def root():
    logger.debug("Root endpoint accessed")
    return {
        "message": "Game Ops System API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    logger.debug("Health check endpoint accessed")
    return {"status": "healthy"}
