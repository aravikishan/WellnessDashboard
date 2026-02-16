"""WellnessDashboard -- FastAPI application entry point.

A personalized wellness dashboard with health metrics tracking,
goal setting, wellness score calculation, streak tracking, and
trend visualization.

Architecture: React SPA frontend served via FastAPI with REST API backend.
"""

import json
import logging
import os
import sys

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

import config
from models.database import create_tables, SessionLocal

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def seed_database() -> int:
    """Load seed data into the database if it is empty."""
    from models.schemas import UserProfile, HealthMetric, WellnessGoal

    db = SessionLocal()
    try:
        if db.query(UserProfile).first() is not None:
            return 0

        seed_path = os.path.join(os.path.dirname(__file__), "seed_data", "data.json")
        if not os.path.exists(seed_path):
            return 0

        with open(seed_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)

        count = 0

        # Seed user profiles
        for profile_data in data.get("profiles", []):
            profile = UserProfile(
                id=profile_data.get("id"),
                first_name=profile_data["first_name"],
                last_name=profile_data["last_name"],
                email=profile_data["email"],
                date_of_birth=profile_data.get("date_of_birth", ""),
                gender=profile_data.get("gender", ""),
                height_cm=profile_data.get("height_cm"),
                weight_kg=profile_data.get("weight_kg"),
                activity_level=profile_data.get("activity_level", "moderately_active"),
            )
            db.add(profile)
            count += 1

        db.commit()

        # Seed health metrics
        for metric_data in data.get("metrics", []):
            metric = HealthMetric(
                id=metric_data.get("id"),
                user_id=metric_data["user_id"],
                date=metric_data["date"],
                steps=metric_data.get("steps", 0),
                water_glasses=metric_data.get("water_glasses", 0),
                sleep_hours=metric_data.get("sleep_hours", 0.0),
                weight_kg=metric_data.get("weight_kg"),
                calories=metric_data.get("calories", 0),
                mood=metric_data.get("mood", 3),
                exercise_minutes=metric_data.get("exercise_minutes", 0),
                notes=metric_data.get("notes", ""),
            )
            db.add(metric)
            count += 1

        db.commit()

        # Seed wellness goals
        for goal_data in data.get("goals", []):
            goal = WellnessGoal(
                id=goal_data.get("id"),
                user_id=goal_data["user_id"],
                goal_type=goal_data["goal_type"],
                target_value=goal_data["target_value"],
                unit=goal_data.get("unit", ""),
                is_active=goal_data.get("is_active", True),
                start_date=goal_data.get("start_date", ""),
            )
            db.add(goal)
            count += 1

        db.commit()
        return count
    except Exception as exc:
        db.rollback()
        logger.warning("Could not seed database: %s", exc)
        return 0
    finally:
        db.close()


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Startup and shutdown lifecycle events."""
    create_tables()
    seeded = seed_database()
    if seeded:
        logger.info("Seeded database with %d records", seeded)
    logger.info(
        "WellnessDashboard started on port %d", config.PORT
    )
    yield
    logger.info("WellnessDashboard shutting down")


def create_app() -> FastAPI:
    """Application factory -- create and configure the FastAPI instance."""
    application = FastAPI(
        title="WellnessDashboard",
        description="Personalized Wellness Dashboard with Health Metrics Tracking",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Mount frontend static files
    base_dir = os.path.dirname(os.path.abspath(__file__))
    frontend_dir = os.path.join(base_dir, "frontend")
    static_dir = os.path.join(frontend_dir, "static")
    os.makedirs(static_dir, exist_ok=True)

    application.mount(
        "/static", StaticFiles(directory=static_dir), name="static"
    )

    # Include routers
    from routes.api import router as api_router
    from routes.views import router as views_router

    application.include_router(api_router)
    application.include_router(views_router)

    return application


app = create_app()
