import uvicorn
from app.main import app
from app.logger import logger

if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("Starting Game Ops System Backend")
    logger.info("=" * 60)
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
