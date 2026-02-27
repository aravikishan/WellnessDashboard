"""API-level tests for WellnessDashboard."""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from models.schemas import UserProfile, HealthMetric, WellnessGoal


class TestProfileAPI:
    """Tests for user profile operations."""

    def test_create_profile(self, db_session):
        """Test creating a new user profile."""
        profile = UserProfile(
            id="api_u1",
            first_name="Charlie",
            last_name="Brown",
            email="charlie@test.com",
            height_cm=170.0,
            weight_kg=70.0,
        )
        db_session.add(profile)
        db_session.commit()

        result = db_session.query(UserProfile).filter(
            UserProfile.id == "api_u1"
        ).first()
        assert result is not None
        assert result.first_name == "Charlie"
        assert result.email == "charlie@test.com"

    def test_profile_serialization(self, sample_user):
        """Test profile to_dict serialization."""
        data = sample_user.to_dict()
        assert data["id"] == "user001"
        assert data["full_name"] == "Alice Wellness"
        assert data["email"] == "alice@example.com"
        assert data["height_cm"] == 165.0
        assert data["weight_kg"] == 62.0
        assert data["is_active"] is True

    def test_profile_unique_email(self, db_session, sample_user):
        """Test that duplicate emails are rejected."""
        dup = UserProfile(
            id="dup001",
            first_name="Duplicate",
            last_name="User",
            email="alice@example.com",
        )
        db_session.add(dup)
        with pytest.raises(Exception):
            db_session.commit()
        db_session.rollback()

    def test_profile_bmi_calculation(self, sample_user):
        """Test BMI is correctly calculated from height and weight."""
        bmi = sample_user.bmi
        assert bmi is not None
        # 62 / (1.65^2) = 22.8
        assert 22.5 <= bmi <= 23.0

    def test_profile_bmi_category(self, sample_user, sample_user_overweight):
        """Test BMI category classification."""
        assert sample_user.bmi_category == "normal"
        assert sample_user_overweight.bmi_category == "overweight"


class TestMetricAPI:
    """Tests for health metric operations."""

    def test_create_metric(self, db_session, sample_user):
        """Test creating a health metric entry."""
        metric = HealthMetric(
            id="api_m1",
            user_id="user001",
            date="2025-01-20",
            steps=9500,
            water_glasses=8,
            sleep_hours=7.5,
            calories=1800,
            mood=4,
            exercise_minutes=30,
        )
        db_session.add(metric)
        db_session.commit()

        result = db_session.query(HealthMetric).filter(
            HealthMetric.id == "api_m1"
        ).first()
        assert result is not None
        assert result.steps == 9500
        assert result.mood == 4

    def test_metric_serialization(self, sample_metric):
        """Test metric to_dict serialization."""
        data = sample_metric.to_dict()
        assert data["steps"] == 8500
        assert data["water_glasses"] == 7
        assert data["sleep_hours"] == 7.5
        assert data["mood"] == 4
        assert data["date"] == "2025-01-15"


class TestGoalAPI:
    """Tests for wellness goal operations."""

    def test_create_goal(self, db_session, sample_user):
        """Test creating a wellness goal."""
        goal = WellnessGoal(
            id="api_g1",
            user_id="user001",
            goal_type="steps",
            target_value=10000,
            unit="steps",
            is_active=True,
        )
        db_session.add(goal)
        db_session.commit()

        result = db_session.query(WellnessGoal).filter(
            WellnessGoal.id == "api_g1"
        ).first()
        assert result is not None
        assert result.target_value == 10000
        assert result.is_active is True

    def test_goal_serialization(self, sample_goals):
        """Test goal to_dict serialization."""
        data = sample_goals[0].to_dict()
        assert data["goal_type"] == "steps"
        assert data["target_value"] == 10000
        assert data["unit"] == "steps"
        assert data["is_active"] is True
