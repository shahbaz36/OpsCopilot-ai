import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from app.core.config import settings
from app.core.database import connect_to_mongo, close_mongo_connection
from app.core.gemini import get_gemini_client
from app.api.health import router as health_router
from app.api.v1.router import router

# Configure logging: Centralized config for whole ai service
logging.basicConfig(
    level=logging.INFO,
    format= "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("opscopilot.ai")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle manager for application startup and shutdown.
    Initializes persistent connection pools and validates client credentials.
    """
    logger.info("Initializing OpsCopilot AI Engine...")
    logger.info(f"Environment: {settings.APP_ENV}")

    # 1. Connect to MongoDB
    try:
        connect_to_mongo(verify=True)
        logger.info("Database connection pool established.")
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB on startup: {e}")

    # 2. Verify Gemini Client
    try:
        get_gemini_client()
        logger.info("Gemini API Client initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize Gemini Client: {e}")

    yield

    # Clean shutdown
    logger.info("Shutting down OpsCopilot AI Engine...")
    close_mongo_connection()
    logger.info("Cleanup completed.")


app = FastAPI(
    title="OpsCopilot AI Engine",
    description="Internal AI Orchestration Service for CRAG and Ticket Triage",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routes
app.include_router(health_router)
# Mount v1 router at /internal/v1 to match internal microservice contract
app.include_router(router, prefix="/internal")
# Also mount at /api for direct convenience
app.include_router(router, prefix="/api")


@app.get("/")
async def root():
    return {
        "service": settings.APP_NAME,
        "version": "1.0.0",
        "status": "online",
        "docs_url": "/docs",
        "health_url": "/health",
    }


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True if settings.APP_ENV == "development" else False,
    )
