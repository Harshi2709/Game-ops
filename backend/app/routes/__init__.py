from .matches import router as matches_router
from .leaderboard import router as leaderboard_router
from .flagged import router as flagged_router
from .matchmaking import router as matchmaking_router
from .players import router as players_router
from .stats import router as stats_router
from .seasons import router as seasons_router

__all__ = [
    'matches_router',
    'leaderboard_router', 
    'flagged_router',
    'matchmaking_router',
    'players_router',
    'stats_router',
    'seasons_router'
]
