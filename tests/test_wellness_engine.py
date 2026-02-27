"""Unit tests for WellnessEngine scoring functions."""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.wellness_engine import WellnessEngine


class TestBMIScoring:
    """Tests for BMI score calculation."""

    def test_score_bmi_normal(self, db_session):
        """Test scoring for normal BMI range."""
        engine = WellnessEngine(db_session)
        assert engine.score_bmi(22.0) == 100.0
        assert engine.score_bmi(20.0) == 100.0
        assert engine.score_bmi(24.5) == 100.0

    def test_score_bmi_underweight(self, db_session):
        """Test scoring for underweight BMI."""
        engine = WellnessEngine(db_session)
        score = engine.score_bmi(16.0)
        assert 10.0 <= score < 100.0

    def test_score_bmi_overweight(self, db_session):
        """Test scoring for overweight BMI."""
        engine = WellnessEngine(db_session)
        score = engine.score_bmi(28.0)
        assert 10.0 <= score < 100.0

    def test_score_bmi_obese(self, db_session):
        """Test scoring for obese BMI."""
        engine = WellnessEngine(db_session)
        score = engine.score_bmi(35.0)
        assert score < engine.score_bmi(28.0)

    def test_score_bmi_none(self, db_session):
        """Test scoring when BMI is None (returns neutral)."""
        engine = WellnessEngine(db_session)
        assert engine.score_bmi(None) == 50.0

    def test_calculate_bmi(self, db_session):
        """Test BMI calculation."""
        engine = WellnessEngine(db_session)
        bmi = engine.calculate_bmi(170.0, 70.0)
        assert 24.0 <= bmi <= 24.5

    def test_bmi_category(self, db_session):
        """Test BMI category classification."""
        engine = WellnessEngine(db_session)
        assert engine.get_bmi_category(17.0) == "underweight"
        assert engine.get_bmi_category(22.0) == "normal"
        assert engine.get_bmi_category(27.0) == "overweight"
        assert engine.get_bmi_category(32.0) == "obese"


class TestActivityScoring:
    """Tests for activity score calculation."""

    def test_score_high_activity(self, db_session):
        """Test scoring for high activity levels."""
        engine = WellnessEngine(db_session)
        score = engine.score_activity(12000, 60)
        assert score >= 80.0

    def test_score_low_activity(self, db_session):
        """Test scoring for low activity levels."""
        engine = WellnessEngine(db_session)
        score = engine.score_activity(2000, 0)
        assert score < 50.0

    def test_score_zero_activity(self, db_session):
        """Test scoring for zero activity."""
        engine = WellnessEngine(db_session)
        score = engine.score_activity(0, 0)
        assert score == 0.0

    def test_score_max_activity(self, db_session):
        """Test scoring for exceeding max targets."""
        engine = WellnessEngine(db_session)
        score = engine.score_activity(20000, 120)
        assert score == 100.0


class TestSleepScoring:
    """Tests for sleep score calculation."""

    def test_score_ideal_sleep(self, db_session):
        """Test scoring for ideal sleep duration."""
        engine = WellnessEngine(db_session)
        assert engine.score_sleep(7.5) == 100.0
        assert engine.score_sleep(8.0) == 100.0

    def test_score_short_sleep(self, db_session):
        """Test scoring for insufficient sleep."""
        engine = WellnessEngine(db_session)
        score = engine.score_sleep(5.0)
        assert score < 100.0
        assert score > 0.0

    def test_score_no_sleep(self, db_session):
        """Test scoring for zero sleep."""
        engine = WellnessEngine(db_session)
        assert engine.score_sleep(0) == 0.0

    def test_score_oversleep(self, db_session):
        """Test scoring for oversleeping."""
        engine = WellnessEngine(db_session)
        score = engine.score_sleep(11.0)
        assert score < 100.0
        assert score >= 20.0


class TestHydrationScoring:
    """Tests for hydration score calculation."""

    def test_score_adequate_hydration(self, db_session):
        """Test scoring for meeting water target."""
        engine = WellnessEngine(db_session)
        score = engine.score_hydration(8)
        assert score >= 80.0

    def test_score_low_hydration(self, db_session):
        """Test scoring for low water intake."""
        engine = WellnessEngine(db_session)
        score = engine.score_hydration(3)
        assert score < 50.0

    def test_score_zero_hydration(self, db_session):
        """Test scoring for zero water intake."""
        engine = WellnessEngine(db_session)
        assert engine.score_hydration(0) == 0.0


class TestMoodScoring:
    """Tests for mood score calculation."""

    def test_score_excellent_mood(self, db_session):
        """Test scoring for excellent mood (5)."""
        engine = WellnessEngine(db_session)
        assert engine.score_mood(5) == 100.0

    def test_score_bad_mood(self, db_session):
        """Test scoring for bad mood (1)."""
        engine = WellnessEngine(db_session)
        assert engine.score_mood(1) == 0.0

    def test_score_neutral_mood(self, db_session):
        """Test scoring for neutral mood (3)."""
        engine = WellnessEngine(db_session)
        assert engine.score_mood(3) == 50.0


class TestCompositeScore:
    """Tests for the composite wellness score."""

    def test_perfect_score(self, db_session):
        """Test composite score with all perfect inputs."""
        engine = WellnessEngine(db_session)
        result = engine.compute_wellness_score(
            bmi=22.0,
            steps=15000,
            exercise_minutes=90,
            sleep_hours=8.0,
            water_glasses=12,
            mood=5,
            goals_met=4,
            goals_total=4,
        )
        assert result["overall_score"] == 100.0

    def test_low_score(self, db_session):
        """Test composite score with poor inputs."""
        engine = WellnessEngine(db_session)
        result = engine.compute_wellness_score(
            bmi=35.0,
            steps=1000,
            exercise_minutes=0,
            sleep_hours=4.0,
            water_glasses=1,
            mood=1,
            goals_met=0,
            goals_total=4,
        )
        assert result["overall_score"] < 30.0

    def test_score_weights_sum(self, db_session):
        """Test that score weights sum to 1.0."""
        engine = WellnessEngine(db_session)
        total = sum(engine.weights.values())
        assert abs(total - 1.0) < 0.001

    def test_score_result_keys(self, db_session):
        """Test that result contains all expected keys."""
        engine = WellnessEngine(db_session)
        result = engine.compute_wellness_score(
            bmi=22.0, steps=8000, exercise_minutes=30,
            sleep_hours=7.5, water_glasses=8, mood=4,
            goals_met=2, goals_total=4,
        )
        expected_keys = [
            "overall_score", "bmi_score", "activity_score",
            "sleep_score", "hydration_score", "mood_score",
            "goal_score", "weights",
        ]
        for key in expected_keys:
            assert key in result
