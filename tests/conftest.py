"""Pytest fixtures for WellnessDashboard tests."""

import os
import sys
import json
import pytest

# Ensure the project root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Override config before importing anything else
os.environ["DATABASE_URL"] = "sqlite:///test_wellness.db"

import config
config.TESTING = True
config.SQLALCHEMY_DATABASE_URI = "sqlite:///test_wellness.db"

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.database import Base
from models.schemas import (
    UserProfile, HealthMetric, WellnessGoal, DailyLog, WellnessScore,
)


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh in-memory database session for each test."""
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def sample_user(db_session):
    """Create and return a sample user profile."""
    user = UserProfile(
        id="user001",
        first_name="Alice",
        last_name="Wellness",
        email="alice@example.com",
        date_of_birth="1990-06-15",
        gender="female",
        height_cm=165.0,
        weight_kg=62.0,
        activity_level="moderately_active",
    )
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def sample_user_overweight(db_session):
    """Create a user with overweight BMI for testing."""
    user = UserProfile(
        id="user002",
        first_name="Bob",
        last_name="Builder",
        email="bob@example.com",
        date_of_birth="1985-03-20",
        gender="male",
        height_cm=175.0,
        weight_kg=95.0,
        activity_level="sedentary",
    )
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def sample_metric(db_session, sample_user):
    """Create and return a sample health metric entry."""
    metric = HealthMetric(
        id="met001",
        user_id="user001",
        date="2025-01-15",
        steps=8500,
        water_glasses=7,
        sleep_hours=7.5,
        weight_kg=62.0,
        calories=1900,
        mood=4,
        exercise_minutes=35,
    )
    db_session.add(metric)
    db_session.commit()
    return metric


@pytest.fixture
def sample_metrics_week(db_session, sample_user):
    """Create 7 days of metric data."""
    metrics = []
    base_data = [
        {"date": "2025-01-09", "steps": 9000, "water": 8, "sleep": 7.0, "cal": 1800, "mood": 4, "ex": 30},
        {"date": "2025-01-10", "steps": 6000, "water": 5, "sleep": 6.5, "cal": 2200, "mood": 3, "ex": 0},
        {"date": "2025-01-11", "steps": 11000, "water": 9, "sleep": 8.0, "cal": 1900, "mood": 5, "ex": 45},
        {"date": "2025-01-12", "steps": 7500, "water": 7, "sleep": 7.5, "cal": 2000, "mood": 4, "ex": 20},
        {"date": "2025-01-13", "steps": 10000, "water": 8, "sleep": 8.5, "cal": 1850, "mood": 4, "ex": 40},
        {"date": "2025-01-14", "steps": 8200, "water": 6, "sleep": 7.0, "cal": 2100, "mood": 3, "ex": 15},
        {"date": "2025-01-15", "steps": 8500, "water": 7, "sleep": 7.5, "cal": 1900, "mood": 4, "ex": 35},
    ]
    for i, d in enumerate(base_data):
        m = HealthMetric(
            id=f"mw{i:03d}",
            user_id="user001",
            date=d["date"],
            steps=d["steps"],
            water_glasses=d["water"],
            sleep_hours=d["sleep"],
            weight_kg=62.0,
            calories=d["cal"],
            mood=d["mood"],
            exercise_minutes=d["ex"],
        )
        db_session.add(m)
        metrics.append(m)
    db_session.commit()
    return metrics


@pytest.fixture
def sample_goals(db_session, sample_user):
    """Create sample wellness goals."""
    goals = [
        WellnessGoal(
            id="goal001", user_id="user001", goal_type="steps",
            target_value=10000, unit="steps", is_active=True,
            start_date="2025-01-01",
        ),
        WellnessGoal(
            id="goal002", user_id="user001", goal_type="water_glasses",
            target_value=8, unit="glasses", is_active=True,
            start_date="2025-01-01",
        ),
        WellnessGoal(
            id="goal003", user_id="user001", goal_type="sleep_hours",
            target_value=7, unit="hours", is_active=True,
            start_date="2025-01-01",
        ),
        WellnessGoal(
            id="goal004", user_id="user001", goal_type="calories",
            target_value=2000, unit="kcal", is_active=True,
            start_date="2025-01-01",
        ),
    ]
    for g in goals:
        db_session.add(g)
    db_session.commit()
    return goals
