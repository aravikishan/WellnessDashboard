"""Model and schema tests for WellnessDashboard."""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from models.schemas import (
    UserProfile, HealthMetric, WellnessGoal, DailyLog, WellnessScore,
)


class TestUserProfile:
    """Tests for UserProfile model."""

    def test_user_creation(self, db_session):
        """Test basic user creation."""
        user = UserProfile(
            id="mod_u1",
            first_name="Test",
            last_name="User",
            email="test.user@model.com",
            height_cm=180.0,
            weight_kg=75.0,
        )
        db_session.add(user)
        db_session.commit()

        result = db_session.query(UserProfile).filter(
            UserProfile.id == "mod_u1"
        ).first()
        assert result is not None
        assert result.full_name == "Test User"

    def test_bmi_normal(self):
        """Test BMI calculation for normal weight."""
        user = UserProfile(
            id="bmi1", first_name="A", last_name="B",
            email="a@b.com", height_cm=170.0, weight_kg=65.0,
        )
        bmi = user.bmi
        assert bmi is not None
        assert 22.0 <= bmi <= 23.0
        assert user.bmi_category == "normal"

    def test_bmi_underweight(self):
        """Test BMI classification for underweight."""
        user = UserProfile(
            id="bmi2", first_name="A", last_name="B",
            email="a2@b.com", height_cm=175.0, weight_kg=50.0,
        )
        assert user.bmi_category == "underweight"

    def test_bmi_obese(self):
        """Test BMI classification for obese."""
        user = UserProfile(
            id="bmi3", first_name="A", last_name="B",
            email="a3@b.com", height_cm=165.0, weight_kg=90.0,
        )
        assert user.bmi_category == "obese"

    def test_bmi_missing_data(self):
        """Test BMI with missing height or weight."""
        user = UserProfile(
            id="bmi4", first_name="A", last_name="B",
            email="a4@b.com",
        )
        assert user.bmi is None
        assert user.bmi_category == "unknown"

    def test_age_calculation(self):
        """Test age calculation from date of birth."""
        user = UserProfile(
            id="age1", first_name="A", last_name="B",
            email="age@b.com", date_of_birth="1990-01-01",
        )
        age = user.age
        assert age is not None
        assert age >= 35  # Will be at least 35 in 2025+

    def test_age_none_without_dob(self):
        """Test age returns None when DOB is not set."""
        user = UserProfile(
            id="age2", first_name="A", last_name="B",
            email="age2@b.com",
        )
        assert user.age is None


class TestHealthMetric:
    """Tests for HealthMetric model."""

    def test_metric_defaults(self, db_session, sample_user):
        """Test metric default values."""
        metric = HealthMetric(
            id="mdef1",
            user_id="user001",
            date="2025-02-01",
        )
        db_session.add(metric)
        db_session.commit()

        result = db_session.query(HealthMetric).filter(
            HealthMetric.id == "mdef1"
        ).first()
        assert result.steps == 0
        assert result.water_glasses == 0
        assert result.sleep_hours == 0.0
        assert result.mood == 3

    def test_metric_relationships(self, sample_metric, sample_user):
        """Test metric-user relationship."""
        assert sample_metric.user_id == sample_user.id
        assert sample_metric.user.first_name == "Alice"


class TestWellnessGoal:
    """Tests for WellnessGoal model."""

    def test_goal_creation(self, db_session, sample_user):
        """Test creating a wellness goal."""
        goal = WellnessGoal(
            id="gmod1",
            user_id="user001",
            goal_type="steps",
            target_value=12000,
            unit="steps",
        )
        db_session.add(goal)
        db_session.commit()

        result = db_session.query(WellnessGoal).filter(
            WellnessGoal.id == "gmod1"
        ).first()
        assert result is not None
        assert result.target_value == 12000

    def test_goal_deactivation(self, db_session, sample_goals):
        """Test deactivating a goal."""
        goal = sample_goals[0]
        goal.is_active = False
        db_session.commit()

        result = db_session.query(WellnessGoal).filter(
            WellnessGoal.id == goal.id
        ).first()
        assert result.is_active is False


class TestWellnessScore:
    """Tests for WellnessScore model."""

    def test_score_creation(self, db_session, sample_user):
        """Test creating a wellness score entry."""
        score = WellnessScore(
            id="sc001",
            user_id="user001",
            date="2025-01-15",
            overall_score=78.5,
            bmi_score=90.0,
            activity_score=72.0,
            sleep_score=85.0,
            hydration_score=70.0,
            mood_score=75.0,
            goal_score=60.0,
        )
        db_session.add(score)
        db_session.commit()

        result = db_session.query(WellnessScore).filter(
            WellnessScore.id == "sc001"
        ).first()
        assert result.overall_score == 78.5
        assert result.bmi_score == 90.0

    def test_score_serialization(self, db_session, sample_user):
        """Test score to_dict with breakdown."""
        import json
        breakdown = json.dumps({"bmi": 90.0, "activity": 72.0})
        score = WellnessScore(
            id="sc002",
            user_id="user001",
            date="2025-01-16",
            overall_score=80.0,
            breakdown=breakdown,
        )
        db_session.add(score)
        db_session.commit()

        data = score.to_dict()
        assert data["overall_score"] == 80.0
        assert isinstance(data["breakdown"], dict)
        assert data["breakdown"]["bmi"] == 90.0
