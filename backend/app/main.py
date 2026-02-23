"""Main FastAPI application"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.core.config import settings
from app.core.database import init_db
from app.api import service_types, teams, positions, schedules, assignments, display_groups, display, health, photos, statistics

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Service Roster Display System for Church Teams",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    # Create database tables
    init_db()

    # Ensure photo cache directory exists
    os.makedirs(settings.PHOTO_CACHE_DIR, exist_ok=True)

    print(f"🚀 {settings.APP_NAME} v{settings.APP_VERSION} started")
    print(f"📚 API docs: http://{settings.HOST}:{settings.PORT}/api/docs")


# Include routers
app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(service_types.router, prefix="/api/service-types", tags=["Service Types"])
app.include_router(teams.router, prefix="/api/teams", tags=["Teams"])
app.include_router(positions.router, prefix="/api/positions", tags=["Positions"])
app.include_router(schedules.router, prefix="/api/schedules", tags=["Schedules"])
app.include_router(assignments.router, prefix="/api/assignments", tags=["Assignments"])
app.include_router(display_groups.router, prefix="/api/display-groups", tags=["Display Groups"])
app.include_router(display.router, prefix="/api/display", tags=["Display"])
app.include_router(photos.router, prefix="/api/photos-api", tags=["Photos"])
app.include_router(statistics.router, prefix="/api/statistics", tags=["Statistics"])

# Serve photo files (this must come after routers to avoid conflicts)
if os.path.exists(settings.PHOTO_CACHE_DIR):
    app.mount("/api/photos", StaticFiles(directory=settings.PHOTO_CACHE_DIR), name="photos")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "docs": "/api/docs"
    }
